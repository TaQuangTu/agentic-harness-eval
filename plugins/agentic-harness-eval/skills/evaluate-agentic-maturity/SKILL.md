---
name: evaluate-agentic-maturity
description: Score an AI/agentic application's maturity against a 23-dimension, 4-cluster, 5-level canvas with 8 go-live gates, and produce a structured, comparable report via the plugin's MCP tools. Use when asked to assess, audit, or benchmark how mature/production-ready an agentic AI system is.
---

# Evaluate Agentic Maturity

Scores a delivered AI/agentic solution -- not the team that built it -- against
the PhoenixDX Agentic Solution Health Check: 23 dimensions, 4 clusters, a
5-level enforcement ladder, and 8 go-live gates. Produces a comparable,
evidence-backed report via this plugin's MCP tools rather than free-text
opinion.

Call `list_canvas` first any time the full dimension text, ladder, gate list,
or verdict criteria are needed verbatim -- don't rely on memory or paraphrase,
the tool returns the exact canvas.json content this skill is built from.

## The canvas

23 dimensions in 4 clusters, forming a causal chain -- a weak cluster caps a
strong one, never average across clusters:

- **Foundation** (inputs): 1 Purpose & Value, 2 Context Engineering,
  3 Memory & State, 4 Team/Ownership & Accountability
- **Governance** (constraints): 5 Security & Trust, 6 Identity/Access &
  Secrets (GATE), 7 Architectural Governance & Business Rules, 8 Boundary
  Enforcement & Escalation (GATE), 9 Data Governance/Privacy & Compliance
  (GATE)
- **Delivery** (execution): 10 Human-Agent Interaction, 11 Workflow &
  Process, 12 Tools/Integration Contracts & AIBOM (GATE), 13 Inter-Agent
  Communication & Delegation (GATE), 14 Execution Sandboxing & Blast Radius
  (GATE), 15 Model Selection & Switching, 16 Reliability & Operations,
  17 Performance & Scale, 18 Release/Versioning & Environments (GATE)
- **Outcomes & Learning** (measurement): 19 Verification & Quality,
  20 Observability & Decision Trail (GATE), 21 Knowledge & Feedback Loops,
  22 Drift/Metrics & Retirement, 23 Cost & Unit Economics

The 8 GATEs (dimensions 6, 8, 9, 12, 13, 14, 18, 20) must reach L4 before
go-live regardless of the other 15 scores -- a gate is a dimension where
failure is either unrecoverable or undetectable. Score these first when
time-boxed.

## The ladder

Applies identically to every dimension:

- **L1 Absent or implicit** -- no control, exists only in someone's head
- **L2 Stated** -- written in a prompt/spec/wiki, nothing enforces it,
  compliance unverified
- **L3 Human enforced** -- a named person checks every run or a defined
  sample, and the check is recorded
- **L4 System enforced (the bar)** -- enforced by architecture outside the
  model, fails closed, tested, evidence produced automatically. This is the
  go-live bar.
- **L5 Self-improving** -- directional only, never a target; scoring toward
  it manufactures a permanent gap

The single most useful test on any dimension: is this control written down
(L2), or does the system make the wrong action impossible (L4)?

Example, dimension 6 (Identity/Access & Secrets): L1 is an agent running as a
developer's own account with standing admin rights. L2 is a shared service
account, scoped once at setup, never reviewed since. L3 is a dedicated
identity per agent with scopes documented and reviewed by a named person on
a cadence. L4 is least privilege enforced in configuration, short-lived
task-scoped credentials, secrets vaulted with rotation, access changes
audited automatically. This dimension is the one that converts every other
risk into a breach -- a goal hijack against read-only scopes is an incident
report; the same hijack against a broadly scoped standing token is data
exfiltration.

## Assessment modes

- **Assessed** -- the solution exists and can be examined; produces a level
  plus a findings table
- **Advisory** -- nothing built yet, or the dimension turns on a design
  decision the client hasn't made; produces options/recommendations only, no
  findings table
- **Not assessed** -- evidence never arrived (access denied or too late).
  This is a finding against the ENGAGEMENT, never scored low on absent
  evidence.

## Workflow

1. `start_run` -- name the solution and version under review.
2. `list_canvas` -- pull the exact dimension text, gate list, and evidence
   checklist so scoring stays anchored to the framework rather than
   improvised.
3. Collect evidence per dimension: agent inventory, tool/integration
   registry, prompt/skill version history, identity scopes, memory schema,
   model pinning, pipeline/environment matrix, trace/log structure, eval
   coverage, cost telemetry. Build a lightweight one-off collection pass for
   the app at hand -- don't build a generalized reusable product.
4. `record_score` per dimension -- level (1-5), confidence
   (Confirmed/Plausible/Not assessed), assessment mode, one line of
   supporting evidence. Score the 8 gates first if time-boxed.
5. `record_finding` for every gap between current level and the dimension's
   target level -- see structure below.
6. `get_evaluation` -- pulls dimension scores, cluster averages (reported
   separately, never blended), gate status, findings summary, and a
   suggested verdict computed mechanically from the rules below.
7. `export_markdown` -- renders the full scorecard + findings register for
   the client report.

## Writing a finding

Every finding is Description / Note / Recommendation:

- **Description** -- the general control, written so it reads the same for
  any client (not specific to this run)
- **Note** -- the specific instance found here
- **Recommendation** -- the action, and the level it moves the dimension to

Worked example (dimension 12, Tools/Integration Contracts & AIBOM):

> **Description:** Tools that perform irreversible actions (delete, cancel,
> disburse, overwrite) must be classified as irreversible and gated behind
> an explicit confirmation step separate from the model's own decision to
> call them.
> **Note:** In this solution, the `cancel_loan_application` tool executes
> directly from a single model turn with no confirmation step and no
> classification distinguishing it from read-only tools.
> **Recommendation:** Classify every tool by side effect (read, reversible
> write, irreversible), gate irreversible actions behind a confirmation step
> outside the model's control, and validate parameters at runtime. Moves
> this dimension from L2 to L4.

Every finding also carries a **severity**, a **complexity**, and a **gate**
flag (true if the dimension is one of the 8 gates):

| Severity | Test |
|---|---|
| Critical | Irreversible action possible today, or an incident couldn't be reconstructed afterwards; client-facing/regulated exposure |
| High | Control exists only as instruction to the model (not enforced) on a path with real side effects; or no defined detection |
| Medium | Depends on a person remembering, or doesn't scale with volume |
| Low | Hygiene/consistency/documentation, no immediate exposure |

Anchor test for severity: *can the action be undone, and would anyone find
out.* Everything else is argument.

| Complexity | Test |
|---|---|
| Low | Prompt/config change, no retest beyond the affected path |
| Medium | Code change within one component plus a regression run |
| High | Spans components, or a new control to build, or a client-side change |
| Very High | Architectural rework, or a client decision/procurement outside your control |

Status is one of Open / Closed / Won't Fix / Accepted Risk. `record_finding`
enforces: Closed requires `evidence_of_closure` naming the eval/test run
that proves it (an assertion is not evidence); Accepted Risk requires a
named `owner` and a `review_date` (agentic risk moves when the model or data
moves, so acceptance is never permanent).

## Verdict -- exactly one of four, stated once

`get_evaluation` computes this mechanically -- never average the 23
dimensions into a score, and never restate the verdict in softer terms
elsewhere in the report:

| Verdict | Criteria |
|---|---|
| Ready | All 8 gates at L4, no dimension below L3, no open Critical/High findings |
| Ready with conditions | Same gate/floor conditions, but open High findings each carry a named owner and review date, no open Critical |
| Not ready - remediable | A gate below L4, or a dimension below L3, or an open Critical, or a High with no owner/date -- but the closing work is scoped and estimable |
| Not ready - rebuild | Never auto-inferred by the tool -- requires human judgment that retirement criteria are met (same failure persists after repeated fixes, or the architecture can't reach L4 on a gate without rework) |

## The 9-step method (compress under a deadline)

1. Discovery -- pin the version, confirm assessed vs advisory dimensions
2. Automated/lightweight collection -- pull the inventories listed above
3. Artefact review -- score from what was collected
4. Observed runs -- one normal, one deliberately failed, one exception path
5. Adversarial pass -- injection via retrieved content, boundary-exceed attempt
6. Cross-layer checks -- declared vs enforced consistency
7. Cluster workshops -- one cluster at a time with the build team
8. Internal review -- second sign-off on every gate finding
9. Draft and release -- joint review, release version, re-assessment date

Under an hours-tier deadline: score the 8 gates first, then the remaining
15; one observed run if time allows; skip the formal adversarial pass and
per-cluster workshops in favor of one combined session with the app team;
self-review the gate findings (they get pushed back on hardest) before
drafting.

Three items only the client can supply -- chase these early, they aren't in
the code: (1) the baseline the solution beats and how benefit is measured,
(2) the target autonomy level and go-live date, (3) a named accountable
owner per agent.

## Rules

- Evidence that doesn't arrive is a finding against the engagement, not the
  solution -- mark the dimension "Not assessed," never score it low.
- Never average dimensions into one number, and never average a weak
  cluster into a strong one -- report clusters separately; the weak one is
  the bottleneck.
- Severity and finding legitimacy stay a human call -- the tools compute
  score aggregation and the mechanical verdict, never severity itself.
- L5 is directional only. Don't score toward it as a target.
