"""Regenerate `content-template/run.json`, the smoke run the template builds on.

    uv run --with "mcp>=1.2.0,<2" python server/make_template_run.py

The template used to ship without a run record, so a clean checkout could not
build it at all: `engine/config.py` exits on a missing run file, and the only
run records anyone had were gitignored under `runs/`. The pack nobody can build
is the pack that silently rots, which is the same reason `contract.py` exists.

Two things make this a script rather than a committed blob someone hand-edits.

It is written **through the server's own functions**, not as literal JSON. The
run record's shape is whatever `_record_score` and `_record_finding` write, and
a hand-kept copy of that shape is a second definition of it -- it would drift
the first time a field was added, and it would drift silently, because nothing
downstream can tell a stale smoke record from a deliberate one. Writing it
through the server means the smoke record is wrong only if the server is.

And the levels and grades are chosen to **exercise every state**, not to look
healthy: gates at the bar, gates below it on confirming evidence, gates below it
with none, evidence at E2, E3 and E4, and at least three disciplines in the
backlog. A smoke run where everything passes tests nothing except the happy
path, and the happy path is not where this instrument breaks.

Every string is the literal word PLACEHOLDER. That is deliberate and it is the
whole safety property: a placeholder that survives into an engagement must read
as an unfilled field, never as a judgement somebody made.
"""
import json
import os
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent

# Somewhere disposable, so regenerating the template cannot touch a real run.
os.environ["AHE_DATA_DIR"] = tempfile.mkdtemp(prefix="ahe-template-")
sys.path.insert(0, str(HERE))

import server as S  # noqa: E402  (after AHE_DATA_DIR is set, which it reads at import)

RUN_ID = "template-smoke"

# One level per dimension. Gates are 6, 8, 9, 12, 13, 14, 18, 20; the spread
# below puts four of them at the bar, two below it on observed evidence, and two
# below it on documentation only -- which is the whole point, because those last
# two are the ones the instrument used to report as failures.
LEVELS = {1: 3, 2: 3, 3: 2, 4: 3, 5: 3, 6: 4, 7: 3, 8: 3, 9: 2, 10: 3, 11: 3,
          12: 4, 13: 2, 14: 4, 15: 3, 16: 2, 17: 3, 18: 3, 19: 3, 20: 4, 21: 3,
          22: 2, 23: 3}

# The grade that exactly supports each level, per the EG-* binding rules: L2
# needs no more than documentation, L3 needs observation, L4 needs a test. Two
# gates are then held at L2 on E2 so they land in "Not demonstrated" rather than
# "Fail -- confirmed", because a build where no gate is ever in that state never
# proves the two are told apart.
GRADE_FOR_LEVEL = {2: "E2", 3: "E3", 4: "E4"}

# Eight findings. Enough to fill every severity band, every complexity band, the
# quick-wins panel and at least three disciplines; few enough that nobody
# mistakes them for a register.
FINDINGS = [
    (9, "PLACEHOLDER gate finding, first", "Critical", "Medium"),
    (18, "PLACEHOLDER gate finding, second", "High", "Low"),
    (8, "PLACEHOLDER gate finding, third", "High", "High"),
    (3, "PLACEHOLDER foundation finding, first", "Medium", "Low"),
    (16, "PLACEHOLDER delivery finding", "Medium", "Medium"),
    (22, "PLACEHOLDER outcomes finding", "Low", "Low"),
    (13, "PLACEHOLDER gate finding, fourth", "High", "Medium"),
    (5, "PLACEHOLDER foundation finding, second", "Low", "High"),
]


def main():
    S._start_run(RUN_ID, app_name="PLACEHOLDER Agentic Solution")

    for dim_id in sorted(LEVELS):
        level = LEVELS[dim_id]
        S._record_score(
            RUN_ID, dim_id, level=level, confidence="Confirmed",
            evidence="PLACEHOLDER. What was examined, and what it showed.",
            note="PLACEHOLDER. The reading of that evidence.",
            recommendation="PLACEHOLDER. What would move this rung.",
            evidence_grade=GRADE_FOR_LEVEL[level],
            evidence_provenance="PLACEHOLDER. Where the evidence came from.",
        )

    for dim_id, title, severity, complexity in FINDINGS:
        S._record_finding(
            RUN_ID, dim_id, title, severity, complexity,
            description="PLACEHOLDER. What was observed, in the subject's own terms.",
            note="PLACEHOLDER. Why it matters here rather than in general.",
            recommendation="PLACEHOLDER. The change that closes it.",
        )

    run = S._load_run(RUN_ID)
    out = ROOT / "content-template" / "run.json"
    out.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    print("%s  %d scores  %d findings"
          % (out, len(run["scores"]), len(run["findings"])))


if __name__ == "__main__":
    main()
