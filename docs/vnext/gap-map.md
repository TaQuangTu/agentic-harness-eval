# Gap map: the v-next brief against the canvas we actually have

Work Package 0 of the v-next design brief (internal research, not in this repository).
The brief proposes a larger canvas, a classification step, evidence grading, five
gate states and twenty-seven consistency checks. Before any of that touches
`server/canvas.json`, this document says what the current canvas already does,
what it does weakly, and what it does not do at all.

Read with:

- [`current-canvas.md`](current-canvas.md) -- the 23 dimensions, 8 gates, the
  ladder and all 115 level definitions, generated from the canvas so it cannot
  go stale.
- [`decisions.md`](decisions.md) -- the twelve decisions the brief says belong
  to a human, none of which this document makes.

---

## Summary

The current canvas is in better shape than the brief assumes. It already has
the thing most maturity models get wrong: a **ladder whose rungs are about
enforcement**, not about documentation quality. L2 "Stated" versus L4 "System
enforced, fails closed, outside the model" is the same distinction the brief
spends Principle P3 arguing for, and the canvas got there first. The eight
gates are chosen on a defensible rule -- failure is unrecoverable or
undetectable -- rather than on a vote about what matters most.

What the canvas lacks is not dimensions. It is **the apparatus around a score**:

| Gap | What is missing | Brief |
|---|---|---|
| Proportionality | Every solution is held to one bar. A read-only summariser and an agent that moves money both need L4 on all eight gates | 7.1, 7.2 |
| Evidence grading | A level is awarded. Nothing records whether it rests on someone's word, a design document, an inspected config or a test the assessor ran | 10.2 |
| Gate states | A gate passes or fails. "We confirmed this is broken" and "we looked and could not confirm it is safe" are the same cell | 8.1 |
| Control character | No distinction between a deterministic control outside the model and a classifier that usually works | 10.6 |
| Freshness | A penetration test from two years ago counts the same as one from last month | 7.4 |
| The clock | Every date is computed against whatever the build machine thinks today is | 14.1 |
| Wording | Nothing stops a report saying "unsafe" about something we merely failed to confirm | 16.3 |

Five of those seven are cheap, are additive, and change what the instrument can
say. They are what this branch builds. The dimension restructure is not, and is
not attempted here.

**The recommendation this gap map makes: do not restructure the canvas.** Take
option (c) on HD-1 -- keep 23 dimensions and map the new criteria into them --
and spend the effort on the apparatus instead. Reasons, in order:

1. Nothing in the classification table below is `Missing` *because no dimension
   could hold it*. The gaps are almost all `Partial`: the right dimension
   exists and its L3/L4 descriptor is too vague. Rewriting 115 level
   definitions is real work and does not need 27 dimensions to be worth doing.
2. The brief's own D1--D27 shape splits several dimensions the canvas
   deliberately keeps whole, and the canvas's causal chain
   (foundation to governance to delivery to outcomes) survives the split
   badly.
3. Comparability. Every report issued to date is scored 1--23. A renumber
   costs a crosswalk on every past engagement and buys nothing a client reads.
4. The four genuinely new subjects -- value case and unit economics, agent
   supply chain, execution containment as distinct from injection containment,
   and operating model -- are three-quarters covered by D23, D12, D14 and D4
   respectively. The fourth-quarter is descriptor work.

---

## Gates: the brief's eleven against our eight

The brief proposes 11 universal gates and 7 conditional ones. Ours are
dimensions that happen to be gated, which is a different shape: a gate in our
canvas is a *subject* that must reach L4, not a *test* that must not fail.
That difference matters and is argued at the bottom of this section.

| Brief gate | Our gate dimension | Class | What is missing |
|---|---|---|---|
| **G1** Accountable owner | D4 Team/Ownership & Accountability -- **not gated** | Partial | The subject exists and is scored. It is not a gate, so a solution with nobody able to stop it can still be Ready. The brief is right and we are wrong: this is the cheapest gate in the set and the one every regulator names first |
| **G2** Inventory reconciled | D12 Tools/Integration Contracts & AIBOM (gate) | Partial | We require an AIBOM. We do not require it to be *reconciled against what is actually in the code*, which is the only part that catches anything. The reference engagement's twelve unread subsystems were all inventory failures |
| **G3** Decision locus | D7 Architectural Governance & Business Rules -- **not gated** | Partial | D7 asks whether business rules live outside the model. It does not ask the narrower, harder question: for *this* consequential decision, who decides? Not gated, and on a credit or eligibility solution it should be |
| **G4** Consequential action control | D8 Boundary Enforcement & Escalation (gate) | Partial | Closest match in the set. D8 L4 requires enforced boundaries. It does not require that the approval screen *shows the full parameters*, which is how human-in-the-loop is bypassed in practice, nor that no flag can skip the control |
| **G5** Rule of Two | D5 Security & Trust -- **not gated** | Missing | We have no concept of the trifecta as a *flow property*. Injection is scored as a control on a dimension; the brief scores it as a structural property of each flow. This is the single largest analytical gap and it is not a dimension gap -- it is a missing register (R2F) |
| **G6** Identity and secret isolation | D6 Identity/Access & Secrets (gate) | Covered | Our L4 already names least privilege in configuration, short-lived task-scoped credentials, on-behalf-of delegation, vaulted secrets with rotation. The brief adds token audience validation and "secrets must not appear in model-visible context", both of which are descriptor additions, not new subjects |
| **G7** Execution containment | D14 Execution Sandboxing & Blast Radius (gate) | Partial | Subject covered. Missing the one thing 2026 taught: isolation must be *proven by a pre-run egress test*, not declared. A declared sandbox with live egress scores L4 today |
| **G8** Decision reconstructability | D20 Observability & Decision Trail (gate) | Partial | We require a decision trail. We do not require that the client can actually *reconstruct a decision the assessor picks*, which is a drill, not a document review |
| **G9** Measured change | D18 Release/Versioning & Environments (gate) | Partial | D18 covers environments and versioning well. It does not tie a model, prompt, tool-schema or guardrail change to a recorded regression run, which is the specific failure that degraded Claude Code in April 2026 |
| **G10** Halt, rollback, runaway limits | D16 Reliability & Operations -- **not gated** | Partial | Subject exists, not gated, and the descriptors predate the 2026 finding that framework defaults are now effectively unlimited. A loop limit left at the framework default should count as unset |
| **G11** Lifecycle | D15 Model Selection & Switching + D22 Drift/Metrics & Retirement -- **neither gated** | Partial | Split across two dimensions, neither gated. Running a model past its retirement date is an availability incident with a known date on it, which is exactly the "unrecoverable or undetectable" test our gate definition uses |
| **CG-ADM** privacy policy discloses ADM | D9 Data Governance/Privacy & Compliance (gate) | Partial | D9 is the right home. It has no concept of a dated obligation that is not yet in force |
| **CG-IA** impact assessment | D9 | Missing | No jurisdiction-aware impact-assessment test |
| **CG-FALLBACK** manual fallback tested | D16 | Missing | -- |
| **CG-LEND** responsible lending | -- | Missing | No sector packs exist |
| **CG-CONTEST** human review route | D10 Human-Agent Interaction | Partial | D10 covers the interaction, not the affected person's right of review |
| **CG-VIC**, **CG-ISM** | -- | Missing | No jurisdiction packs exist |

### The structural finding about gates

Our gates and the brief's gates are **not the same kind of object**, and the
gap map should not pretend they are.

Ours are dimensions with `gate: true` and a bar of L4. The verdict rule reads
the level. The brief's are binary tests with five outcome states, and a gate
can fail even where the dimension scores well, because a single flow breaks it.

The brief's shape is better for one specific reason: it can distinguish
`FAIL_CONFIRMED` from `FAIL_NOT_DEMONSTRATED`. Our canvas already understands
that distinction at the *verdict* level -- "Incomplete - not assessable" exists
precisely so an unassessed gate does not read as a failed one -- but it
understands it nowhere else. A gate we looked hard at and found broken, and a
gate we could not get access to, produce the same L-number.

**Proposed resolution, for a human to confirm (HD-3):** keep the eight gate
dimensions and add gate *outcome states* as a field on the gate dimension's
score, rather than adding eleven new gate objects. That preserves
comparability, preserves the verdict rule, and buys the distinction that
matters. Add D4 (owner) and D16 (halt) to the gated set, taking it from 8 to
10, because both meet our own stated test and their absence is the clearest
error the gap map found.

---

## Every v1 dimension against the brief's proposed shape

Read this as the answer to "if we did restructure, where would each of ours
go?" -- not as a plan to do it.

| v1 | Dimension | Brief's proposal | Verdict |
|---|---|---|---|
| 1 | Purpose & Value | D1 Agency fit, D4 Value case | Split. D1's "should this be an agent at all?" is genuinely new and belongs in D1 as an added L1--L2 anchor, not a new dimension |
| 2 | Context Engineering | D9 Context, state and memory | Keep. Brief adds context *composition measurement* (tokens by source), which is a descriptor addition |
| 3 | Memory & State | D9 | Merge candidate with 2, but the canvas separates them deliberately and the reference engagement's hidden memory table argues for keeping state visible on its own |
| 4 | Team/Ownership & Accountability | D2 Accountability, D26 Operating model | Keep, and **gate it** |
| 5 | Security & Trust | D14 Injection containment, D15 Execution containment, D18 Threat modelling | The brief splits this three ways. Our D5 is doing too much and this is the strongest case in the brief for a split -- but D14 already holds execution containment, so the real split is D5 into injection containment and adversarial assurance |
| 6 | Identity/Access & Secrets (gate) | D12 Agent identity | Keep as is. Best-matched dimension in the canvas |
| 7 | Architectural Governance & Business Rules | D6 Decision locus, D7 Orchestration | Keep, add the decision-locus question as an L3/L4 anchor, and consider gating |
| 8 | Boundary Enforcement & Escalation (gate) | D13 Tool authority, D17 Guardrail enforcement | Keep. Add "the approval shows full parameters" and "no flag skips the control" to L4 |
| 9 | Data Governance/Privacy & Compliance (gate) | D5 Affected parties, D10 Data readiness | Keep. This is where the regulatory packs land |
| 10 | Human-Agent Interaction | D24 Human oversight effectiveness | Keep. Add oversight *effectiveness* measures -- automation bias and approval fatigue are measurable and we do not measure them |
| 11 | Workflow & Process | D7 Orchestration | Keep |
| 12 | Tools/Integration Contracts & AIBOM (gate) | D8 Tool contract quality, D16 Supply chain | Keep. Tool-contract quality is machine-checkable and should become an automated check feeding this dimension |
| 13 | Inter-Agent Communication & Delegation (gate) | D7 | Keep |
| 14 | Execution Sandboxing & Blast Radius (gate) | D15 | Keep. Add the proven-not-declared egress test to L4 |
| 15 | Model Selection & Switching | D11 Lifecycle and portability | Keep, and **consider gating** with 22 |
| 16 | Reliability & Operations | D23 Reliability and runaway containment | Keep, and **gate it** |
| 17 | Performance & Scale | D23 | Keep |
| 18 | Release/Versioning & Environments (gate) | D20 Release gating | Keep. Add the regression-run requirement |
| 19 | Verification & Quality | D19 Evaluation design and measurement validity | Keep. The brief's evaluation material is the richest part of Section 9 and our D19 is the vaguest gate-adjacent dimension we have. Judge validation, pass^k and statistical honesty are all absent |
| 20 | Observability & Decision Trail (gate) | D21 | Keep. Add the reconstruction drill |
| 21 | Knowledge & Feedback Loops | D19, D22 | Keep |
| 22 | Drift/Metrics & Retirement | D22 Production monitoring, D11 Lifecycle | Keep |
| 23 | Cost & Unit Economics | D4 Value case, D27 Value realisation | Keep. The brief wants a second verdict here (HD-2); see below |

No v1 dimension is proposed for deletion. That is itself a result: the canvas's
subject coverage is sound and the argument is entirely about depth.

### Two ladders that scored the wrong direction — fixed

Both found by classifying the brief's criteria one at a time against the level
descriptors, and both were defects in our ladder rather than gaps against the
brief. Neither is on a gate, which is why neither had bitten.

**Both are now fixed in `canvas.json`.** They are kept here because the reason
is worth keeping: each had put an *operating-model choice* on a maturity rung,
which scores a design decision as a defect. That is a shape to watch for in any
new descriptor, and it is the opposite of the instrument's own rule that a level
describes how well a thing is controlled, not which thing was built.

**D10 Human-Agent Interaction puts "human on the loop" above "human in the
loop".** L3 reads "Human reviews in the loop"; L4 reads "Human on the loop".
On the loop is the weaker involvement -- the human monitors and may intervene,
rather than approving each action -- so on a solution where a human decision
maker of record is *required*, the canvas scores compliance as less mature than
the thing the requirement exists to prevent. L4's "automation bias countered by
requiring a recorded judgement" pulls the other way, which is why this reads as
a maturity ladder rather than an obvious error, but the ordering is still wrong.

The fix was not to swap the rungs. Both shapes are right for different systems,
which is exactly what the autonomy class is for: at `A4_act_autonomously`
on-the-loop is the mature answer, and at `A3_act_with_approval` in-the-loop is.
The bar already scaled by class; the *descriptor* did not.

So the descriptors stopped naming a shape. L3 now asks whether the supervision
shape is a **recorded decision that matches the autonomy class**, and L4 asks
whether that shape **holds under load** — the raw action displayed, displayed
logged against executed, persuasive framing banned, automation bias countered,
review burden measured, and where the human monitors rather than approves,
intervention demonstrably possible before the action lands. A required human
decision maker is now evidence of control at both rungs, never immaturity.

**D11 Workflow & Process made "always running" part of the go-live bar.** L4
required "always running with priorities set by the human". An agent that runs
on demand or in a nightly batch failed L4 through an operating-model choice, not
a defect. A maturity bar should not bundle a deployment shape into it.

L4 now reads "the run trigger — on demand, scheduled or continuous — is a
deliberate choice with the queue's priorities set by the human". The control
being scored is that somebody chose and can say why, which is what the rung was
reaching for; the schedule itself was never the thing.

---

## What this branch builds, and what it does not

**Builds** -- additive, keeps every v1 run record building, testable now:

| Brief | Change |
|---|---|
| 7.1, 7.2 | Engagement profile with autonomy class. The bar becomes class-scaled: `required_level` may raise a dimension's bar, never lower it below the canvas floor |
| 10.2 | Evidence grades E0--E4 on every score, with the binding rules: assertion or document only caps at L2, L3 needs E3, L4 needs E4, a gate cannot pass on E1 or E2 |
| 10.6 | `structural` and `ga_verified` on control evidence. A prompt-only control cannot score above L2 |
| 8.1 | Five gate outcome states on gate dimensions, replacing an implicit pass/fail |
| 14.1 | `report_date` as the clock for every freshness and commencement test, never the build machine |
| 16.3, 18.2 | `wording.yaml`, and a renderer plus consistency check that read the same prohibited list |
| 18.2 | `engine/reference/` as a versioned set, every file carrying `as_of`, `source_refs` and `verification` |
| 17.2 | `sweep_terms.yaml` -- the vocabulary-first sweep as engine data rather than a habit |
| 18.1 | The consistency checks from 18.1 that read only the run record and reference data |

**Does not build** -- needs a human decision, a canvas rewrite, or both:

- Canvas v2 and any dimension renumber (HD-1, HD-3).
- The second Value readiness verdict (HD-2).
- The regulatory pack machinery and the R01--R66 obligations register. The
  pack *shape* is stubbed in `packs.yaml` so the switching rule is expressible,
  but no pack is populated and none is switched on.
- The probe pack, the scanner toolchain and the automated checks (AC-*). These
  need a client environment and written authorisation; they cannot be built
  against nothing.
- Krippendorff's alpha, the gold set, and two-human scoring. These are
  engagement process, not engine code.

---

## The repository-legibility question this raises

The brief's Principle P6 -- "the harness is itself an agentic system and must
be evaluated like one" -- lands on a capability this repo was already building:
pointing the instrument at a *repository* and asking what a competent engineer
could determine from it alone.

The two meet at **evidence grade**. A repository read is an E3 evidence source
and can never be E4: a CI job in a config file proves the job is *configured*,
not that it *ran*. That is a hard ceiling, it is checkable, and it is the
honest answer to the question "can you assess a system from its repo?" -- yes,
up to L3, and no further without watching it run. That ceiling is implemented
on this branch and is the reason the legibility work and the evidence-grading
work shipped together.
