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

## Depth probes -- Memory, Retrieval/RAG, Architecture

These three subjects are where a solution most often sits at L2 while
presenting as L4, and each is spread across several dimensions rather than
owning one. Route findings to the dimension named below -- do not add
dimensions, the 23 are fixed so runs stay comparable and the gate/verdict
rule stays intact.

Before probing any of the three, settle the applicability question first.
Absent is not the same as immature:

- A **deliberately stateless** agent is a legitimate design and can be
  correct at L4 -- it removes memory poisoning (ASI06) as a class. Do not
  read d3 L1 ("no persistence") as covering it. If statelessness is stated
  in the prompt or design and holds in the schema, score the durable stores
  that remain and say the stateless choice was deliberate.
- A solution with **no retrieval** is Advisory on the retrieval probes, not
  L1. Score d2 on the context it does assemble.
- Equally, do not credit an intention. Stateless-by-prompt with a durable
  table the agent writes to is not stateless; check the schema, not the
  instruction.

### Memory & State -- d3, with retention to d9 and read access to d6

- **Layer separation.** Are episodic (what happened this run), semantic
  (learned/curated fact) and state (where the process is up to) distinct
  stores with distinct write rules, or one undifferentiated table? One
  store is L2 however well documented.
- **The write boundary is the highest-value probe.** Can a model-extracted
  or user-supplied value become durable fact without validation? If yes it
  is ASI06 memory poisoning and it is at least High, because a poisoned
  entry is read back as trusted on every later run. L4 requires the write
  path to validate, and untrusted input to be structurally unable to reach
  durable memory.
- **Retention.** A TTL, an expiry attribute, a purge job, an agreed
  retention period. Grep the schema for retention primitives; their total
  absence is the common finding and it lands on d9 as much as d3.
- **Inspect and flush.** Can a named person read what the agent believes,
  and delete it? No flush procedure caps d3 at L2 regardless of layering.
- **PII on write.** Is anything screened before it persists, and is PII
  typed into named fields or dissolved into free-text/JSON blobs? PII
  inside a blob cannot be located, redacted, exported for a subject-access
  request or deleted by field -- state that consequence, not just the
  absence.

### Retrieval / RAG -- d2, with permissions to d6/d9 and grounding to d20

- **Permission-aware retrieval is the gate concern, and it is the one most
  often missed.** Does retrieval respect the calling user's entitlements at
  query time, or does the index flatten every source into one corpus every
  caller can reach? A flattened index is a confused-deputy data-exfiltration
  path and belongs on d6 or d9 as a gate finding, not on d2 as context
  hygiene.
- **Embedding model and index pinning.** Is the embedding model pinned and
  versioned, and is a re-embed a controlled event? An unpinned embedding
  model silently changes every result with no code change and no trace --
  the definition of undetectable, so it carries d15 weight too.
- **Index freshness against the source of truth.** How does the index learn
  a source document changed or was withdrawn? If nothing re-indexes on
  change, the agent cites retracted content confidently. Ask for the
  reconciliation job, not the ingestion job.
- **Chunking and instruction isolation.** Is retrieved content fenced and
  labelled as data, or concatenated into the instruction region? The latter
  is the primary injection path (ASI01) and is where the adversarial pass
  in step 5 should aim.
- **Retrieval quality is measured, not asserted.** "Retrieval quality
  measured" in d2 L4 means a number: precision/recall or answer-grounding
  on a held-out set, re-run on change. A demo that retrieved the right
  document once is not measurement.
- **Grounding and citation.** Does every retrieved claim carry a resolvable
  citation, and is the citation verified server-side to be genuinely
  present in the source rather than produced by the model? Server-side
  substring validation of a quoted snippet is a real L4 control and should
  be credited where found.

### Architecture -- d7, d11, d13 and d16, with vendor coupling to d15 and d12

Route by what the answer is about, not by calling it all "architecture":
**d7 Architectural Governance & Business Rules** takes the rationale questions
(was an agent warranted, was the split justified); **d11 Workflow & Process**
takes how the orchestration actually runs; **d13 Inter-Agent Communication &
Delegation** is the gate and takes the authentication surface between agents;
**d16 Reliability & Operations** takes idempotency, retry safety and failure
isolation.

- **Was an agent warranted at all?** The most valuable and most-skipped
  question. If the work is deterministic, a workflow with an LLM at one
  step is cheaper, testable and auditable; an agent chosen for a
  deterministic task imports every risk in this canvas for no benefit.
  Record the answer even when it is yes -- absence of a stated rationale
  is itself a d7 finding, because it is a governance gap rather than a
  workflow one.
- **Single agent versus multi-agent, justified.** Multi-agent multiplies
  d13's authentication surface. If agents were split for narrative rather
  than for isolation or scale, say so; if they were split for genuine
  failure isolation, credit it.
- **Idempotency and retry safety (d16).** What happens when a step is
  retried after a partial write, or a duplicate event arrives? An
  orchestrator that retries a non-idempotent side effect is Critical by the
  anchor test (irreversible, and nobody finds out).
- **Failure isolation (d16).** Does one failing tool, agent or provider
  degrade the run or stop the system? Look for bulkheads, timeouts and
  defined fallback behaviour per dependency, and for handlers that swallow
  -- a catch-all that logs and continues converts a hard failure into a
  silent wrong answer, which is worse.
- **Reproducibility of a single execution.** Can one past run be replayed:
  pinned model version, sampling parameters, prompt version, retrieved
  context and tool responses all recoverable and joined to that execution?
  This is d20's real test. Token counts and payload dumps that cannot be
  joined back to the decision they produced are telemetry, not a trail.
- **Vendor and model coupling.** Is the provider swappable, or is the
  architecture load-bearing on one vendor's proprietary orchestration?
  Record the switching cost -- it is a d15 finding and usually Very High
  complexity.

## Assessment modes

- **Assessed** -- the solution exists and can be examined; produces a level
  plus a findings table
- **Advisory** -- nothing built yet, or the dimension turns on a design
  decision the client hasn't made; produces options/recommendations only, no
  findings table
- **Not assessed** -- evidence never arrived (access denied or too late).
  This is a finding against the ENGAGEMENT, never scored low on absent
  evidence.

`record_score` enforces the difference rather than trusting it. An Assessed
dimension must carry both a level and a confidence. Advisory and Not assessed
take no `level` at all and the tool refuses one: a level on a dimension nobody
examined is indistinguishable downstream from a level that was observed -- it
enters the cluster average, the gate test and the verdict as a fact. Say what
is missing in `note` instead, and raise the finding against the engagement.

A Not assessed dimension also needs one of two things, and they are different
claims: a `cna_reason` (we could not assess it) or a `not_applicable_basis` (it
does not apply). **Either one requires the engagement profile to be set first,
and `record_score` refuses it otherwise.** A waiver is bound to the facts it
rests on -- NA to what the system does, CNA to the access we were given -- and
re-activates when those change, so that "sandboxing does not apply, the agent
only reads" cannot outlive the sprint that gave the agent a shell. A waiver
bound to nothing is one nobody ever has to defend twice.

Everything downstream follows from that. Cluster averages are taken over the
dimensions actually assessed and carry the count they are over, since "3.2 over
five of five" and "3.2 over two of five" are not the same claim. An unassessed
gate produces the `Incomplete - not assessable` verdict, never a "Not ready"
form. And the deck refuses to build at all while any dimension has no level,
because it charts every dimension as a level and a missing spoke reads as a low
score -- build the report alone and state the coverage gap in the narrative.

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

## Verdict -- exactly one of five, stated once

`get_evaluation` computes this mechanically -- never average the 23
dimensions into a score, and never restate the verdict in softer terms
elsewhere in the report:

| Verdict | Criteria |
|---|---|
| Incomplete - not assessable | One or more gating dimensions were never assessed, so none of the four below can be reached. This one is tested first: a gate nobody could examine is not a gate that failed, and returning a "Not ready" form over it turns a gap in the ENGAGEMENT into a defect in the SOLUTION. Name the missing evidence, who can supply it, and which dimensions are blocked on it |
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

## After scoring

This skill ends at a complete run record. The client-facing deliverables are a
separate job with a separate skill: `produce-health-check-artefacts` (command
`/health-check-artefacts`) generates the Word report and the single-file HTML
scroll story from that record, so the two cannot disagree about a number. Hand
over to it rather than writing either artefact by hand.
