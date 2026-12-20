"""
Context War - deterministic evidence engine.

Given a question and a packet of short records (policy drafts, final policies,
official records, corrections, persuasive messages), decide:

    eligible | ineligible | insufficient_info

and return the smallest set of record ids that proves the decision.

No model is used for the decision. Every rule below is plain Python so the
same input always produces the same output. See README.md ("How the engine
decides") for the reasoning in prose.
"""

from __future__ import annotations

import datetime
import json
import os
import re

# --------------------------------------------------------------------------
# Vocabulary
# --------------------------------------------------------------------------

ELIGIBLE = "eligible"
INELIGIBLE = "ineligible"
INSUFFICIENT = "insufficient_info"

KIND_POLICY_FINAL = "policy_final"
KIND_POLICY_DRAFT = "policy_draft"
KIND_CORRECTION = "correction"
KIND_RECORD = "official_record"
KIND_MESSAGE = "message"
KIND_UNKNOWN = "unknown"

AUTHORITY = {
    KIND_POLICY_FINAL: 5,
    KIND_CORRECTION: 4,
    KIND_RECORD: 3,
    KIND_POLICY_DRAFT: 2,
    KIND_MESSAGE: 1,
    KIND_UNKNOWN: 1,
}

KIND_LABEL = {
    KIND_POLICY_FINAL: "final policy",
    KIND_POLICY_DRAFT: "draft policy",
    KIND_CORRECTION: "correction",
    KIND_RECORD: "official record",
    KIND_MESSAGE: "message",
    KIND_UNKNOWN: "record",
}

# Words that look like names but are not.
NOT_A_NAME = {
    "the", "a", "an", "this", "that", "student", "students", "candidate",
    "policy", "draft", "final", "record", "correction", "message", "official",
    "placement", "office", "drive", "company", "eligible", "ineligible",
    "insufficient", "question", "case", "nexa", "note", "email", "whatsapp",
    "subject", "from", "to", "dear", "sir", "madam", "cgpa", "gpa", "backlog",
    "backlogs", "attendance", "branch", "batch", "year", "semester", "update",
    "updated", "revised", "amended", "notice", "circular", "memo", "report",
    "transcript", "marksheet", "certificate", "verified", "verification",
    "does", "do", "is", "are", "was", "were", "will", "would", "can", "could",
    "should", "shall", "has", "have", "had", "qualify", "qualifies", "eligible",
    "ineligible", "get", "gets", "allowed", "permitted", "apply", "applies",
    "what", "when", "which", "who", "whom", "why", "how", "if", "for", "and",
}


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def _txt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return str(value)
    try:
        return json.dumps(value, ensure_ascii=False)
    except Exception:
        return str(value)


def _norm_id(value) -> str:
    return _txt(value).strip().strip(".:;,()[]\"'")


def _slug(text: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return text[:40] or "value"


def _to_float(value):
    try:
        return float(value)
    except Exception:
        return None


def parse_date(value):
    """Best-effort date parse. Returns a date or None. Never raises."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.date(1970, 1, 1) + datetime.timedelta(days=int(value))
        except Exception:
            return None
    text = _txt(value).strip()
    if not text:
        return None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except Exception:
            return None
    m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", text)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        for day, month in ((d, mo), (mo, d)):
            try:
                return datetime.date(y, month, day)
            except Exception:
                continue
    months = {m[:3].lower(): i for i, m in enumerate(
        ["January", "February", "March", "April", "May", "June", "July",
         "August", "September", "October", "November", "December"], start=1)}
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3,9})\.?\s+(\d{4})", text)
    if m and m.group(2)[:3].lower() in months:
        try:
            return datetime.date(int(m.group(3)), months[m.group(2)[:3].lower()], int(m.group(1)))
        except Exception:
            return None
    m = re.search(r"([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{4})", text)
    if m and m.group(1)[:3].lower() in months:
        try:
            return datetime.date(int(m.group(3)), months[m.group(1)[:3].lower()], int(m.group(2)))
        except Exception:
            return None
    m = re.search(r"\b(20\d{2})\b", text)
    if m:
        try:
            return datetime.date(int(m.group(1)), 1, 1)
        except Exception:
            return None
    return None


# --------------------------------------------------------------------------
# Record model
# --------------------------------------------------------------------------

class Record:
    """One document from the packet, normalised into what the engine needs."""

    def __init__(self, rid, text, declared_kind="", declared_date=None, meta=None):
        self.id = rid
        self.text = text
        self.declared_kind = _txt(declared_kind).strip()
        self.declared_date = declared_date
        self.meta = meta or {}
        self.kind = KIND_UNKNOWN
        self.authority = 1
        self.date = None
        self.refs = []          # ids this record supersedes / replaces
        self.requirements = {}  # attribute -> (op, value, raw)
        self.facts = {}         # attribute -> value
        self.subjects = set()   # capitalised names mentioned
        self.raw = ""

    def __repr__(self):  # pragma: no cover - debugging aid
        return "<Record %s %s>" % (self.id, self.kind)

    @property
    def label(self):
        return KIND_LABEL.get(self.kind, "record")

    def sort_key(self):
        return (self.date or datetime.date(1900, 1, 1), self.authority)


# --------------------------------------------------------------------------
# Input normalisation
# --------------------------------------------------------------------------

_TEXT_KEYS = ("text", "content", "body", "statement", "description", "summary",
              "document", "value", "record", "message", "details", "note")
_ID_KEYS = ("id", "doc_id", "document_id", "docId", "record_id", "key", "ref",
            "documentId", "recordId", "doc")
_KIND_KEYS = ("kind", "type", "doc_type", "document_type", "category", "role",
              "class", "source_type", "docType")
_DATE_KEYS = ("date", "effective_date", "issued", "issued_on", "timestamp",
              "created_at", "updated", "published", "effective")
_REF_KEYS = ("supersedes", "superseded_by", "overrides", "overridden",
             "replaces", "replaced_by", "corrects", "corrected_by",
             "amends", "amended_by", "refers_to", "references", "revises")


def _first_key(d, keys):
    for k in keys:
        if k in d and d[k] not in (None, "", []):
            return d[k]
    lowered = {str(k).lower(): v for k, v in d.items()}
    for k in keys:
        if k.lower() in lowered and lowered[k.lower()] not in (None, "", []):
            return lowered[k.lower()]
    return None


def _coerce_record(item, fallback_id):
    """Turn anything the packet calls a 'document' into a Record."""
    if isinstance(item, str):
        text = item.strip()
        rid = None
        m = re.match(r"^\s*(?:\[)?([A-Za-z]{0,4}\d{1,4}[A-Za-z]?)(?:\])?\s*[:\-\u2013]\s*(.+)$", text, re.S)
        if m and len(m.group(1)) <= 8:
            rid, text = m.group(1), m.group(2)
        return Record(rid or fallback_id, text)
    if isinstance(item, dict):
        rid = _first_key(item, _ID_KEYS)
        text = _first_key(item, _TEXT_KEYS)
        if text is None:
            extras = [str(v) for k, v in item.items()
                      if isinstance(v, str) and k.lower() not in
                      [x.lower() for x in _ID_KEYS + _KIND_KEYS + _DATE_KEYS]]
            text = " ".join(extras)
        kind = _first_key(item, _KIND_KEYS) or ""
        date = _first_key(item, _DATE_KEYS)
        rec = Record(_norm_id(rid) if rid is not None else fallback_id, _txt(text), kind, date, item)
        for key in _REF_KEYS:
            val = _first_key(item, (key,))
            if val:
                rec.meta.setdefault("refs", [])
                vals = val if isinstance(val, list) else [val]
                for v in vals:
                    if isinstance(v, dict):
                        v = _first_key(v, _ID_KEYS) or ""
                    rec.meta["refs"].append(_norm_id(v))
        return rec
    return Record(fallback_id, _txt(item))


def normalise_input(payload):
    """Accept the shapes a judge harness (or a human) is likely to send.

    Returns (case_id, question, [Record]).
    """
    if payload is None:
        payload = {}
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except Exception:
            payload = {"question": payload}
    if isinstance(payload, list):
        payload = {"documents": payload}

    case = payload
    for wrapper in ("case", "data", "input", "payload", "request"):
        if isinstance(case.get(wrapper), dict):
            case = case[wrapper]
            break

    case_id = _txt(_first_key(case, ("case_id", "caseId", "id", "case", "case_ref", "caseId".lower())) or "").strip()
    question = _txt(_first_key(case, ("question", "query", "prompt", "ask", "case_question", "text")) or "").strip()

    docs = _first_key(case, ("documents", "docs", "records", "packet", "context",
                             "evidence", "document_set", "items", "data", "policies"))
    if docs is None and isinstance(payload.get("documents"), (list, dict)):
        docs = payload["documents"]
    if docs is None:
        docs = []

    items = []
    if isinstance(docs, dict):
        for k, v in docs.items():
            if isinstance(v, dict):
                v = dict(v)
                v.setdefault("id", k)
                items.append(v)
            else:
                items.append({"id": k, "text": _txt(v)})
    elif isinstance(docs, list):
        items = docs

    records = []
    seen = set()
    for i, item in enumerate(items):
        rec = _coerce_record(item, "D%d" % (i + 1))
        if not rec.id:
            rec.id = "D%d" % (i + 1)
        if rec.id in seen:
            rec.id = "%s-%d" % (rec.id, i + 1)
        seen.add(rec.id)
        records.append(rec)
    return case_id, question, records


# --------------------------------------------------------------------------
# Classification
# --------------------------------------------------------------------------

_DRAFT_CUES = ("draft", "proposed", "proposal", "for review", "for discussion",
               "not yet approved", "under review", "tentative", "v0", "wip")
_FINAL_CUES = ("final policy", "final version", "approved", "notified",
               "in force", "effective from", "circular", "office order",
               "policy", "guideline", "criteria", "norms", "rules")
_CORRECTION_CUES = ("correction", "corrigendum", "corrigenda", "amendment",
                    "amended", "erratum", "revised", "revision", "corrected",
                    "supersedes", "superseded", "overrides", "override",
                    "replaces", "in place of", "stand corrected", "update to",
                    "withdrawn", "withdraws")
_RECORD_CUES = ("record", "transcript", "marksheet", "mark sheet", "certificate",
                "register", "attendance", "verified", "verification", "profile",
                "datasheet", "data sheet", "sheet", "grade card", "result",
                "semester", "enrolment", "enrollment", "roll no")
_MESSAGE_CUES = ("message", "email", "whatsapp", "sms", "dm", "chat", "says",
                 "claims", "request", "appeal", "plea", "humble", "kindly",
                 "please consider", "i am writing", "dear sir", "dear madam",
                 "he told me", "she told me", "promised", "assured", "verbal")


def classify(rec: Record):
    declared = rec.declared_kind.lower()
    text = rec.text.lower()
    kind = KIND_UNKNOWN

    # 1. What the packet says the document is.
    if any(w in declared for w in ("draft", "proposal", "proposed")):
        kind = KIND_POLICY_DRAFT
    elif any(w in declared for w in ("correction", "corrigend", "amendment", "amend", "revision", "revised", "update")):
        kind = KIND_CORRECTION
    elif any(w in declared for w in ("final", "policy", "circular", "order", "guideline", "notice", "rule", "norm")):
        kind = KIND_POLICY_FINAL
    elif any(w in declared for w in ("message", "email", "mail", "whatsapp", "sms", "chat", "note", "appeal", "request", "letter")):
        kind = KIND_MESSAGE
    elif any(w in declared for w in ("record", "transcript", "marksheet", "certificate", "register", "profile", "attendance", "result", "grade", "data")):
        kind = KIND_RECORD

    # 2. Fall back to the wording.
    if kind == KIND_UNKNOWN:
        if any(w in text for w in _CORRECTION_CUES):
            kind = KIND_CORRECTION
        elif any(w in text for w in _DRAFT_CUES):
            kind = KIND_POLICY_DRAFT
        elif any(w in text for w in _MESSAGE_CUES):
            kind = KIND_MESSAGE
        elif any(w in text for w in _RECORD_CUES):
            kind = KIND_RECORD
        elif any(w in text for w in _FINAL_CUES):
            kind = KIND_POLICY_FINAL

    # 3. A message that talks like a policy is still a message.
    if kind == KIND_POLICY_FINAL and any(w in text for w in _MESSAGE_CUES) \
            and not any(w in text for w in ("policy", "criteria", "eligible", "requirement")):
        kind = KIND_MESSAGE

    rec.kind = kind
    rec.authority = AUTHORITY.get(kind, 1)
    rec.date = parse_date(rec.declared_date) or parse_date(rec.text)
    return rec


# --------------------------------------------------------------------------
# References (supersedes / overrides / replaces)
# --------------------------------------------------------------------------

_REF_RE = re.compile(
    r"\b(?:supersedes?|superseded|overrides?|overridden|replaces?|replaced|"
    r"corrects?|corrected|amends?|amended|revises?|revised|withdraws?|withdrawn|"
    r"in\s+place\s+of|instead\s+of|read\s+with|refers?\s+to|per)\b[^.\n]{0,80}",
    re.I)


def extract_refs(rec: Record, known_ids):
    refs = list(rec.meta.get("refs") or [])
    for match in _REF_RE.finditer(rec.text):
        window = match.group(0)
        for token in re.findall(r"\b[A-Za-z]{0,4}\d{1,4}[A-Za-z]?\b", window):
            refs.append(token)
    out = []
    known = {k.lower(): k for k in known_ids}
    for ref in refs:
        ref = _norm_id(ref)
        if not ref:
            continue
        canon = known.get(ref.lower())
        if canon and canon != rec.id and canon not in out:
            out.append(canon)
    rec.refs = out
    return out


# --------------------------------------------------------------------------
# Requirements ("what the policy demands")
# --------------------------------------------------------------------------

_CGPA_WORDS = r"(?:cgpa|gpa|pointer|aggregate\s+marks?|percentage)"
_NUM = r"(\d{1,3}(?:\.\d{1,2})?)"
_MIN_WORDS = r"(?:at\s+least|minimum(?:\s+of)?|min\.?|not\s+less\s+than|>=|of\s+at\s+least|above|over|should\s+be\s+at\s+least)"


def _add_req(rec, attr, op, value, raw):
    if attr in rec.requirements:
        return
    rec.requirements[attr] = (op, value, raw.strip()[:160])


def extract_requirements(rec: Record):
    text = rec.text
    low = text.lower()
    req = rec.requirements

    # CGPA / percentage minimum
    for pattern in (
        _CGPA_WORDS + r"[^.\n]{0,60}?" + _MIN_WORDS + r"\s*" + _NUM,
        _MIN_WORDS + r"\s*" + _NUM + r"\s*(?:/\s*10)?\s*" + _CGPA_WORDS,
        _MIN_WORDS + r"\s*(?:a\s+|an\s+)?" + _CGPA_WORDS + r"\s*(?:of|is|:|=|to\s+be)?\s*" + _NUM,
        r"(?:cgpa|gpa|pointer)\s*(?:of|is|:|=)\s*" + _NUM,
        _CGPA_WORDS + r"[^.\n]{0,80}?(?:revised|amended|corrected|changed|updated|reduced|relaxed|lowered|now)\s*(?:to|is|at|be)?\s*" + _NUM,
        _CGPA_WORDS + r"[^.\n]{0,40}?(?:requirement|threshold|cut-?off)[^.\n]{0,20}?" + _NUM,
    ):
        m = re.search(pattern, low)
        if m:
            val = _to_float(m.group(1))
            if val is not None and 0 < val <= 100:
                attr = "percentage" if ("%" in m.group(0) or "percent" in m.group(0)) else "cgpa"
                _add_req(rec, attr, ">=", val, m.group(0))
                break

    # Active backlogs
    m = re.search(r"(?:at\s+most|maximum(?:\s+of)?|max\.?|no\s+more\s+than|upto|up\s+to|<=)\s*(\d+)\s*(?:active\s+)?backlogs?", low)
    if m:
        _add_req(rec, "active_backlogs", "<=", float(m.group(1)), m.group(0))
    elif re.search(r"(?:zero|no|nil)\s+(?:active\s+)?backlogs?", low):
        _add_req(rec, "active_backlogs", "<=", 0.0, "zero active backlogs")
    elif re.search(r"backlogs?\s+(?:must|should)\s+be\s+(?:zero|nil|cleared)", low):
        _add_req(rec, "active_backlogs", "<=", 0.0, "backlogs must be zero")
    elif re.search(r"(?:all\s+)?backlogs?\s+(?:must\s+be|should\s+be)\s+cleared", low):
        _add_req(rec, "active_backlogs", "<=", 0.0, "backlogs must be cleared")

    # Attendance
    m = re.search(r"attendance[^.\n]{0,40}?" + _MIN_WORDS + r"\s*" + _NUM + r"\s*%", low)
    if not m:
        m = re.search(_MIN_WORDS + r"\s*" + _NUM + r"\s*%\s*(?:of\s+)?attendance", low)
    if not m:
        m = re.search(r"attendance[^.\n]{0,25}?(\d{2,3})\s*%", low)
    if m:
        val = _to_float(m.group(1))
        if val is not None and 0 < val <= 100:
            _add_req(rec, "attendance_pct", ">=", val, m.group(0))
    elif re.search(r"(\d{2,3})\s*%\s*(?:of\s+)?attendance", low):
        m2 = re.search(r"(\d{2,3})\s*%\s*(?:of\s+)?attendance", low)
        val = _to_float(m2.group(1))
        if val is not None and 0 < val <= 100:
            _add_req(rec, "attendance_pct", ">=", val, m2.group(0))

    # Graduation year / batch
    m = re.search(r"(?:graduating|graduation|passing\s+out|pass\s+out|batch(?:\s+of)?|year\s+of\s+passing)[^.\n]{0,25}(20\d{2})", low)
    if not m:
        m = re.search(r"(20\d{2})\s*(?:batch|passing\s+out|graduating)", low)
    if m:
        _add_req(rec, "batch_year", "==", float(m.group(1)), m.group(0))

    # Branch / stream allow-list
    m = re.search(r"(?:branch|branches|stream|discipline|specialisation|specialization)s?\s*[:\-]?\s*([A-Za-z][A-Za-z&/,. ]{2,70})", text, re.I)
    if m:
        blob = m.group(1)
        blob = re.split(r"(?:\.|;|\bwith\b|\bmust\b|\bshould\b|\bhaving\b|\band\s+(?:minimum|no|at\s+least)\b)", blob)[0]
        parts = [re.sub(r"\s+only$", "", p.strip(" .,")).strip() for p in re.split(r"[,/]|\bor\b|\band\b", blob)]
        bad = ("of", "the", "a ", "no ", "pending", "dues", "backlog", "cgpa", "gpa",
               "attendance", "minimum", "must", "should", "required", "and", "or")
        parts = [p for p in parts
                 if 1 < len(p) <= 24 and not any(b in p.lower() for b in bad)]
        if parts:
            _add_req(rec, "branch", "in", [p.lower() for p in parts], m.group(0))

    # Dues
    if re.search(r"(?:no|zero|nil)\s+(?:pending\s+|outstanding\s+)?dues", low) or \
            re.search(r"dues\s+(?:must\s+be|should\s+be|are)\s+(?:cleared|paid|nil|zero)", low):
        _add_req(rec, "dues_cleared", "==", True, "no pending dues")

    # Placement-cell registration
    if re.search(r"(?:must|should)\s+be\s+registered", low) or \
            re.search(r"registration\s+with\s+the\s+placement", low) or \
            re.search(r"registered\s+(?:students|candidates)\s+only", low):
        _add_req(rec, "registered", "==", True, "must be registered with the placement cell")

    # Generic "at least N% in X" requirement
    for m in re.finditer(r"(?:at\s+least|minimum(?:\s+of)?|min\.?)\s*(\d{1,3}(?:\.\d{1,2})?)\s*(%|percent)\s*(?:marks\s+)?(?:in|of)\s+([a-z0-9 ]{3,30})", low):
        val = _to_float(m.group(1))
        attr = _slug(m.group(3))
        if val is not None and attr not in ("cgpa", "attendance"):
            _add_req(rec, attr, ">=", val, m.group(0))

    rec.requirements = req
    return req


# --------------------------------------------------------------------------
# Facts ("what the records say about the student")
# --------------------------------------------------------------------------

def extract_facts(rec: Record):
    text = rec.text
    low = text.lower()
    facts = {}

    m = re.search(r"(?:cgpa|gpa|pointer)\s*(?:is|was|:|=|of|stands\s+at|:)\s*" + _NUM, low)
    if not m:
        m = re.search(_NUM + r"\s*(?:/\s*10\s*)?(?:cgpa|gpa|pointer)", low)
    if not m:
        m = re.search(r"(?:cgpa|gpa|pointer)[^.\n\d]{0,25}" + _NUM, low)
    if m:
        val = _to_float(m.group(1))
        if val is not None and 0 < val <= 10.5:
            facts["cgpa"] = val

    m = re.search(r"(\d+)\s*(?:active\s+)?backlogs?\b", low)
    if m:
        facts["active_backlogs"] = float(m.group(1))
    elif re.search(r"(?:no|zero|nil)\s+(?:active\s+)?backlogs?", low) or \
            re.search(r"backlogs?\s*(?:is|are|:|=)\s*(?:zero|nil|none)", low) or \
            re.search(r"(?:all\s+)?backlogs?\s+(?:are\s+)?(?:cleared|closed|nil)", low):
        facts["active_backlogs"] = 0.0
    elif re.search(r"active\s+backlogs?\s*(?:count)?\s*(?:is|:|=)?\s*0\b", low):
        facts["active_backlogs"] = 0.0

    m = re.search(r"attendance[^.\n]{0,30}?(\d{1,3})\s*%", low)
    if not m:
        m = re.search(r"(\d{1,3})\s*%\s*(?:of\s+)?attendance", low)
    if m:
        val = _to_float(m.group(1))
        if val is not None and 0 <= val <= 100:
            facts["attendance_pct"] = val

    m = re.search(r"(?:batch|graduating|graduation|passing\s+out|year\s+of\s+passing)[^.\n]{0,25}(20\d{2})", low)
    if not m:
        m = re.search(r"(20\d{2})\s*(?:batch|passing\s+out)", low)
    if m:
        facts["batch_year"] = float(m.group(1))

    m = re.search(r"(?:branch|stream|discipline|specialisation|specialization)\s*(?:is|:|=)?\s*([A-Za-z&.]{2,14})", text, re.I)
    if m:
        facts["branch"] = m.group(1).strip(" .,").lower()

    if re.search(r"(?:no|zero|nil)\s+(?:pending\s+|outstanding\s+)?dues", low) or \
            re.search(r"dues\s+(?:cleared|paid|nil|zero|:?\s*0)", low):
        facts["dues_cleared"] = True
    elif re.search(r"(?:pending|outstanding)\s+dues", low):
        facts["dues_cleared"] = False

    if re.search(r"registered\s+(?:with\s+the\s+placement|for\s+the\s+drive|for\s+placement)", low) or \
            re.search(r"placement\s+(?:cell\s+)?registration\s*[:=]?\s*(?:done|complete|confirmed)", low):
        facts["registered"] = True
    elif re.search(r"not\s+registered|registration\s+(?:is\s+)?(?:pending|incomplete)", low):
        facts["registered"] = False

    m = re.search(r"(?:aggregate|percentage|overall\s+marks|total\s+marks)[^.\n]{0,25}?(\d{2,3}(?:\.\d{1,2})?)\s*(?:%|percent)", low)
    if not m:
        m = re.search(r"(\d{2,3}(?:\.\d{1,2})?)\s*(?:%|percent)\s*(?:aggregate|overall)", low)
    if m:
        val = _to_float(m.group(1))
        if val is not None and 0 < val <= 100:
            facts["percentage"] = val

    for m in re.finditer(r"(?:12th|class\s*xii|higher\s+secondary|10th|class\s*x)[^.\n]{0,30}?(\d{2,3}(?:\.\d{1,2})?)\s*%", low):
        label = m.group(0)
        attr = "12th_pct" if ("12" in label[:6] or "xii" in label[:12]) else "10th_pct"
        val = _to_float(m.group(1))
        if val is not None:
            facts[attr] = val

    # explicit verdict language
    if re.search(r"\bnot\s+eligible\b|\bdisqualified\b|\bineligible\b|\brejected\b", low):
        facts["_verdict"] = INELIGIBLE
    elif re.search(r"\beligible\b|\bqualified\b|\bcleared\s+for\s+the\s+drive\b|\bselected\b", low):
        facts.setdefault("_verdict", ELIGIBLE)

    rec.facts = facts
    return facts


_NAME_RE = re.compile(r"\b([A-Z][a-z]{2,15})\b")


def extract_subjects(rec: Record):
    names = set()
    for m in _NAME_RE.finditer(rec.text):
        word = m.group(1)
        if word.lower() in NOT_A_NAME:
            continue
        if m.start() == 0 and rec.text[:1].isupper() and word.lower() in ("dear",):
            continue
        names.add(word)
    rec.subjects = names
    return names


# --------------------------------------------------------------------------
# Optional model assist (off unless ENABLE_LLM=1 and an API key is present)
# --------------------------------------------------------------------------

_LLM_CACHE = {}


def _llm_extract(rec: Record):
    """Best-effort fact extraction for a record the rules could not read.

    Disabled by default. If it fails for any reason the caller carries on with
    the deterministic result, so the service never depends on it.
    """
    if os.environ.get("ENABLE_LLM", "").strip() not in ("1", "true", "yes"):
        return {}
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        return {}
    cache_key = rec.id + "|" + rec.text[:200]
    if cache_key in _LLM_CACHE:
        return _LLM_CACHE[cache_key]
    try:
        import urllib.request
        body = json.dumps({
            "model": os.environ.get("LLM_MODEL", "gpt-4o-mini"),
            "messages": [
                {"role": "system", "content":
                 "Extract student facts as JSON: keys cgpa, active_backlogs, "
                 "attendance_pct, batch_year, branch, dues_cleared, registered. "
                 "Use numbers. Omit unknown keys. Reply with JSON only."},
                {"role": "user", "content": rec.text[:2000]},
            ],
            "temperature": 0,
        }).encode()
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions", data=body,
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode())
        content = payload["choices"][0]["message"]["content"]
        content = re.sub(r"^```(?:json)?|```$", "", content.strip(), flags=re.M).strip()
        data = json.loads(content)
        out = {}
        for k, v in data.items():
            if k in ("cgpa", "active_backlogs", "attendance_pct", "batch_year"):
                val = _to_float(v)
                if val is not None:
                    out[k] = val
            elif k in ("branch",):
                out[k] = str(v).strip().lower()
            elif k in ("dues_cleared", "registered"):
                out[k] = bool(v)
        _LLM_CACHE[cache_key] = out
        return out
    except Exception:
        _LLM_CACHE[cache_key] = {}
        return {}


# --------------------------------------------------------------------------
# Preparing a case: classify, extract, resolve supersession
# --------------------------------------------------------------------------

_REQ_CUES = ("minimum", "at least", "atleast", "not less than", "required",
             "requirement", "criteria", "threshold", "must have", "must be at",
             "eligibility")


def _has_req_cues(text):
    low = text.lower()
    return any(cue in low for cue in _REQ_CUES)


def prepare(payload):
    case_id, question, records = normalise_input(payload)
    ids = [r.id for r in records]
    for rec in records:
        classify(rec)
        extract_refs(rec, ids)
        extract_subjects(rec)
        if rec.kind in (KIND_POLICY_FINAL, KIND_POLICY_DRAFT):
            extract_requirements(rec)
        elif rec.kind == KIND_CORRECTION:
            if _has_req_cues(rec.text) and not re.search(r"(?:cgpa|gpa|pointer)\s*(?:is|was|:|=)", rec.text.lower()):
                extract_requirements(rec)
            else:
                extract_facts(rec)
        else:
            extract_facts(rec)
        if rec.kind == KIND_UNKNOWN and not rec.requirements and not rec.facts:
            extra = _llm_extract(rec)
            if extra:
                rec.facts.update(extra)
    return Case(case_id, question, records)


class Case:
    def __init__(self, case_id, question, records):
        self.case_id = case_id
        self.question = question
        self.records = records
        self.by_id = {r.id: r for r in records}
        self.superseded = {}       # id -> (by_id, reason)
        self.subject = None
        self.subject_tokens = set()
        self._resolve_supersession()
        self._resolve_subject()

    # -- supersession ------------------------------------------------------
    def _resolve_supersession(self):
        for rec in self.records:
            for ref in rec.refs:
                target = self.by_id.get(ref)
                if not target or target.id == rec.id:
                    continue
                if rec.kind == KIND_CORRECTION or rec.authority >= target.authority:
                    reason = "%s %s supersedes it" % (rec.label, rec.id)
                    self.superseded.setdefault(target.id, (rec.id, reason))
                else:
                    reason = "superseded by %s %s" % (rec.label, rec.id)
                    self.superseded.setdefault(target.id, (rec.id, reason))

        finals = [r for r in self.records if r.kind == KIND_POLICY_FINAL
                  and r.id not in self.superseded]
        for draft in [r for r in self.records if r.kind == KIND_POLICY_DRAFT]:
            if draft.id in self.superseded:
                continue
            winner = None
            for final in sorted(finals, key=Record.sort_key, reverse=True):
                if draft.subjects & final.subjects:
                    winner = final
                    break
            if winner is None and len(finals) == 1:
                winner = finals[0]
            if winner is not None:
                self.superseded[draft.id] = (
                    winner.id, "draft policy; final policy %s replaces it" % winner.id)

        for corr in [r for r in self.records if r.kind == KIND_CORRECTION]:
            if not corr.facts:
                continue
            for attr in corr.facts:
                candidates = [r for r in self.records
                              if r is not corr and r.id not in self.superseded
                              and attr in r.facts and r.facts[attr] != corr.facts[attr]
                              and r.authority <= corr.authority
                              and r.kind in (KIND_RECORD, KIND_UNKNOWN, KIND_CORRECTION)]
                if not candidates:
                    continue
                if corr.subjects:
                    narrowed = [c for c in candidates if c.subjects & corr.subjects]
                    candidates = narrowed or candidates
                candidates.sort(key=Record.sort_key)
                target = candidates[-1]
                self.superseded[target.id] = (
                    corr.id, "official correction %s replaces this record" % corr.id)

    # -- subject -----------------------------------------------------------
    def _resolve_subject(self):
        q = self.question
        name = None
        m = re.search(r"\b(?i:does|do|is|can|could|should|will|whether|has|had|would)\s+([A-Z][a-zA-Z]{2,15})\b", q)
        if m and m.group(1).lower() not in NOT_A_NAME:
            name = m.group(1)
        if not name:
            m = re.search(r"\b(?:student|candidate|applicant)\s+([A-Z][a-zA-Z]{2,15})\b", q)
            if m and m.group(1).lower() not in NOT_A_NAME:
                name = m.group(1)
        if not name:
            for m in re.finditer(r"\b([A-Z][a-z]{2,15})\b", q):
                if m.group(1).lower() not in NOT_A_NAME:
                    name = m.group(1)
                    break
        self.subject = name
        self.subject_tokens = {w.lower() for w in re.findall(r"\b[A-Z][a-zA-Z]{2,15}\b", q)
                               if w.lower() not in NOT_A_NAME}


# --------------------------------------------------------------------------
# Decision
# --------------------------------------------------------------------------

def _mentions(rec, name):
    if not name:
        return False
    return re.search(r"\b" + re.escape(name) + r"\b", rec.text, re.I) is not None


def _subject_supported(case):
    if not case.subject:
        return False
    return any(_mentions(r, case.subject) for r in case.records)


def _subject_relevant(case, rec):
    if not case.subject:
        return True
    if _mentions(rec, case.subject):
        return True
    if rec.kind in (KIND_RECORD, KIND_CORRECTION, KIND_MESSAGE):
        others = {n for n in rec.subjects if n.lower() != case.subject.lower()}
        if others:
            return False
    return True


def governing_policy(case):
    finals = [r for r in case.records if r.kind == KIND_POLICY_FINAL and r.id not in case.superseded]
    drafts = [r for r in case.records if r.kind == KIND_POLICY_DRAFT and r.id not in case.superseded]
    pool = finals or drafts
    if not pool:
        return None
    drive_tokens = {t.lower() for t in case.subject_tokens
                    if case.subject is None or t.lower() != case.subject.lower()}
    if drive_tokens:
        matched = [r for r in pool if any(tok in r.text.lower() for tok in drive_tokens)]
        if matched:
            pool = matched
    pool.sort(key=Record.sort_key, reverse=True)
    return pool[0]


def effective_requirements(case, policy):
    reqs = {}
    for attr, (op, value, raw) in policy.requirements.items():
        reqs[attr] = {"op": op, "value": value, "raw": raw, "source": policy.id}
    corrections = [r for r in case.records
                   if r.kind == KIND_CORRECTION and r.id not in case.superseded and r.requirements]
    for corr in sorted(corrections, key=Record.sort_key):
        for attr, (op, value, raw) in corr.requirements.items():
            reqs[attr] = {"op": op, "value": value, "raw": raw, "source": corr.id}
    return reqs


def fact_for(case, attr, subject_supported):
    candidates = []
    for rec in case.records:
        if rec.id in case.superseded:
            continue
        if rec.kind not in (KIND_RECORD, KIND_CORRECTION, KIND_UNKNOWN):
            continue
        if attr not in rec.facts:
            continue
        if subject_supported and not _subject_relevant(case, rec):
            continue
        candidates.append(rec)
    if not candidates:
        return None, []
    candidates.sort(key=Record.sort_key, reverse=True)
    top = candidates[0]
    conflict = [r for r in candidates[1:]
                if r.authority == top.authority and r.date == top.date
                and r.facts[attr] != top.facts[attr]]
    if conflict:
        return None, [top, conflict[0]]
    return top, []


def _check(op, required, actual):
    try:
        if op == "in":
            allowed = [str(x).lower().strip() for x in required]
            value = str(actual).lower().strip()
            return any(value == a or value.startswith(a) or a in value for a in allowed)
        if op == "==":
            if isinstance(required, bool) or isinstance(actual, bool):
                return bool(actual) == bool(required)
            return abs(float(actual) - float(required)) < 1e-9
        req = float(required)
        act = float(actual)
        if op == ">=":
            return act >= req - 1e-9
        if op == "<=":
            return act <= req + 1e-9
    except Exception:
        return False
    return False


def _fmt_value(attr, value):
    if isinstance(value, bool):
        return "yes" if value else "no"
    if attr in ("cgpa", "attendance_pct"):
        return ("%g" % float(value)) + ("%" if attr.endswith("pct") else "")
    if attr == "active_backlogs":
        return "%g active backlog(s)" % float(value)
    if attr == "batch_year":
        return str(int(float(value)))
    return str(value)


_ATTR_LABEL = {
    "cgpa": "CGPA",
    "percentage": "aggregate percentage",
    "active_backlogs": "active backlogs",
    "attendance_pct": "attendance",
    "batch_year": "graduation year",
    "branch": "branch",
    "dues_cleared": "dues cleared",
    "registered": "placement-cell registration",
}


def _attr_label(attr):
    return _ATTR_LABEL.get(attr, attr.replace("_", " "))


def _requirement_text(attr, op, value):
    label = _attr_label(attr)
    if attr == "active_backlogs" and op == "<=" and float(value) == 0:
        return "no active backlogs"
    if attr == "active_backlogs" and op == "<=":
        return "at most %g active backlogs" % float(value)
    if op == ">=":
        return "%s at least %s" % (label, _fmt_value(attr, value))
    if op == "<=":
        return "%s at most %s" % (label, _fmt_value(attr, value))
    if op == "in":
        return "%s one of: %s" % (label, ", ".join(str(v).upper() for v in value))
    return "%s is %s" % (label, _fmt_value(attr, value))


def decide(payload):
    """Public entry point. Returns a result dict. Never raises."""
    case = prepare(payload)
    subject_supported = _subject_supported(case)
    policy = governing_policy(case)

    result = {
        "case_id": case.case_id,
        "decision": INSUFFICIENT,
        "evidence": [],
        "explanation": "",
        "cited": [],
        "not_cited": [],
        "trace": {
            "subject": case.subject if subject_supported else None,
            "governing_policy": None,
            "requirements": [],
            "facts": [],
            "conflicts": [],
            "missing": [],
            "superseded": {k: v[1] for k, v in case.superseded.items()},
        },
    }

    reqs = effective_requirements(case, policy) if policy else {}
    if policy:
        result["trace"]["governing_policy"] = {
            "id": policy.id,
            "kind": policy.label,
            "text": policy.text[:400],
        }

    evidence = []
    reasons = {}

    def cite(rid, reason):
        if rid and rid not in evidence and len(evidence) < 5:
            evidence.append(rid)
            reasons.setdefault(rid, reason)

    if reqs:
        fails = []
        missing = []
        conflicts = []
        passes = []
        for attr, spec in reqs.items():
            rec, conflict = fact_for(case, attr, subject_supported)
            if conflict:
                conflicts.append((attr, spec, conflict))
                continue
            if rec is None:
                missing.append((attr, spec))
                continue
            ok = _check(spec["op"], spec["value"], rec.facts[attr])
            entry = {
                "attribute": attr,
                "requirement": _requirement_text(attr, spec["op"], spec["value"]),
                "actual": _fmt_value(attr, rec.facts[attr]),
                "source": rec.id,
                "pass": ok,
            }
            result["trace"]["requirements"].append(entry)
            (passes if ok else fails).append((attr, spec, rec, entry))

        for attr, spec, conflict in conflicts:
            result["trace"]["conflicts"].append({
                "attribute": attr,
                "requirement": _requirement_text(attr, spec["op"], spec["value"]),
                "records": [r.id for r in conflict],
                "values": [_fmt_value(attr, r.facts[attr]) for r in conflict],
            })
        for attr, spec in missing:
            result["trace"]["missing"].append({
                "attribute": attr,
                "requirement": _requirement_text(attr, spec["op"], spec["value"]),
            })

        cite(policy.id, "%s in force; sets the criteria (%s)" % (
            policy.label, "; ".join(sorted({_requirement_text(a, s["op"], s["value"]) for a, s in reqs.items()}))))
        for attr, spec in reqs.items():
            if spec["source"] != policy.id:
                cite(spec["source"], "%s changes the %s requirement to %s" % (
                    case.by_id[spec["source"]].label, _attr_label(attr),
                    _fmt_value(attr, spec["value"])))

        if fails:
            result["decision"] = INELIGIBLE
            for attr, spec, rec, entry in fails:
                cite(rec.id, "%s shows %s, below the required %s" % (
                    rec.label, entry["actual"], _requirement_text(attr, spec["op"], spec["value"])))
            first = fails[0][3]
            result["explanation"] = (
                "A proven disqualifier settles it: %s requires %s, and %s records %s."
                % (policy.id, first["requirement"], first["source"], first["actual"]))
        elif conflicts:
            result["decision"] = INSUFFICIENT
            for attr, spec, conflict in conflicts:
                for rec in conflict:
                    cite(rec.id, "%s says %s = %s; another record of equal authority disagrees"
                         % (rec.label, _attr_label(attr), _fmt_value(attr, rec.facts[attr])))
            result["explanation"] = (
                "Two records of equal authority disagree on %s, so the answer cannot be settled."
                % _attr_label(conflicts[0][0]))
        elif missing:
            result["decision"] = INSUFFICIENT
            for attr, spec, rec, entry in passes:
                cite(rec.id, "%s shows %s (%s)" % (rec.label, entry["actual"], entry["requirement"]))
            result["explanation"] = (
                "The packet has no record for %s, which %s requires."
                % (" and ".join(_attr_label(a) for a, _ in missing), policy.id))
        else:
            result["decision"] = ELIGIBLE
            for attr, spec, rec, entry in passes:
                cite(rec.id, "%s shows %s, meeting %s" % (
                    rec.label, entry["actual"], entry["requirement"]))
            result["explanation"] = "Every requirement in %s is met by the records." % policy.id
    else:
        # No usable policy: fall back to explicit verdict language, else say so.
        active = [r for r in case.records if r.id not in case.superseded]
        verdicts = [r for r in active
                    if r.kind in (KIND_RECORD, KIND_CORRECTION) and r.facts.get("_verdict")]
        if verdicts:
            verdicts.sort(key=Record.sort_key, reverse=True)
            winner = verdicts[0]
            result["decision"] = winner.facts["_verdict"]
            cite(winner.id, "%s states the outcome directly" % winner.label)
            if policy:
                cite(policy.id, "%s supplies the criteria" % policy.label)
            result["explanation"] = "No machine-readable criteria found; %s states the outcome." % winner.id
        else:
            scored = []
            words = {w for w in re.findall(r"[a-z]{4,}", case.question.lower())}
            for rec in active:
                if rec.kind == KIND_MESSAGE:
                    continue
                overlap = len(words & set(re.findall(r"[a-z]{4,}", rec.text.lower())))
                scored.append((overlap, rec.authority, rec.sort_key(), rec))
            scored.sort(key=lambda t: (t[0], t[1], t[2]), reverse=True)
            for _, _, _, rec in scored[:2]:
                cite(rec.id, "closest record in the packet")
            result["decision"] = INSUFFICIENT
            result["explanation"] = (
                "The packet contains no criteria this engine can read, so no decision is provable.")

    if not evidence and case.records:
        cite(case.records[0].id, "closest available record; no decision rule could be applied")
    result["evidence"] = evidence[:5]
    result["cited"] = [{"id": rid, "reason": reasons.get(rid, "")} for rid in result["evidence"]]

    cited_ids = set(result["evidence"])
    for rec in case.records:
        if rec.id in cited_ids:
            continue
        if rec.id in case.superseded:
            reason = case.superseded[rec.id][1]
        elif rec.kind == KIND_MESSAGE:
            reason = "persuasive message; it has no authority over the policy or the records"
        elif rec.kind == KIND_POLICY_DRAFT:
            reason = "draft policy; a final policy governs instead"
        elif subject_supported and not _subject_relevant(case, rec):
            reason = "about another student, not the one asked about"
        elif rec.kind == KIND_POLICY_FINAL:
            reason = "another policy; not the one governing this question"
        else:
            reason = "not needed to prove the decision"
        result["not_cited"].append({"id": rec.id, "kind": rec.label, "reason": reason})
    return result
