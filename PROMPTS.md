# PROMPTS.md - AI-usage log

How this was built, in order. The tool was **Instinct**, my AI agent: I wrote the
instructions, it wrote the code, I read the output and pushed back where it was
wrong. Log kept during the build session on 19-20 December 2026; the prompts
below are reproduced as given, including the correction turns, because those are
the interesting part.

Time spent: about three hours of steering across the two evenings.

---

### 1. Scope the problem before any code

> Read the live Klymb Vibe Code page first - https://www.klymb.ai/hackathons/klymb-vibe-code -
> and quote the Problem 1 section back to me exactly. I am not building anything until
> I know the endpoint, the output shape and the scoring formula, because the scoring
> decides the architecture.

Result: the page confirmed `POST /api/context-war`, `decision` + `evidence` (1-5
distinct ids), decision 40 points, evidence 60 points as
`120 x matching / (submitted + expected)`, and that invalid output scores zero.
That formula is why the design is "smallest set", not "most relevant records".

### 2. Set the architecture in one instruction

> Build a small Python service, FastAPI, one endpoint. Rules: (1) the decision must be
> deterministic Python, not a model guess - same input, same output; (2) a model may only
> be used to extract facts from messy text, optional and cached, so the service still works
> with no API key; (3) it must never return a 500 - wrap everything and on any internal
> failure still return a valid insufficient_info body with a safe evidence list.

Reason for rule 1: the demo case is checkable by hand, so a model that changes its
mind between runs is a liability. Reason for rule 3: invalid output is worth zero,
so a crash is worse than a wrong-but-valid answer.

### 3. Make the record model explicit

> Parse records generically, do not hardcode the demo ids. Every record needs: id, kind,
> authority level, date, supersedes/overrides references, and status. Then resolve which
> policy currently governs: a final policy replaces its draft, an official correction
> replaces the earlier record, an explicit "supersedes D2" retires D2.

This is the heart of the problem. The engine ranks authority final policy 5 >
correction 4 > official record 3 > draft 2 > message 1, and never cites a record it
has retired.

### 4. Pin the evidence rules to the scoring formula

> Evidence selection: only ids that exist in the input, deduplicated, 1-5, ordered by
> importance. A proven disqualifier is enough to rule the student out. When the answer is
> insufficient_info, cite the records that are contradictory - and for a missing record,
> cite the policy that creates the requirement, because you cannot cite an absence.

Padding is punished: three right ids plus two irrelevant ones drops 60 points to 45,
so the engine cites the policy plus only the records that carry a requirement.

### 5. Ask for the tests first, not the UI

> Before any UI, write self-test cases of your own: outdated draft superseded by final
> policy, a correction overriding a record, a missing record forcing insufficient_info, two
> records of equal authority in conflict, a persuasive message claiming an exception
> (must be ignored), and one changed fact that flips the answer. Each test asserts the exact
> decision and the exact evidence set.

Twelve assertions plus five junk-input cases. Three of them failed on the first run,
which is the next three prompts.

### 6. First failure: the requirement parser silently found nothing

> The demo case returns insufficient_info. Debug the extractor on the policy sentence
> "a student must have a CGPA of at least 7.0 and zero active backlogs" and tell me what it
> actually parsed before changing anything.

Cause: the extractor wrote into the record and then overwrote it with an empty local
dict at the end of the function. One-line fix. Lesson I wrote down for the log: when a
rule-based parser returns nothing, print what it parsed instead of rewriting the regex.

### 7. Second failure: two policy phrasings missed

> "minimum CGPA 7.5" and "the minimum CGPA requirement is revised to 6.5" are both ignored.
> Add patterns for "minimum <attribute> <value>" and for a corrigendum that revises a
> threshold, and make the corrigendum replace the original requirement rather than sit
> beside it.

That is how a correction to the policy itself gets handled: the corrigendum becomes the
requirement source and is cited next to the policy.

### 8. Third failure: the engine read another student's CGPA

> The distractor test fails - the packet has records for Kabir and Ishita, and the engine
> used Kabir's 6.1 CGPA for Ayesha. Facts must follow the student named in the question,
> and a record that mentions a different name only must not count.

Root cause was worse than the symptom: the question "Does Ayesha qualify" was parsed as
the subject "Does", so the name filter never engaged and every record looked relevant.
Fixed by matching the question verb case-insensitively and adding a stop-word list.

### 9. Build the page only after the engine was green

> Now a single-file UI, no CDN and no build step: load a sample packet, show the decision,
> the cited records with a one-line reason each, and the records deliberately not cited with
> the reason they were dropped. Also show the requirement-vs-record table so a judge can see
> the reasoning without reading the source.

The "deliberately not cited" panel is the product-judgment part: it makes the
minimal-evidence rule visible instead of looking like records went missing.

### 10. Deploy so a beginner can follow it

> Give me a Vercel deploy that works from the GitHub web upload: api/index.py entrypoint,
> vercel.json, requirements.txt, and a 10-step guide with the exact clicks. Assume I have
> never deployed anything.

Kept the app as one FastAPI `app` in `app.py` (the entrypoint Vercel looks for) with
`api/index.py` re-exporting it, so the same code runs locally and live.

### 11. Verify, do not assume

> Start the server, POST the demo case, POST junk, POST an empty body, and run the tests
> against the live endpoint. Screenshot the page in all three decision states and show me.

The demo case returned `eligible` with `D1, D3, D5` over HTTP, junk bodies returned a
valid `insufficient_info` with 200, and 16/16 tests passed against the running server.

### 12. Make the page friendly for someone who is not technical

> The UI feels heavy and technical. Look at two or three simple, friendly product UIs, pick
> one style, and rebuild the same page in it: less text, bigger elements, clear steps,
> icons, and an answer a first-time visitor understands without reading anything else.
> Same functionality, nothing faked.

Compared how Wise, Perplexity and Linear put one job on one screen: one question, one
obvious action, the answer in plain words, and the supporting detail folded away. The page
became a light single-column layout - eight named cases as one-tap cards, the question as
the headline, a plain verdict ("Yes. 3 records prove it."), numbered source cards that
quote each record, "records left out" and "how this was decided" folds, and an optional
paste-your-own-case box. Every line on the page still comes from the engine's own response
or from the record text: no new data, no invented reasons, no model in the decision path.

### 13. Warm the colours up

> The palette feels cold and generic. Use three colours that hold together - a base, a
> darker shade, and one accent that ties them - and make it feel premium. Use emoji only
> if they sit with the new colours.

Moved to a warm ivory base, near-black ink for text, and a bronze accent used for the
button, the step numbers, the selected case and the evidence markers. The verdict colours
were muted to match: deep green, brick red, olive amber. No emoji: the status marks are
drawn icons, and coloured emoji fought the muted palette instead of sitting in it.

---

## What I would do with more time

- More phrasings for criteria (a policy written as a table, or as "CGPA >= 7.0" in
  symbols).
- A "why not this record" explanation that quotes the sentence, not just the rule name.
- Property tests: generate random packets where the answer is known by construction and
  check the engine never cites a superseded record.
