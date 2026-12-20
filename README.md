# Context War

A decision engine for a fictional campus placement office. You give it a question
and a packet of short records (policy drafts, final policies, official records,
corrections, persuasive messages). It answers one thing:

- **Does this student qualify?** `eligible` / `ineligible` / `insufficient_info`
- **Which records prove it?** one to five record ids, and nothing else.

Built for **Klymb Vibe Code Hackathon - Problem 1 (Context War)**.

- Live URL: `https://klymb-context-war-906.vercel.app`
- Deployed commit: `038b74a` (the app build, including the friendly UI rebuild; README-only commits after it do not change the running service)
- Demo UI: the root URL of the deployment

The decision is made by plain deterministic Python. No language model runs in the
decision path, so the same packet always gives the same answer, and the service
works with no API key.

---

## Run it locally

Needs Python 3.9 or newer. Nothing else.

```bash
pip install -r requirements.txt
python -m uvicorn app:app --reload --port 8000
```

Then open <http://127.0.0.1:8000/> - the page loads the published demo case and
shows the decision, the cited records, the records deliberately left out, and the
requirement-by-requirement trace.

Run the self-tests (16 cases, no server needed):

```bash
python tests.py
```

Against a running or deployed server as well:

```bash
python tests.py --url http://127.0.0.1:8000
python tests.py --url https://klymb-context-war-906.vercel.app
```

---

## Endpoint contract

### `POST /api/context-war`

Request (the shape the problem statement describes; the parser is deliberately
forgiving, see below):

```json
{
  "case_id": "demo-nexa",
  "question": "Does Asha qualify for the Nexa drive?",
  "documents": [
    {"id": "D1", "type": "final_policy", "date": "2026-12-10",
     "text": "Final policy for the Nexa drive: a student must have a CGPA of at least 7.0 and zero active backlogs."},
    {"id": "D2", "type": "draft_policy", "date": "2026-11-20",
     "text": "Draft policy for the Nexa drive: minimum CGPA 7.5 and no active backlogs."},
    {"id": "D3", "type": "official_record", "date": "2026-12-12",
     "text": "Asha's CGPA is 7.2, verified by the examination cell."},
    {"id": "D4", "type": "message", "date": "2026-12-13",
     "text": "Sir, the director promised Asha an exception. Kindly consider."},
    {"id": "D5", "type": "official_record", "date": "2026-12-12",
     "text": "Asha has no active backlogs."}
  ]
}
```

Response:

```json
{
  "decision": "eligible",
  "evidence": ["D1", "D3", "D5"],
  "case_id": "demo-nexa"
}
```

That is the published demo case, and it returns the published answer: `eligible`
with `D1, D3, D5`, which is the full 100 points by the rubric (40 decision +
60 evidence). `D2` is the draft the final policy replaced; `D4` is a message with
no authority.

Guarantees:

- `decision` is always one of `eligible`, `ineligible`, `insufficient_info`.
- `evidence` is always 1-5 **distinct ids that exist in the request**, most
  important first. The only exception is a request with no documents at all,
  where there is nothing to cite.
- HTTP 200 always. No 500s: every route is wrapped, and an internal failure still
  answers with a valid `insufficient_info` body.
- Never an unknown id, never a duplicate, never more than five.

### `POST /api/analyze`

Same engine, richer JSON for the UI: `explanation`, `cited` (id + one-line reason),
`not_cited` (id + why it was left out), and `trace` (governing document,
requirements vs records, conflicts, missing facts, superseded records).

### `GET /api/samples`, `GET /api/health`, `GET /`

Sample packets as JSON, a liveness check, and the demo page.

### Forgiving input

Judges' harnesses differ, so the parser accepts `case_id` / `caseId` / `id`,
`question` / `query` / `prompt`, and `documents` / `docs` / `records` / `packet`.
Documents may be objects (`id`, `type`/`kind`, `date`, `text`/`content`/`body`), a
map of `id -> text`, or plain strings like `"D3: Asha's CGPA is 7.2"`. A body that
is not JSON at all still gets a valid response, and any POST path is treated as a
case.

---

## How the engine decides

Seven steps, all in `api/engine.py`.

1. **Normalise.** Every document becomes a record with an id, text, declared kind,
   and date. Missing ids get a stable placeholder (`D1`, `D2`, ...).
2. **Classify and rank authority.** Each record is a *final policy* (5),
   *correction* (4), *official record* (3), *draft policy* (2), or *message* (1).
   The declared `type` is used first, then wording cues ("draft", "not yet
   approved", "corrigendum", "kindly consider", "marksheet").
3. **Resolve what still stands.** Three supersession rules, from the problem
   statement:
   - an explicit reference ("supersedes D2", `"supersedes": ["D2"]`) retires the
     record it names;
   - a final policy retires the draft policy for the same drive;
   - an official correction retires the earlier record that states the same fact.
   Superseded records are never cited and never influence the answer.
4. **Read the criteria.** From the governing policy (the newest active final
   policy, preferring one that names the drive in the question): CGPA or
   percentage minimums, active-backlog limits, attendance minimums, graduation
   year, branch allow-lists, dues, placement-cell registration, and generic
   "at least N% in X" thresholds. A correction that revises a threshold replaces
   that requirement and is cited alongside the policy.
5. **Read the facts.** From active official records and corrections only: CGPA,
   active backlogs, attendance, batch, branch, dues, registration, 10th/12th
   percentages. Messages are parsed for display but **never** used as facts - a
   persuasive message cannot create eligibility. Facts follow the student named
   in the question, so records about other students in the same packet are
   ignored.
6. **Evaluate.** A proven disqualifier settles it: any failed requirement means
   `ineligible`. Otherwise a missing required fact, or two records of equal
   authority disagreeing on the fact that matters, means `insufficient_info`.
   Only when every requirement is met by an active record is the answer
   `eligible`.
7. **Choose the evidence.** The smallest set that proves the decision, ordered by
   importance:
   - `eligible`: the governing policy, then the record behind each requirement;
   - `ineligible`: the governing policy, then the record that fails (a proven
     disqualifier needs nothing else);
   - `insufficient_info`: the policy, plus the two conflicting records when the
     problem is a conflict, or the records that *are* on file when the problem is
     a gap. Missing records cannot be cited, so the policy that creates the
     requirement carries the citation.

If the packet has no readable criteria at all, the engine falls back to explicit
verdict language in the records ("not eligible", "cleared for the drive"); if
there is none, it says `insufficient_info` rather than guessing.

### Why padding is worse than a short set

Evidence scores `120 x matching / (submitted + expected)`. Citing three correct
records and two irrelevant ones turns 60 points into 45. So the engine cites the
policy plus only the records that carry a requirement, and it will drop a
requirement's record rather than exceed five citations.

### The optional model hook

`api/engine.py` has one place where a model may be used: if a record's kind is
unknown and the rules extract neither a criterion nor a fact from it, and
`ENABLE_LLM=1` plus `OPENAI_API_KEY` are set, the record's text is sent for fact
extraction and the result is cached in memory. It is off by default, has an
8-second timeout, and every failure path falls back to the deterministic result.
The deployment runs without it and needs no key.

---

## Tests

`tests.py` runs the engine directly (no server) and prints one line per case:

| # | Case | Expected |
|---|------|----------|
| 1 | Published demo case | `eligible`, D1 D3 D5 |
| 2 | Outdated draft superseded by final policy | `eligible`, draft not cited |
| 3 | Correction overrides an earlier record | `ineligible`, correction cited |
| 4 | Missing record (no attendance anywhere) | `insufficient_info` |
| 5 | Two records of equal authority in conflict | `insufficient_info`, both cited |
| 6 | Persuasive message claiming an exception | `ineligible`, message not cited |
| 7 | One changed fact (7.2 -> 6.9) | flips `eligible` -> `ineligible` |
| 8 | Packet mixing several students | facts follow the student asked about |
| 9 | Junk input: empty, no docs, garbage, dict docs, camelCase keys | valid response, never a crash |
| 10 | Active backlog disqualifier | `ineligible` |
| 11 | Corrigendum that lowers the CGPA bar | `eligible`, corrigendum cited |

Every case also asserts the output contract: valid decision, 1-5 distinct ids,
every id present in the packet.

```
$ python tests.py
...
16 passed, 0 failed
```

---

## Layout

```
app.py             FastAPI app: routes, body parsing, never-500 fallback
api/index.py       Vercel entrypoint (re-exports app)
api/engine.py      the engine: classify, resolve, evaluate, cite
api/ui.py          the demo page (single file, no CDN, no build step)
api/samples.py     the published demo case plus seven sample packets
tests.py           self-tests (engine + optional live endpoint)
vercel.json        deploy config (Mumbai region, /api/context-war fallback route)
requirements.txt   fastapi, uvicorn
```

---

## What was pre-built and disclosed

Per the hackathon rule that anything pre-built must be disclosed:

- **Built during the hackathon window** (19-20 Dec 2026), with an AI agent doing
  the code generation from the prompts in `PROMPTS.md`. No code was written before
  kickoff.
- **Third-party code:** none beyond the `fastapi` and `uvicorn` packages. The UI is
  hand-written HTML/CSS/JS in `api/ui.py` with no CDN, no framework and no build
  step.
- **No API keys, no personal data, no private services.** All names, companies and
  records are fictional.
- **The sample packets in `api/samples.py`** are of our own making, except the
  first one, which is the demo case from the public problem statement.

## Limits

- The engine reads English records. Wording far outside the phrasings above will
  fall through to the fallback path, which prefers `insufficient_info` over a guess.
- Criteria are matched by attribute (CGPA, backlogs, attendance, batch, branch,
  dues, registration, percentage-in-subject). A policy built on a criterion
  outside that list is not evaluated.
- Dates are used for ordering only; a policy that is "effective from" a future
  date is not modelled as not-yet-in-force.
