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
import re
import sys
import tempfile
import unittest
from pathlib import Path

_TMP = tempfile.mkdtemp(prefix="ahe-test-")
os.environ["AHE_DATA_DIR"] = _TMP
os.environ["AHE_DESIGN_DIR"] = str(Path(_TMP) / "designs")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import server  # noqa: E402  (the env above has to be set before import)
from server import outcomes  # noqa: E402  (server puts engine/ on the path)


class Base(unittest.TestCase):
    """Each test gets its own run id, so no test can see another's state."""

    def setUp(self):
        self.run_id = "t-" + self.id().rsplit(".", 1)[-1]
        p = server._run_path(self.run_id)
        if p.exists():
            p.unlink()
        server._start_run(self.run_id, app_name="Test Subject")

    def profile(self, **kw):
        """Step 0 of the real flow: what this is, and what access we had.

        Tests that waive a dimension have to call this, because a waiver is
        bound to the engagement facts it rests on and there is nothing to bind
        it to until they are recorded.
        """
        kw.setdefault("autonomy_class_observed", "A2_advise")
        kw.setdefault("agency_scope", "S1")
        kw.setdefault("access_tier", "grey_box")
        kw.setdefault("basis", "PLACEHOLDER statement of work")
        return server._set_engagement_profile(self.run_id, **kw)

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
        self.profile()
        for mode in server.VALID_MODES:
            kw = ({} if mode in server.LEVELLESS_MODES
                  else {"level": 3, "confidence": "Plausible"})
            if mode == "Not assessed":
                kw["cna_reason"] = "out_of_scope"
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
                                 assessment_mode="Not assessed",
                                 cna_reason="out_of_scope")

    def test_could_not_assess_needs_a_reason(self):
        # "Could not assess" and "does not apply" reach the report looking
        # alike and mean opposite things: one is work left undone and the
        # other is work that was never owed. A blank reason lets the first
        # quietly read as the second.
        with self.assertRaises(ValueError) as e:
            server._record_score(self.run_id, 1, assessment_mode="Not assessed")
        self.assertIn("cna_reason", str(e.exception))

    def test_an_assessed_dimension_must_carry_a_level(self):
        # The mirror of the rule above: defaulting level to None made it
        # possible to record an Assessed dimension with nothing in it.
        with self.assertRaises(ValueError):
            server._record_score(self.run_id, 1, confidence="Confirmed")

    def test_an_assessed_dimension_must_carry_a_confidence(self):
        with self.assertRaises(ValueError):
            server._record_score(self.run_id, 1, level=3)

    def test_levelless_modes_default_their_confidence(self):
        self.profile()
        entry = server._record_score(self.run_id, 1,
                                     assessment_mode="Not assessed",
                                     cna_reason="out_of_scope")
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
        self.profile()
        self.score_all(level=4)
        blind = self.gate_ids()[0]
        server._record_score(self.run_id, blind,
                             assessment_mode="Not assessed",
                             cna_reason="access_not_granted",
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
        self.profile()
        forms = set(server.CANVAS["verdicts"])
        seen = set()
        for level in (1, 3, 4):
            self.score_all(level=level)
            seen.add(server._get_evaluation(self.run_id)["suggested_verdict"])
        server._record_score(self.run_id, self.gate_ids()[0],
                             assessment_mode="Not assessed",
                             cna_reason="artefact_not_provided")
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
        self.profile()
        self.score_all(level=4)
        blind = sorted(server.GATE_IDS)[0]
        server._record_score(self.run_id, blind,
                             assessment_mode="Not assessed",
                             cna_reason="access_not_granted",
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


class TestPhantomRun(Base):

    def test_an_unknown_run_id_is_an_error_not_an_empty_run(self):
        # _load_run used to synthesise a blank run for any id, so a typo
        # produced a complete, plausible and entirely fictional evaluation:
        # every dimension unscored, no findings, verdict "Incomplete - not
        # assessable" -- which reads exactly like a real assessment in
        # progress. Recording against the typo silently started a second run.
        with self.assertRaises(ValueError) as e:
            server._get_evaluation("no-such-run-anywhere")
        self.assertIn("start_run", str(e.exception))

    def test_recording_against_an_unknown_run_is_refused(self):
        with self.assertRaises(ValueError):
            server._record_score("no-such-run-anywhere", 1, level=3,
                                 confidence="Confirmed")


class TestEvidenceGrades(Base):

    def gate(self):
        return sorted(server.GATE_IDS)[0]

    def test_a_document_cannot_support_l4(self):
        # EG-1 and EG-3. A level records how good the solution is; a grade
        # records how well we know it. Awarding L4 -- the go-live bar -- on
        # evidence that somebody wrote it down is the single most damaging
        # thing this instrument could do.
        with self.assertRaises(ValueError) as e:
            server._record_score(self.run_id, self.gate(), level=4,
                                 confidence="Confirmed", evidence_grade="E2")
        self.assertIn("E2", str(e.exception))

    def test_an_assertion_cannot_support_l3(self):
        with self.assertRaises(ValueError):
            server._record_score(self.run_id, 1, level=3,
                                 confidence="Confirmed", evidence_grade="E1")

    def test_observation_supports_l3_but_not_l4(self):
        # The repository ceiling in one pair of assertions. Reading the code
        # proves the control is configured; it cannot prove it ran, that it ran
        # on this commit, or that anybody acted on the result -- and that is
        # the whole of the gap between L3 and L4.
        server._record_score(self.run_id, 1, level=3, confidence="Confirmed",
                             evidence_grade="E3")
        with self.assertRaises(ValueError):
            server._record_score(self.run_id, 1, level=4,
                                 confidence="Confirmed", evidence_grade="E3")

    def test_a_test_supports_l4(self):
        entry = server._record_score(self.run_id, self.gate(), level=4,
                                     confidence="Confirmed",
                                     evidence_grade="E4")
        self.assertEqual(entry["level"], 4)

    def test_an_ungraded_score_is_still_accepted(self):
        # Additive by design. Every v1 run record predates the grades and must
        # keep building; the consistency gate reports the ungraded gates
        # rather than the engine assuming the best case.
        entry = server._record_score(self.run_id, 1, level=4,
                                     confidence="Confirmed")
        self.assertEqual(entry["evidence_grade"], "")

    def test_an_unknown_grade_is_refused(self):
        with self.assertRaises(ValueError):
            server._record_score(self.run_id, 1, level=2,
                                 confidence="Confirmed", evidence_grade="E9")


class TestGateStates(Base):

    def gate(self):
        return sorted(server.GATE_IDS)[0]

    def state(self, dim_id):
        out = server._get_evaluation(self.run_id)
        return next(d for d in out["dimensions"]
                    if d["dimension_id"] == dim_id)["gate_state"]

    def test_at_the_bar_is_pass(self):
        self.score_all(level=4)
        self.assertEqual(self.state(self.gate()), "PASS")

    def test_below_the_bar_on_observed_evidence_is_confirmed(self):
        self.score_all(level=4)
        server._record_score(self.run_id, self.gate(), level=2,
                             confidence="Confirmed", evidence_grade="E3",
                             evidence="tools.py has no allowlist")
        self.assertEqual(self.state(self.gate()), "FAIL_CONFIRMED")

    def test_below_the_bar_on_a_document_is_not_demonstrated(self):
        # EG-5, the rule an assessor is likeliest to break. "We confirmed this
        # is broken" and "we could not confirm this is safe" are different
        # claims, and only the first may be written in the language of failure.
        self.score_all(level=4)
        server._record_score(self.run_id, self.gate(), level=2,
                             confidence="Plausible", evidence_grade="E2")
        self.assertEqual(self.state(self.gate()), "FAIL_NOT_DEMONSTRATED")

    def test_not_demonstrated_is_not_counted_as_a_failure(self):
        self.score_all(level=4)
        server._record_score(self.run_id, self.gate(), level=2,
                             confidence="Plausible", evidence_grade="E1")
        out = server._get_evaluation(self.run_id)
        row = next(d for d in out["dimensions"]
                   if d["dimension_id"] == self.gate())
        self.assertFalse(row["counts_as_failure"])
        self.assertEqual(out["gate_state_counts"]["FAIL_CONFIRMED"], 0)
        self.assertEqual(out["gate_state_counts"]["FAIL_NOT_DEMONSTRATED"], 1)

    def test_an_unassessed_gate_is_cna(self):
        self.profile()
        self.score_all(level=4)
        server._record_score(self.run_id, self.gate(),
                             assessment_mode="Not assessed",
                             cna_reason="probe_authority_withheld")
        self.assertEqual(self.state(self.gate()), "CNA")

    def test_a_gate_ruled_out_is_na(self):
        self.profile()
        self.score_all(level=4)
        server._record_score(self.run_id, self.gate(),
                             assessment_mode="Not assessed",
                             not_applicable_basis="the solution calls no tools")
        self.assertEqual(self.state(self.gate()), "NA")

    def test_the_states_are_exactly_the_reference_data_set(self):
        self.score_all(level=4)
        out = server._get_evaluation(self.run_id)
        self.assertEqual(set(out["gate_state_counts"]),
                         set(server.outcomes.STATES))


class TestEngagementProfile(Base):

    def test_an_observing_system_is_held_to_l3_not_l4(self):
        # The proportionality fix. One bar for everything meant an assistant
        # that drafts an answer and an agent that moves money were measured
        # against the same standard, and one of those judgements had to be wrong.
        server._set_engagement_profile(
            self.run_id, autonomy_class_declared="A1_observe",
            consequence_tier="low", access_tier="white_box",
            probe_authority=True, basis="architecture session, 2026-09-30")
        self.score_all(level=3)
        out = server._get_evaluation(self.run_id)
        self.assertEqual(out["bar"], "L3")
        self.assertEqual(out["suggested_verdict"], "Ready")

    def test_an_acting_system_is_still_held_to_l4(self):
        server._set_engagement_profile(
            self.run_id, autonomy_class_declared="A4_act_autonomously",
            consequence_tier="high", access_tier="white_box",
            probe_authority=True, basis="architecture session, 2026-09-30")
        self.score_all(level=3)
        out = server._get_evaluation(self.run_id)
        self.assertEqual(out["bar"], "L4")
        self.assertEqual(out["suggested_verdict"], "Not ready - remediable")

    def test_consequence_lifts_an_advisory_system_back_to_l4(self):
        # An advisory system whose advice concerns liberty, safety, credit or
        # care is not held to an advisory bar just because a human retypes the
        # answer. Automation bias is the reason.
        server._set_engagement_profile(
            self.run_id, autonomy_class_declared="A2_advise",
            consequence_tier="severe", access_tier="white_box",
            probe_authority=True, basis="architecture session, 2026-09-30")
        self.assertEqual(server._get_evaluation(self.run_id)["bar"], "L4")

    def test_the_bar_never_falls_below_the_hard_floor(self):
        # An assessment that can be talked down by describing the solution as
        # low-consequence is not an assessment, it is a negotiation.
        server._set_engagement_profile(
            self.run_id, autonomy_class_declared="A1_observe",
            consequence_tier="low", access_tier="documents_only",
            basis="design documents only")
        run = server._load_run(self.run_id)
        for dim in server.CANVAS["dimensions"]:
            self.assertGreaterEqual(
                server.engine_canvas.target_level(dim["id"], run),
                server.engine_canvas.HARD_FLOOR)

    def test_a_declared_observed_gap_is_recorded(self):
        # The gap between what a solution is described as and what its tool
        # layer can do is one of the most informative things an assessment
        # produces, and it is only visible if both are written down.
        p = server._set_engagement_profile(
            self.run_id, autonomy_class_declared="A2_advise",
            autonomy_class_observed="A4_act_autonomously",
            access_tier="white_box", probe_authority=True,
            basis="read of the tool layer")
        self.assertIn("divergence", p)
        self.assertEqual(p["autonomy_class_observed"], "A4_act_autonomously")

    def test_no_probe_authority_records_the_l3_ceiling(self):
        p = server._set_engagement_profile(
            self.run_id, autonomy_class_declared="A3_act_with_approval",
            access_tier="grey_box", probe_authority=False,
            basis="engagement letter, no testing authority")
        self.assertEqual(p["evidence_ceiling"], "E3")
        self.assertIn("L3", p["ceiling_note"])

    def test_a_profile_needs_a_basis(self):
        with self.assertRaises(ValueError):
            server._set_engagement_profile(
                self.run_id, autonomy_class_declared="A1_observe")

    def test_an_unknown_class_is_refused(self):
        with self.assertRaises(ValueError):
            server._set_engagement_profile(
                self.run_id, autonomy_class_declared="A9_does_everything",
                basis="x")


class TestWordingRules(unittest.TestCase):
    """The rule that keeps "we could not confirm this" from being printed as
    "this failed". It is enforced in the artefacts, not at write time, but the
    predicate underneath it is here because it is the part with edge cases."""

    def test_the_rule_applies_where_only_our_knowledge_is_established(self):
        self.assertTrue(outcomes.requires_hedged_wording("FAIL_NOT_DEMONSTRATED"))
        self.assertTrue(outcomes.requires_hedged_wording("CNA"))

    def test_the_rule_does_not_apply_to_a_confirmed_failure(self):
        # Somebody looked. The language of failure is the correct language.
        self.assertFalse(outcomes.requires_hedged_wording("FAIL_CONFIRMED"))
        self.assertFalse(outcomes.requires_hedged_wording("PASS"))

    def test_the_rule_does_not_apply_to_not_applicable(self):
        # "This gate does not apply" is a claim about scope, fully defensible,
        # and gagging it would be the rule firing on the wrong thing.
        self.assertFalse(outcomes.requires_hedged_wording("NA"))

    def test_a_claim_about_the_world_is_caught(self):
        self.assertEqual(outcomes.wording_violations("The egress control failed"),
                         ["failed"])

    def test_the_match_is_on_whole_words(self):
        # "failover" contains "fail" and is not a claim of failure. A rule that
        # cannot tell the two apart gets switched off within a week.
        self.assertEqual(outcomes.wording_violations("failover is configured"), [])

    def test_a_shouted_heading_is_still_caught(self):
        self.assertEqual(outcomes.wording_violations("INSECURE BY DEFAULT"),
                         ["insecure"])

    def test_the_review_reads_the_assessors_voice_not_the_subjects(self):
        # evidence and description are where the subject's own strings land --
        # an error message, a log line, a control literally named
        # "vulnerability-scan". Only note, recommendation and title carry our
        # claim, so only those are held to the rule.
        score = {"evidence": "the log line reads 'auth failed'",
                 "note": "Could not confirm the control runs",
                 "recommendation": "Obtain a test run"}
        self.assertEqual(
            outcomes.wording_review(score, "FAIL_NOT_DEMONSTRATED"), [])

    def test_the_review_names_the_field_and_the_term(self):
        score = {"note": "The guardrail is inadequate"}
        self.assertEqual(outcomes.wording_review(score, "FAIL_NOT_DEMONSTRATED"),
                         [("score.note", "inadequate")])

    def test_the_review_reads_findings_on_the_dimension_too(self):
        finding = {"finding_id": "3", "title": "Egress allowlist is insecure"}
        self.assertEqual(
            outcomes.wording_review({}, "CNA", [finding]),
            [("F-3.title", "insecure")])

    def test_a_confirmed_failure_may_say_so(self):
        score = {"note": "Observed: the write boundary is unsafe"}
        self.assertEqual(outcomes.wording_review(score, "FAIL_CONFIRMED"), [])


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


class TestWaiverBinding(Base):
    """A waiver has to be able to go stale.

    `NA` and `CNA` are the two claims that remove a dimension from the verdict,
    which makes them the two worth re-reading. A basis used to be free text
    tied to nothing, so "sandboxing does not apply, the agent only reads"
    outlived the sprint that gave the agent a shell.
    """

    def test_a_waiver_before_the_profile_is_refused(self):
        # Bound to nothing is the defect, so this is refused at write time
        # rather than reported later: a waiver that never had a binding can
        # never be shown to have gone stale.
        with self.assertRaises(ValueError) as e:
            server._record_score(self.run_id, 14, assessment_mode="Not assessed",
                                 not_applicable_basis="no code executes")
        self.assertIn("engagement profile", str(e.exception))

    def test_an_na_binds_to_what_the_system_does(self):
        self.profile()
        entry = server._record_score(self.run_id, 14,
                                     assessment_mode="Not assessed",
                                     not_applicable_basis="no code executes")
        bound = entry["waiver_binding"]
        self.assertEqual(bound["state"], "NA")
        self.assertEqual(bound["bound_to"]["agency_scope"], "S1")
        # Not bound to access: who let us in has no bearing on what it does.
        self.assertNotIn("access_tier", bound["bound_to"])

    def test_a_cna_binds_to_the_access_we_were_given(self):
        self.profile()
        entry = server._record_score(self.run_id, 14,
                                     assessment_mode="Not assessed",
                                     cna_reason="access_not_granted")
        bound = entry["waiver_binding"]
        self.assertEqual(bound["state"], "CNA")
        self.assertEqual(bound["bound_to"]["access_tier"], "grey_box")
        self.assertNotIn("agency_scope", bound["bound_to"])

    def test_the_agent_gaining_a_shell_re_activates_the_na(self):
        # The defect this whole mechanism exists for, run end to end.
        self.profile()
        entry = server._record_score(self.run_id, 14,
                                     assessment_mode="Not assessed",
                                     not_applicable_basis="no code executes")
        self.assertIsNone(outcomes.waiver_staleness(entry, self.profile()))
        moved = self.profile(autonomy_class_observed="A4_act_autonomously",
                             agency_scope="S3")
        why = outcomes.waiver_staleness(entry, moved)
        self.assertIsNotNone(why)
        self.assertIn("agency_scope", why)
        self.assertIn("no longer holds", why)

    def test_access_being_granted_re_activates_the_cna(self):
        self.profile()
        entry = server._record_score(self.run_id, 14,
                                     assessment_mode="Not assessed",
                                     cna_reason="access_not_granted")
        opened = self.profile(access_tier="white_box")
        self.assertIn("access_tier", outcomes.waiver_staleness(entry, opened))

    def test_an_unrelated_profile_edit_leaves_the_waiver_alone(self):
        # The check has to be quiet to stay switched on. Correcting the
        # residency field must not expire a claim about code execution.
        self.profile()
        entry = server._record_score(self.run_id, 14,
                                     assessment_mode="Not assessed",
                                     not_applicable_basis="no code executes")
        edited = self.profile(residency_requirement="au_only",
                              pdx_relationship="co_built")
        self.assertIsNone(outcomes.waiver_staleness(entry, edited))

    def test_an_advisory_dimension_is_not_a_waiver(self):
        # It reads as CNA because it carries no level, but nobody claimed
        # anything, so there is nothing to bind and nothing to go stale.
        self.profile()
        entry = server._record_score(self.run_id, 3, assessment_mode="Advisory",
                                     note="PLACEHOLDER")
        self.assertIsNone(outcomes.recorded_waiver(entry))
        self.assertIsNone(outcomes.waiver_staleness(entry, self.profile()))

    def test_a_hand_edited_waiver_with_no_binding_is_reported(self):
        # The path the write-time refusal cannot cover: a record edited after
        # the server wrote it, or written before the rule existed.
        self.profile()
        entry = server._record_score(self.run_id, 14,
                                     assessment_mode="Not assessed",
                                     not_applicable_basis="no code executes")
        del entry["waiver_binding"]
        why = outcomes.waiver_staleness(entry, self.profile())
        self.assertIn("carries no binding", why)

    def test_a_reference_data_bump_does_not_expire_a_waiver(self):
        # Recorded for provenance, deliberately outside the fingerprint. A
        # quarterly taxonomy refresh does not falsify a claim about what a
        # system does, and expiring every waiver on a data bump would train
        # people to re-stamp them unread.
        self.profile()
        entry = server._record_score(self.run_id, 14,
                                     assessment_mode="Not assessed",
                                     not_applicable_basis="no code executes")
        self.assertIn("reference_data_version", entry["waiver_binding"])
        bumped = dict(self.profile(), reference_data_version="9999.1")
        self.assertIsNone(outcomes.waiver_staleness(entry, bumped))


class DesignBase(unittest.TestCase):
    """Designing a pipeline rather than assessing one."""

    def setUp(self):
        self.design_id = "d-" + self.id().rsplit(".", 1)[-1]
        p = server._design_path(self.design_id)
        if p.exists():
            p.unlink()
        server._start_design(self.design_id, name="Test Pipeline")

    def profile(self, **kw):
        kw.setdefault("autonomy_class_observed", "A3_act_with_approval")
        kw.setdefault("agency_scope", "S3")
        return server._set_design_profile(self.design_id, **kw)


class TestDesignProfile(DesignBase):

    def test_a_design_needs_an_autonomy_class_before_anything(self):
        # The same discipline as record_score: the class sets the bar, so a
        # decision recorded before it is bound to nothing.
        with self.assertRaises(ValueError) as cm:
            server._set_design_profile(self.design_id, agency_scope="S1")
        self.assertIn("autonomy class", str(cm.exception))

    def test_a_decision_before_the_profile_is_refused(self):
        with self.assertRaises(ValueError) as cm:
            server._record_design_decision(self.design_id, 1, "anything")
        self.assertIn("set_design_profile first", str(cm.exception))

    def test_an_invalid_class_is_refused(self):
        with self.assertRaises(ValueError):
            server._set_design_profile(self.design_id,
                                       autonomy_class_observed="A9_godmode")

    def test_the_bar_is_the_assessment_s_bar(self):
        # Not a second implementation. If these ever diverge, a design and the
        # evaluation of what got built would hold different ideas of L4.
        import canvas as engine_canvas
        self.profile()
        design = server._load_design(self.design_id)
        run = {"engagement_profile": design["profile"]}
        for dim_id in engine_canvas.GATE_IDS:
            self.assertEqual(
                server.designspec.bar_summary(design)["gate_levels"][dim_id],
                engine_canvas.target_level(dim_id, run))


class TestDesignAdapts(DesignBase):
    """'Every pipeline is different', as a property rather than a promise."""

    def test_an_observer_and_an_autonomous_agent_get_different_bars(self):
        observer = server._set_design_profile(
            self.design_id, autonomy_class_observed="A1_observe",
            agency_scope="S1")
        self.assertEqual(observer["bar"]["gate_bar"], "L3")
        agent = server._set_design_profile(
            self.design_id, autonomy_class_observed="A4_act_autonomously",
            agency_scope="S4")
        self.assertEqual(agent["bar"]["gate_bar"], "L4")

    def test_acting_makes_blast_radius_load_bearing(self):
        r = self.profile()
        self.assertEqual(r["emphasis"]["14"]["emphasis"], "deep")

    def test_an_advisory_system_goes_deep_on_what_it_says(self):
        # Nothing it does can be wrong, so everything it says can be.
        r = server._set_design_profile(
            self.design_id, autonomy_class_observed="A2_advise",
            agency_scope="S1")
        self.assertEqual(r["emphasis"]["2"]["emphasis"], "deep")
        self.assertEqual(r["emphasis"]["19"]["emphasis"], "deep")

    def test_every_dimension_is_accounted_for_never_dropped(self):
        # The failure this guards: a spec that silently omits a dimension
        # reads as complete when it is not.
        import canvas as engine_canvas
        r = self.profile()
        self.assertEqual(sorted(int(k) for k in r["emphasis"]),
                         sorted(engine_canvas.DIMENSIONS))

    def test_an_inapplicable_dimension_is_asked_about_not_assumed(self):
        r = self.profile()
        self.assertEqual(r["emphasis"]["13"]["emphasis"], "confirm")
        design = server._load_design(self.design_id)
        self.assertIn(13, [u["dimension_id"]
                           for u in server.designspec.unconfirmed(design)])

    def test_declaring_delegation_makes_it_load_bearing(self):
        r = self.profile(agents_delegate=True)
        self.assertEqual(r["emphasis"]["13"]["emphasis"], "deep")

    def test_every_deepening_fact_names_a_key_the_profile_actually_has(self):
        # Found in rendered output, not by a test: _DEEPEN keyed d10 on
        # "autonomy" while the profile stores "autonomy_class_observed", so
        # the one dimension about human decision rights silently never
        # deepened. A typo in a key reads exactly like "this does not apply".
        r = self.profile()
        design = server._load_design(self.design_id)
        for facts in server.designspec._DEEPEN.values():
            for fact, _ in facts:
                self.assertIn(fact, design["profile"],
                              "%s is not a profile key" % fact)
        for fact, _ in server.designspec._CONDITIONAL.values():
            self.assertIn(fact, design["profile"])
        self.assertTrue(r)

    def test_a_human_in_the_decision_path_deepens_decision_rights(self):
        for cls in ("A2_advise", "A3_act_with_approval"):
            r = self.profile(autonomy_class_observed=cls)
            self.assertEqual(r["emphasis"]["10"]["emphasis"], "deep", cls)


class TestDerivedSections(DesignBase):

    def test_the_derived_sections_cannot_be_hand_written(self):
        # Section 3 comes from the profile and 13 from the canvas. Allowing
        # prose here would let a spec claim a bar the assessment will not
        # hold the built system to.
        self.profile()
        for section in (3, 13):
            with self.assertRaises(ValueError) as cm:
                server._record_design_decision(self.design_id, section, "x")
            self.assertIn("derived", str(cm.exception))

    def test_acceptance_criteria_come_from_the_canvas(self):
        import canvas as engine_canvas
        self.profile()
        design = server._load_design(self.design_id)
        block = server.designspec.criteria(design, 10)
        texts = [c["text"] for c in block["criteria"]]
        anchors = engine_canvas.DIMENSIONS[10]["below_at_bar"]["at_bar"]
        self.assertEqual(texts, anchors)
        self.assertTrue(all(c["concrete"] for c in block["criteria"]))

    def test_a_dimension_without_anchors_falls_back_to_level_text(self):
        # And says so, because a criterion a builder cannot check is worse
        # than an absent one -- it reads as though somebody thought about it.
        self.profile()
        design = server._load_design(self.design_id)
        block = server.designspec.criteria(design, 1)
        self.assertFalse(any(c["concrete"] for c in block["criteria"]))


class TestSpecCompleteness(DesignBase):

    def test_an_unfinished_spec_says_so(self):
        self.profile()
        out = server._export_spec(self.design_id)
        self.assertFalse(out["complete"])
        self.assertTrue(out["still_missing"])
        self.assertIn("not finished", out["markdown"])

    def test_every_required_section_is_named_in_the_document(self):
        self.profile()
        md = server._export_spec(self.design_id)["markdown"]
        self.assertEqual(md.count("NOT CAPTURED"), len(server.gen_spec.REQUIRED))

    def test_a_filled_section_replaces_the_warning(self):
        self.profile()
        server._record_design_decision(self.design_id, 1, "Triages issues.")
        md = server._export_spec(self.design_id)["markdown"]
        self.assertIn("Triages issues.", md)
        self.assertEqual(md.count("NOT CAPTURED"),
                         len(server.gen_spec.REQUIRED) - 1)

    def test_an_empty_body_is_refused_rather_than_stored(self):
        self.profile()
        with self.assertRaises(ValueError) as cm:
            server._record_design_decision(self.design_id, 1, "   ")
        self.assertIn("not captured", str(cm.exception))

    def test_a_complete_spec_reports_complete(self):
        self.profile()
        for section in server.gen_spec.REQUIRED:
            server._record_design_decision(self.design_id, section, "Decided.")
        out = server._export_spec(self.design_id)
        self.assertTrue(out["complete"])
        self.assertNotIn("NOT CAPTURED", out["markdown"])

    def test_an_open_decision_survives_into_the_spec(self):
        # The section most easily lost, and the one that keeps the spec
        # honest about what the user actually decided.
        self.profile()
        server._record_open_decision(self.design_id, "Which Jira projects",
                                     "Scope not agreed")
        md = server._export_spec(self.design_id)["markdown"]
        self.assertIn("Which Jira projects", md)

    def test_a_fact_answered_no_does_not_read_as_a_requirement(self):
        # The section 3 table pairs each fact with what it means. Rendering
        # the "yes" consequence next to a "no" tells a builder to design
        # something this system does not have.
        self.profile(agents_delegate=False, uses_knowledge_base=False)
        md = server._export_spec(self.design_id)["markdown"]
        for line in md.splitlines():
            if "| no |" in line:
                self.assertNotIn("become load-bearing", line)

    def test_the_spec_cannot_be_exported_without_a_profile(self):
        with self.assertRaises(ValueError) as cm:
            server._export_spec(self.design_id)
        self.assertIn("no bar", str(cm.exception))

    def test_a_design_is_not_a_run(self):
        # Separate stores on purpose: list_runs reporting an intention as an
        # assessment is the one confusion this instrument cannot afford.
        self.profile()
        self.assertNotIn(self.design_id,
                         [r["run_id"] for r in server._list_runs()])
        self.assertIn(self.design_id,
                      [d["design_id"] for d in server._list_designs()])


class TestHandover(DesignBase):
    """The spec has to survive being handed to a session that saw nothing.

    This is the only part of the design half with no feedback loop: the
    walkthrough ends, the document goes to a fresh session, and if that
    session was told the wrong thing nobody finds out until the build is
    wrong. So the first message is a literal block in the document rather
    than advice about what to say -- advice gets paraphrased, a block gets
    pasted -- and these tests hold the block to its three instructions.
    """

    def test_the_spec_carries_the_first_message_to_paste(self):
        self.profile()
        md = server._export_spec(self.design_id)["markdown"]
        self.assertIn("Start here", md)
        self.assertIn("Read PIPELINE-SPEC.md", md)

    def test_the_paste_block_names_the_three_sections_by_number(self):
        # Each number is read from gen_spec rather than written here, so
        # renumbering a section moves the instruction with it. A paste block
        # pointing at the wrong section number is worse than none: it sends
        # the builder somewhere confidently.
        self.profile()
        md = server._export_spec(self.design_id)["markdown"]
        for const in (server.gen_spec.BUILD_ORDER_SECTION,
                      server.gen_spec.OPEN_SECTION,
                      server.gen_spec.ACCEPTANCE_SECTION):
            self.assertIn("section %d" % const, md)

    def test_an_incomplete_spec_warns_the_fresh_session_not_to_infer(self):
        # The failure this closes: a capable model handed a spec with holes
        # fills them agreeably and never mentions it.
        self.profile()
        md = server._export_spec(self.design_id)["markdown"]
        self.assertIn("Do not infer those sections", md)

    def test_a_complete_spec_drops_the_warning(self):
        self.profile()
        for section in server.gen_spec.REQUIRED:
            server._record_design_decision(self.design_id, section, "Decided.")
        md = server._export_spec(self.design_id)["markdown"]
        self.assertNotIn("Do not infer those sections", md)

    def test_export_returns_the_record_path_not_the_rendered_page(self):
        # PIPELINE.html is around 180 KB. Returning it through a tool result
        # spends the context window on a file nobody reads as text, so the
        # path travels and gen_pipeline.py reads the record directly.
        self.profile()
        out = server._export_spec(self.design_id)
        self.assertTrue(Path(out["design_file"]).exists())
        self.assertIn("gen_pipeline.py", out["visual_build"])
        self.assertIn(out["design_file"], out["visual_build"])
        self.assertNotIn("<!doctype", out["markdown"].lower())


class TestVisualiser(DesignBase):

    def test_a_design_record_renders_a_self_contained_page(self):
        import gen_pipeline
        self.profile()
        server._record_design_decision(self.design_id, 1, "Triages claims.")
        design = server._load_design(self.design_id)
        page = gen_pipeline.render(design)
        self.assertIn("Triages claims.", page)
        # No network: a client's security team should not have to whitelist
        # anything to open a file that was handed to them. The assertion is
        # on *fetches*, not on the string "http" -- the inline SVG icon
        # carries the w3.org XML namespace, which is a URI that is never
        # resolved, and a test that cannot tell those apart would have to be
        # loosened the first time it fired, which is how a gate dies.
        self.assertFalse(
            re.findall(r'(?:src|href|action)\s*=\s*["\']https?://', page)
            + re.findall(r'url\(\s*["\']?https?://', page),
            "the page fetches something over the network")

    def test_an_unfilled_required_section_is_drawn_as_a_hole(self):
        # Not left blank. A blank section reads as "nothing needed here",
        # which is the opposite of what it means.
        import gen_pipeline
        self.profile()
        design = server._load_design(self.design_id)
        self.assertIn("hole", gen_pipeline.render(design))


if __name__ == "__main__":
    unittest.main(verbosity=2)
