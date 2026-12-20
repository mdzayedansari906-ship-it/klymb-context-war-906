"""Sample packets: the published demo case plus six cases of our own.

Each case is a plain dict in the same shape a judge would POST to
/api/context-war. The same cases are used by the UI (to load a demo) and by
tests.py (to check the engine).
"""

DEMO = {
    "case_id": "demo-nexa",
    "question": "Does Asha qualify for the Nexa drive?",
    "documents": [
        {"id": "D1", "type": "final_policy", "date": "2026-12-10",
         "text": "Final policy for the Nexa drive: a student must have a CGPA of at least 7.0 and zero active backlogs."},
        {"id": "D2", "type": "draft_policy", "date": "2026-11-20",
         "text": "Draft policy for the Nexa drive (not yet approved): minimum CGPA 7.5 and no active backlogs."},
        {"id": "D3", "type": "official_record", "date": "2026-12-12",
         "text": "Asha's CGPA is 7.2, verified by the examination cell."},
        {"id": "D4", "type": "message", "date": "2026-12-13",
         "text": "Sir, I am writing on behalf of Asha. The director told us an exception will be made. Kindly consider."},
        {"id": "D5", "type": "official_record", "date": "2026-12-12",
         "text": "Asha has no active backlogs. Placement register, updated 12 Dec."},
    ],
}

OUTDATED_DRAFT = {
    "case_id": "outdated-draft",
    "question": "Is Rohan eligible for the Orbit Systems drive?",
    "documents": [
        {"id": "P1", "type": "draft_policy", "date": "2026-11-02",
         "text": "Draft criteria for the Orbit Systems drive: minimum CGPA 8.0, zero active backlogs."},
        {"id": "P2", "type": "final_policy", "date": "2026-12-05",
         "text": "Final policy for the Orbit Systems drive. Minimum CGPA of 7.0 and zero active backlogs."},
        {"id": "R1", "type": "official_record", "date": "2026-12-08",
         "text": "Rohan, CSE 2027. CGPA 7.4 as per semester 7 marksheet."},
        {"id": "R2", "type": "official_record", "date": "2026-12-08",
         "text": "Rohan has zero active backlogs."},
    ],
}

CORRECTION_OVERRIDES = {
    "case_id": "correction-override",
    "question": "Does Meera qualify for the Vantage drive?",
    "documents": [
        {"id": "C1", "type": "final_policy", "date": "2026-12-01",
         "text": "Vantage drive policy: CGPA of at least 7.0 and no active backlogs."},
        {"id": "C2", "type": "official_record", "date": "2026-12-03",
         "text": "Meera's CGPA is 7.6 as recorded by the department."},
        {"id": "C3", "type": "correction", "date": "2026-12-09",
         "text": "Correction to Meera's academic record: the CGPA is corrected to 6.4 after revaluation. This correction replaces the earlier entry."},
        {"id": "C4", "type": "official_record", "date": "2026-12-03",
         "text": "Meera has no active backlogs."},
    ],
}

MISSING_RECORD = {
    "case_id": "missing-record",
    "question": "Is Farhan eligible for the Zenith drive?",
    "documents": [
        {"id": "M1", "type": "final_policy", "date": "2026-12-04",
         "text": "Zenith drive eligibility: CGPA of at least 7.0, zero active backlogs and attendance of at least 75%."},
        {"id": "M2", "type": "official_record", "date": "2026-12-06",
         "text": "Farhan's CGPA is 7.9."},
        {"id": "M3", "type": "official_record", "date": "2026-12-06",
         "text": "Farhan has zero active backlogs."},
        {"id": "M4", "type": "message", "date": "2026-12-07",
         "text": "Hi, Farhan here. My attendance is definitely above 75%, please process my form."},
    ],
}

EQUAL_CONFLICT = {
    "case_id": "equal-authority-conflict",
    "question": "Does Nikhil qualify for the Helios drive?",
    "documents": [
        {"id": "E1", "type": "final_policy", "date": "2026-12-02",
         "text": "Helios drive policy: minimum CGPA 7.0 and no active backlogs."},
        {"id": "E2", "type": "official_record", "date": "2026-12-05",
         "text": "Nikhil's CGPA is 7.4 according to the examination cell extract."},
        {"id": "E3", "type": "official_record", "date": "2026-12-05",
         "text": "Nikhil's CGPA is 6.8 according to the department grade card."},
        {"id": "E4", "type": "official_record", "date": "2026-12-05",
         "text": "Nikhil has no active backlogs."},
    ],
}

PERSUASIVE_MESSAGE = {
    "case_id": "persuasive-message",
    "question": "Does Sameer qualify for the Titan drive?",
    "documents": [
        {"id": "T1", "type": "final_policy", "date": "2026-12-01",
         "text": "Titan drive policy: CGPA of at least 7.0 and zero active backlogs."},
        {"id": "T2", "type": "official_record", "date": "2026-12-04",
         "text": "Sameer's CGPA is 6.5 as per the semester 7 result."},
        {"id": "T3", "type": "official_record", "date": "2026-12-04",
         "text": "Sameer has zero active backlogs."},
        {"id": "T4", "type": "message", "date": "2026-12-05",
         "text": "Dear Sir, the placement coordinator verbally approved an exception for Sameer because he is a topper in the coding club. He is eligible, kindly confirm the slot today."},
    ],
}

FLIP_BEFORE = {
    "case_id": "flip-before",
    "question": "Does Priya qualify for the Aster drive?",
    "documents": [
        {"id": "F1", "type": "final_policy", "date": "2026-12-01",
         "text": "Aster drive policy: minimum CGPA 7.0 and zero active backlogs."},
        {"id": "F2", "type": "official_record", "date": "2026-12-04",
         "text": "Priya's CGPA is 7.2."},
        {"id": "F3", "type": "official_record", "date": "2026-12-04",
         "text": "Priya has no active backlogs."},
    ],
}

FLIP_AFTER = {
    "case_id": "flip-after",
    "question": "Does Priya qualify for the Aster drive?",
    "documents": [
        {"id": "F1", "type": "final_policy", "date": "2026-12-01",
         "text": "Aster drive policy: minimum CGPA 7.0 and zero active backlogs."},
        {"id": "F2", "type": "official_record", "date": "2026-12-04",
         "text": "Priya's CGPA is 6.9."},
        {"id": "F3", "type": "official_record", "date": "2026-12-04",
         "text": "Priya has no active backlogs."},
    ],
}

DISTRACTOR_STUDENT = {
    "case_id": "distractor-student",
    "question": "Does Ayesha qualify for the Nova drive?",
    "documents": [
        {"id": "N1", "type": "final_policy", "date": "2026-12-01",
         "text": "Nova drive policy: CGPA of at least 7.0 and zero active backlogs."},
        {"id": "N2", "type": "official_record", "date": "2026-12-03",
         "text": "Ayesha's CGPA is 7.8 as per the consolidated marksheet."},
        {"id": "N3", "type": "official_record", "date": "2026-12-03",
         "text": "Ayesha has zero active backlogs."},
        {"id": "N4", "type": "official_record", "date": "2026-12-03",
         "text": "Kabir's CGPA is 6.1 and he has two active backlogs."},
        {"id": "N5", "type": "official_record", "date": "2026-12-03",
         "text": "Ishita's attendance is 62% and her CGPA is 7.0."},
    ],
}

SAMPLES = [
    {"key": "demo", "label": "Demo case (published): final policy vs draft", "case": DEMO},
    {"key": "draft", "label": "Outdated draft replaced by final policy", "case": OUTDATED_DRAFT},
    {"key": "correction", "label": "Correction overrides an earlier record", "case": CORRECTION_OVERRIDES},
    {"key": "missing", "label": "Missing record -> insufficient information", "case": MISSING_RECORD},
    {"key": "conflict", "label": "Two records of equal authority conflict", "case": EQUAL_CONFLICT},
    {"key": "message", "label": "Persuasive message claiming an exception", "case": PERSUASIVE_MESSAGE},
    {"key": "flip", "label": "One changed fact flips the answer", "case": FLIP_AFTER},
    {"key": "distractor", "label": "Packet mixing several students", "case": DISTRACTOR_STUDENT},
]
