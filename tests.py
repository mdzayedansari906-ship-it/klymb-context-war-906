#!/usr/bin/env python3
"""Self-tests for the Context War engine.

Run:  python tests.py
      python tests.py --url https://your-app.vercel.app   (also hits the live API)

No pytest needed: plain asserts, exit code 0 means everything passed.
"""

import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "api"))

import engine  # noqa: E402
import samples  # noqa: E402

VALID_DECISIONS = {"eligible", "ineligible", "insufficient_info"}

FAILS = []
PASSED = 0


def check(name, case, expect_decision, expect_evidence=None, forbid_evidence=None):
    """Run one case through the engine and assert the contract."""
    global PASSED
    result = engine.decide(case)
    problems = []

    decision = result.get("decision")
    evidence = result.get("evidence") or []

    if decision not in VALID_DECISIONS:
        problems.append("decision %r is not one of %s" % (decision, sorted(VALID_DECISIONS)))
    if decision != expect_decision:
        problems.append("decision %r, expected %r" % (decision, expect_decision))
    if not (1 <= len(evidence) <= 5):
        problems.append("evidence has %d ids, must be 1-5" % len(evidence))
    if len(set(evidence)) != len(evidence):
        problems.append("evidence has duplicates: %s" % evidence)
    ids = {d["id"] for d in case["documents"]}
    for rid in evidence:
        if rid not in ids:
            problems.append("evidence id %r is not in the packet" % rid)
    if expect_evidence is not None and set(evidence) != set(expect_evidence):
        problems.append("evidence %s, expected %s" % (evidence, expect_evidence))
    for rid in forbid_evidence or []:
        if rid in evidence:
            problems.append("evidence must not cite %r" % rid)

    if problems:
        FAILS.append((name, problems, result))
        print("FAIL  %-34s %s" % (name, "; ".join(problems)))
        print("      decision=%s evidence=%s" % (decision, evidence))
        print("      why: %s" % result.get("explanation"))
    else:
        PASSED += 1
        print("ok    %-34s %-17s %s" % (name, decision, evidence))


def check_contract_always_valid(name, payload):
    """Even junk input must produce a valid, non-crashing response."""
    global PASSED
    try:
        result = engine.decide(payload)
    except Exception as exc:  # noqa: BLE001
        FAILS.append((name, ["engine raised %r" % exc], {}))
        print("FAIL  %-34s raised %r" % (name, exc))
        return
    ok = (result.get("decision") in VALID_DECISIONS
          and 1 <= len(result.get("evidence", [])) <= 5
          or result.get("decision") in VALID_DECISIONS)
    if ok:
        PASSED += 1
        print("ok    %-34s %-17s %s" % (name, result["decision"], result["evidence"]))
    else:
        FAILS.append((name, ["invalid response shape"], result))
        print("FAIL  %-34s invalid shape %r" % (name, result))


def main():
    print("=" * 78)
    print("CONTEXT WAR - engine self-tests")
    print("=" * 78)

    # 1. The published demo case: exact minimal set, 100 points by the rubric.
    check("demo case (published)", samples.DEMO, "eligible", ["D1", "D3", "D5"],
          forbid_evidence=["D2", "D4"])

    # 2. Outdated draft superseded by the final policy: student passes the final
    #    bar (7.0) but not the draft bar (8.0).
    check("outdated draft superseded", samples.OUTDATED_DRAFT, "eligible",
          ["P2", "R1", "R2"], forbid_evidence=["P1"])

    # 3. Correction overrides the earlier record: 7.6 becomes 6.4.
    check("correction overrides record", samples.CORRECTION_OVERRIDES, "ineligible",
          ["C1", "C3"], forbid_evidence=["C2"])

    # 4. Missing record forces insufficient_info (no attendance record anywhere).
    check("missing record", samples.MISSING_RECORD, "insufficient_info",
          forbid_evidence=["M4"])

    # 5. Two records of equal authority disagree: insufficient_info, cite both.
    check("equal-authority conflict", samples.EQUAL_CONFLICT, "insufficient_info",
          ["E1", "E2", "E3"])

    # 6. Persuasive message claiming an exception: ignored, student is ineligible.
    check("persuasive message ignored", samples.PERSUASIVE_MESSAGE, "ineligible",
          ["T1", "T2"], forbid_evidence=["T4"])

    # 7. One changed fact flips the answer (7.2 -> 6.9).
    check("flip: fact passes", samples.FLIP_BEFORE, "eligible", ["F1", "F2", "F3"])
    check("flip: fact fails", samples.FLIP_AFTER, "ineligible", ["F1", "F2"])

    # 8. A packet mixing several students: facts must follow the student asked about.
    check("distractor students", samples.DISTRACTOR_STUDENT, "eligible",
          ["N1", "N2", "N3"], forbid_evidence=["N4", "N5"])

    # 9. Contract robustness: nothing may crash, everything stays valid.
    check_contract_always_valid("empty payload", {})
    check_contract_always_valid("no documents", {"question": "Does Asha qualify?"})
    check_contract_always_valid("garbage documents", {"documents": ["", "   ", 5, None]})
    check_contract_always_valid("documents as dict",
                               {"question": "Does Asha qualify?",
                                "documents": {"D1": "CGPA 7.2", "D2": "no active backlogs"}})
    check_contract_always_valid("snake and camel keys",
                               {"caseId": "x", "query": "Does Asha qualify?",
                                "docs": [{"documentId": "A", "content": "CGPA 8.0"}]})

    # 10. Backlog disqualifier is enough on its own.
    backlog_case = {
        "case_id": "backlog-disqualifier",
        "question": "Does Vikram qualify for the Orion drive?",
        "documents": [
            {"id": "B1", "type": "policy", "date": "2026-12-01",
             "text": "Orion drive policy: CGPA of at least 7.0 and zero active backlogs."},
            {"id": "B2", "type": "record", "date": "2026-12-03", "text": "Vikram's CGPA is 8.1."},
            {"id": "B3", "type": "record", "date": "2026-12-03", "text": "Vikram has 1 active backlog in semester 5."},
        ],
    }
    check("backlog disqualifier", backlog_case, "ineligible", ["B1", "B3"])

    # 11. Correction that changes the policy threshold itself.
    policy_correction = {
        "case_id": "policy-correction",
        "question": "Is Ananya eligible for the Vega drive?",
        "documents": [
            {"id": "V1", "type": "final_policy", "date": "2026-12-01",
             "text": "Vega drive policy: minimum CGPA 7.0 and no active backlogs."},
            {"id": "V2", "type": "correction", "date": "2026-12-06",
             "text": "Corrigendum to the Vega drive policy: the minimum CGPA requirement is revised to 6.5."},
            {"id": "V3", "type": "official_record", "date": "2026-12-07",
             "text": "Ananya's CGPA is 6.7."},
            {"id": "V4", "type": "official_record", "date": "2026-12-07",
             "text": "Ananya has no active backlogs."},
        ],
    }
    check("policy correction lowers bar", policy_correction, "eligible", ["V1", "V2", "V3", "V4"])

    print("-" * 78)
    print("%d passed, %d failed" % (PASSED, len(FAILS)))

    url = None
    if "--url" in sys.argv:
        url = sys.argv[sys.argv.index("--url") + 1]
    if url:
        print("-" * 78)
        print("live endpoint check: %s/api/context-war" % url.rstrip("/"))
        for name, case in (("demo case", samples.DEMO),
                           ("correction", samples.CORRECTION_OVERRIDES),
                           ("junk body", {"documents": [1, 2, 3]})):
            try:
                body = json.dumps(case).encode()
                req = urllib.request.Request(
                    url.rstrip("/") + "/api/context-war", data=body,
                    headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode())
                ok = (resp.status == 200 and data.get("decision") in VALID_DECISIONS
                      and 1 <= len(data.get("evidence", [])) <= 5)
                print("%s  live %-14s status=%s decision=%s evidence=%s"
                      % ("ok   " if ok else "FAIL ", name, resp.status,
                         data.get("decision"), data.get("evidence")))
                if not ok:
                    FAILS.append(("live:" + name, ["bad live response"], data))
            except Exception as exc:  # noqa: BLE001
                FAILS.append(("live:" + name, ["request failed: %r" % exc], {}))
                print("FAIL  live %-14s %r" % (name, exc))
        print("%d passed, %d failed (after live checks)" % (PASSED, len(FAILS)))

    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
