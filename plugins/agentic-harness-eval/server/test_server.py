"""Tests for the scoring logic, run against the real canvas.json.

The `_verb` functions are plain functions over a JSON file, so they need no
MCP client. Each test here writes into a throwaway data directory and asserts
one property the canvas states in words, because until now the canvas stated
them and nothing enforced them: `assessment_modes` was an enum the tools
could not store, and `verdict_rule` described a form the server could not
return.

    uv run --with "mcp>=1.2.0,<2" python server/test_server.py
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

_TMP = tempfile.mkdtemp(prefix="ahe-test-")
os.environ["AHE_DATA_DIR"] = _TMP
sys.path.insert(0, str(Path(__file__).resolve().parent))

import server  # noqa: E402  (the env above has to be set before import)


class Base(unittest.TestCase):
    """Each test gets its own run id, so no test can see another's state."""

    def setUp(self):
        self.run_id = "t-" + self.id().rsplit(".", 1)[-1]
        p = server._run_path(self.run_id)
        if p.exists():
            p.unlink()
        server._start_run(self.run_id, app_name="Test Subject")

    def score_all(self, level=4, **kw):
        """Every dimension Assessed at one level. The all-clear baseline."""
        for dim in server.CANVAS["dimensions"]:
            server._record_score(self.run_id, dim["id"], level=level,
                                 confidence="Confirmed", **kw)


class TestAssessmentMode(Base):

    def test_mode_is_stored_and_returned(self):
        # The enum has been in canvas.json from the start and record_score had
        # no parameter to put it in, so every dimension was Assessed by
        # default whatever the scorer had actually been able to look at.
        entry = server._record_score(self.run_id, 1, level=3,
                                     confidence="Plausible",
                                     assessment_mode="Assessed")
        self.assertEqual(entry["assessment_mode"], "Assessed")
        server._record_score(self.run_id, 2, assessment_mode="Advisory",
                             note="no access to the repo")
        out = server._get_evaluation(self.run_id)
        by_id = {d["dimension_id"]: d for d in out["dimensions"]}
        self.assertEqual(by_id[2]["assessment_mode"], "Advisory")

    def test_every_canvas_mode_is_accepted(self):
        for mode in server.VALID_MODES:
            kw = ({} if mode in server.LEVELLESS_MODES
                  else {"level": 3, "confidence": "Plausible"})
            server._record_score(self.run_id, 1, assessment_mode=mode, **kw)

    def test_unknown_mode_is_refused(self):
        with self.assertRaises(ValueError):
            server._record_score(self.run_id, 1, level=3, confidence="Confirmed",
                                 assessment_mode="Skimmed")

    def test_advisory_may_not_carry_a_level(self):
        # This is the whole point. A level on a dimension nobody examined is
        # indistinguishable downstream from one that was observed: it enters
        # the cluster average and the gate test as a fact.
        with self.assertRaises(ValueError) as e:
            server._record_score(self.run_id, 1, level=2, confidence="Plausible",
                                 assessment_mode="Advisory")
        self.assertIn("carries no level", str(e.exception))

    def test_not_assessed_may_not_carry_a_level(self):
        with self.assertRaises(ValueError):
            server._record_score(self.run_id, 1, level=1, confidence="Plausible",
                                 assessment_mode="Not assessed")

    def test_an_assessed_dimension_must_carry_a_level(self):
        # The mirror of the rule above: defaulting level to None made it
        # possible to record an Assessed dimension with nothing in it.
        with self.assertRaises(ValueError):
            server._record_score(self.run_id, 1, confidence="Confirmed")

    def test_an_assessed_dimension_must_carry_a_confidence(self):
        with self.assertRaises(ValueError):
            server._record_score(self.run_id, 1, level=3)

    def test_levelless_modes_default_their_confidence(self):
        entry = server._record_score(self.run_id, 1,
                                     assessment_mode="Not assessed")
        self.assertIsNone(entry["level"])
        self.assertEqual(entry["confidence"], "Not assessed")


class TestVerdict(Base):

    def gate_ids(self):
        return sorted(server.GATE_IDS)

    def test_all_gates_at_l4_and_nothing_open_is_ready(self):
        self.score_all(level=4)
        self.assertEqual(server._get_evaluation(self.run_id)["suggested_verdict"],
                         "Ready")

    def test_a_gate_below_l4_is_not_ready_remediable(self):
        self.score_all(level=4)
        server._record_score(self.run_id, self.gate_ids()[0], level=3,
                             confidence="Confirmed")
        self.assertEqual(server._get_evaluation(self.run_id)["suggested_verdict"],
                         "Not ready - remediable")

    def test_an_unassessed_gate_is_incomplete_not_failed(self):
        # The defect this change exists for. Before it, a gate nobody could
        # examine fell through to "Not ready - remediable" -- a gap in the
        # engagement published as a defect in the client's solution.
        self.score_all(level=4)
        blind = self.gate_ids()[0]
        server._record_score(self.run_id, blind,
                             assessment_mode="Not assessed",
                             note="platform team never granted log access")
        out = server._get_evaluation(self.run_id)
        self.assertEqual(out["suggested_verdict"], "Incomplete - not assessable")
        self.assertNotIn("Not ready", out["suggested_verdict"])
        self.assertEqual(out["gates_not_assessed"], [blind])
        self.assertFalse(out["gates_complete"])

    def test_an_unassessed_gate_outranks_an_otherwise_failing_run(self):
        # Not assessed is not the same as assessed and found wanting, even
        # when the rest of the run is plainly failing. The honest answer is
        # still that the assessment did not finish.
        self.score_all(level=1)
        server._record_score(self.run_id, self.gate_ids()[0],
                             assessment_mode="Advisory")
        self.assertEqual(server._get_evaluation(self.run_id)["suggested_verdict"],
                         "Incomplete - not assessable")

    def test_an_unassessed_non_gate_does_not_block_the_verdict(self):
        # Only the eight gates stop a release, so an unassessed ordinary
        # dimension must not be promoted into one.
        self.score_all(level=4)
        spare = next(d["id"] for d in server.CANVAS["dimensions"]
                     if not d["gate"])
        server._record_score(self.run_id, spare, assessment_mode="Advisory")
        self.assertEqual(server._get_evaluation(self.run_id)["suggested_verdict"],
                         "Ready")

    def test_a_run_with_nothing_scored_is_incomplete(self):
        self.assertEqual(server._get_evaluation(self.run_id)["suggested_verdict"],
                         "Incomplete - not assessable")

    def test_every_verdict_the_server_can_return_is_a_canvas_form(self):
        forms = set(server.CANVAS["verdicts"])
        seen = set()
        for level in (1, 3, 4):
            self.score_all(level=level)
            seen.add(server._get_evaluation(self.run_id)["suggested_verdict"])
        server._record_score(self.run_id, self.gate_ids()[0],
                             assessment_mode="Not assessed")
        seen.add(server._get_evaluation(self.run_id)["suggested_verdict"])
        self.assertTrue(seen <= forms, "%r are not canvas verdicts"
                        % sorted(seen - forms))


class TestCoverage(Base):

    def test_an_unassessed_dimension_stays_out_of_the_cluster_average(self):
        # Averaging it in at any value invents an observation. Averaging it in
        # at zero invents a bad one.
        self.score_all(level=4)
        spare = next(d["id"] for d in server.CANVAS["dimensions"]
                     if not d["gate"])
        cluster = server.DIMENSIONS_BY_ID[spare]["cluster"]
        server._record_score(self.run_id, spare, assessment_mode="Advisory")
        out = server._get_evaluation(self.run_id)
        self.assertEqual(out["cluster_averages"][cluster], 4.0)
        cov = out["cluster_coverage"][cluster]
        self.assertEqual(cov["assessed"], cov["of"] - 1)
        self.assertEqual(cov["not_assessed_ids"], [spare])

    def test_coverage_travels_with_every_cluster_average(self):
        self.score_all(level=3)
        out = server._get_evaluation(self.run_id)
        for cluster in server.CANVAS["clusters"]:
            key = cluster["key"]
            self.assertIn(key, out["cluster_coverage"])
            cov = out["cluster_coverage"][key]
            self.assertEqual(cov["assessed"], cov["of"])

    def test_a_cluster_with_nothing_scored_has_no_average(self):
        out = server._get_evaluation(self.run_id)
        for key, avg in out["cluster_averages"].items():
            self.assertIsNone(avg, "%s averaged an empty cluster" % key)


class TestMarkdownExport(Base):

    def test_the_export_names_the_blocked_gates_rather_than_failing_them(self):
        self.score_all(level=4)
        blind = sorted(server.GATE_IDS)[0]
        server._record_score(self.run_id, blind,
                             assessment_mode="Not assessed",
                             note="no access")
        md = server._export_markdown(self.run_id)["content"]
        self.assertIn("Not assessable, not failed.", md)
        self.assertIn("NO SCORE", md)
        self.assertIn("d%d" % blind, md)
        # The verdict line itself, not the note beneath it -- the note quotes
        # the "Not ready" forms in order to say when they do NOT apply.
        line = next(l for l in md.split("\n")
                    if l.startswith("Suggested verdict:"))
        self.assertIn("**Incomplete - not assessable**", line)
        self.assertNotIn("**Not ready", line)

    def test_the_export_prints_the_recorded_mode_not_a_constant(self):
        # The report generator wrote the literal string "Assessed" into every
        # Mode cell, so this column asserted coverage the run never had.
        self.score_all(level=4)
        spare = next(d["id"] for d in server.CANVAS["dimensions"]
                     if not d["gate"])
        server._record_score(self.run_id, spare, assessment_mode="Advisory",
                             note="reviewed from documentation only")
        md = server._export_markdown(self.run_id)["content"]
        rows = [l for l in md.split("\n")
                if l.startswith("| %d |" % spare) and "| Advisory |" in l]
        self.assertTrue(rows, "d%d is Advisory but no row says so" % spare)

    def test_a_fully_assessed_run_says_no_such_thing(self):
        self.score_all(level=4)
        md = server._export_markdown(self.run_id)["content"]
        self.assertNotIn("NO SCORE", md)
        self.assertNotIn("Not assessable, not failed.", md)


class TestCanvasIntegrity(unittest.TestCase):
    """The canvas is the one place a number or an enum is defined, so the
    things it claims about itself are worth asserting directly."""

    # The 33 components of the Orchestration Design Canvas (Bornet et al.),
    # transcribed from the source instrument's own 24 questions. This is the
    # second, independent count: canvas_crosswalk_coverage states the same set
    # in prose, and the crosswalk was previously partial without saying so.
    ODC_COMPONENTS = [
        "S11", "S12", "S13", "S14",
        "S21", "S22", "S23", "S24", "S25",
        "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S3A",
        "S41", "S42",
        "S51", "S52", "S53", "S54",
        "S61", "S62", "S63", "S64", "S65", "S66", "S67", "S68",
    ]

    def test_the_crosswalk_uses_every_s_code_and_invents_none(self):
        known = set(self.ODC_COMPONENTS)
        self.assertEqual(len(known), 33)
        used = set()
        for dim in server.CANVAS["dimensions"]:
            used.update(dim.get("canvas_refs", []))
        self.assertFalse(used - known, "S-codes that are not in the source "
                         "instrument: %r" % sorted(used - known))
        self.assertFalse(known - used, "components the crosswalk never reaches,"
                         " so they are silently unrepresented: %r"
                         % sorted(known - used))

    def test_there_are_eight_gates_and_they_target_l4(self):
        gates = [d for d in server.CANVAS["dimensions"] if d["gate"]]
        self.assertEqual(len(gates), 8)
        for d in gates:
            self.assertEqual(d.get("target_level"), 4)

    def test_the_incomplete_verdict_is_listed_first(self):
        # Order is the reading order in every artefact that enumerates them,
        # and this one has to be read before the four that judge the solution.
        self.assertEqual(list(server.CANVAS["verdicts"])[0],
                         "Incomplete - not assessable")

    def test_levelless_modes_are_a_subset_of_the_canvas_enum(self):
        self.assertTrue(server.LEVELLESS_MODES <= server.VALID_MODES)


if __name__ == "__main__":
    unittest.main(verbosity=2)
