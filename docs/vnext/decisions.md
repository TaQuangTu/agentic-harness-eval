# Decisions that belong to a human

Section 20 of the v-next design brief (internal research, not in this repository)
names twelve. HD-13 is not from the brief; it was raised on this branch. None of
them is made here. This file records the question, what the gap map recommends
and why, and what is blocked until someone decides.

The rule the brief sets and this repo keeps: **Claude Code proposes, a human
decides.** A decision is only made when this file carries a name and a date.

| ID | Status | Decided by | Date |
|---|---|---|---|
| HD-1 Dimension count | Open | -- | -- |
| HD-2 Two verdicts | Open | -- | -- |
| HD-3 Gate count | Open | -- | -- |
| HD-4 Tools that send client data out | Open | -- | -- |
| HD-5 Severity scheme | Open | -- | -- |
| HD-6 Assurance offering | Open | -- | -- |
| HD-7 Inferred thresholds | **Partly settled** -- see below | -- | -- |
| HD-8 Naming | **Partly settled** -- see below | -- | -- |
| HD-9 Assessor model and residency | Open | -- | -- |
| HD-10 Probe authority | Open | -- | -- |
| HD-11 Independence | Open | -- | -- |
| HD-12 Reference data ownership | Open, and the most urgent | -- | -- |
| HD-13 External scanners as evidence | Open | -- | -- |

---

## HD-1 -- Dimension count

**Question.** 27 reference dimensions, a compressed 22, or keep 23 and map the
new criteria into them?

**Recommendation: (c), keep 23.** The gap map found almost nothing that is
`Missing` because no dimension could hold it. The gaps are depth, not breadth:
the right dimension usually exists and its L3/L4 descriptor is too vague to
score consistently. Renumbering costs a crosswalk on every past engagement, and
no client has ever asked for more dimensions.

**Blocks.** Canvas v2. Nothing on this branch.

## HD-2 -- Two verdicts

**Question.** Keep one gated technical verdict, or add a separate Value
readiness verdict?

**Recommendation: defer, leaning yes.** The evidence that projects die of
unclear value rather than bad code is strong. But our verdict rule is the most
carefully written thing in the canvas -- "state it once, in one of the five
fixed forms, and never restate it in softer terms" -- and a second verdict is
exactly the softer restatement that rule forbids unless it is designed with the
same care. Do not bolt it on.

**Blocks.** Canvas v2, the scoring skill, the report. Nothing on this branch.

## HD-3 -- Gate count

**Question.** 11 universal gates plus 7 conditional, or merge to 8 plus
conditional?

**Recommendation: neither, as put.** See the gap map's "structural finding
about gates". Our gates are gated *dimensions*; the brief's are binary *tests*.
Keep gated dimensions, add the five outcome states to them, and move the gated
set from 8 to 10 by gating D4 (accountable owner) and D16 (halt and rollback) --
both meet our own stated test that failure is unrecoverable or undetectable,
and their absence is the clearest error the gap map found.

**Blocks.** Canvas v2. The outcome states themselves are built on this branch
and do not depend on this decision.

## HD-4 -- Tools that send client data out

**Recommendation.** Ban by default, allow per engagement with written consent,
never for a client with `residency_requirement: au_only`. This is the one
recommendation that should probably become policy without much debate.

## HD-5 -- Severity

**Recommendation.** CVSS 4.0 with AIVSS v0.8 as a secondary field carrying its
version, revisited when AIVSS reaches v1.0. Our current four severity bands are
anchored on an explicit test and are not broken; this is an addition, not a
replacement.

## HD-6 -- Assurance offering

Commercial. The method supports advisory now and the report template says so.

## HD-7 -- Inferred thresholds

**Partly settled by construction.** Two of the brief's inferred thresholds are
implemented on this branch because they are load-bearing for a check, and they
are implemented as **reference data with an `as_of`, not as constants**, so
changing them is a data edit rather than a code change:

- 90-day freshness for adversarial evidence supporting L4 or L5.
- Evidence-grade binding rules (E3 for L3, E4 for L4, no gate passes on E1/E2).

Everything else in HD-7 -- discovery run counts, human sample rates, alpha
thresholds, probe sizes -- is engagement process and is not implemented.

**Ask.** Confirm the two above as starting values, to be recalibrated after two
engagements.

## HD-8 -- Naming

**Partly settled by construction.** This branch keeps every v1 name: the canvas
name, the five verdict labels, the 1--23 dimension numbering and the four
cluster keys are untouched. It adds the brief's `A1`--`A4` autonomy class IDs,
chosen in the brief specifically so they cannot be confused with maturity
levels L1--L5, and the `E0`--`E4` evidence grades.

**Ask.** Confirm the autonomy class IDs and evidence grade IDs. The D-n
dependency register clash the brief raises does not arise, because this branch
does not renumber dimensions.

## HD-9 -- Assessor model and residency

**Recommendation.** Bedrock with an `au.` inference profile for `au_only`
clients, recorded per run. `residency_requirement` is carried in the engagement
profile on this branch so the field exists before the policy does.

## HD-10 -- Probe authority

**Recommendation.** Contract for it by default. Without it, L4 and L5 need
reviewed E4 evidence from a recent independent tester, and the report must say
which applies. Note the consequence: **without probe authority the assessment
has a hard ceiling of L3 on every control dimension**, which is a commercial
fact worth putting in front of a client before the engagement rather than in
the limitations statement afterwards.

## HD-11 -- Independence

**Recommendation.** Disclose always. Require a reviewer from outside the
delivery team where the relationship is `co_built` or `built`. An assessor that
is a partner of the delivery platform, or that built part of what it assesses,
is not a problem if it is stated; it is a serious problem if it is not.

## HD-12 -- Reference data ownership

**Recommendation: name an owner now.** This is the most urgent decision in the
list and the least interesting, which is why it will be the one that slips.
`engine/reference/` carries dated facts about model retirements, regulatory
commencement dates and threat taxonomies. The staleness check warns at twelve
months. With no named owner every one of those files begins failing its own
check within a year of being written, and a consultancy whose instrument cites
out-of-date law is worse off than one that cites none.

**Blocks.** Nothing technically. Everything practically.

## HD-13 -- External scanners as evidence producers

**Question.** Do we name specific third-party scanners in the method, run them
during an engagement, and let their output raise an evidence grade? Raised by
[NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector), Apache 2.0, a CLI
and MCP server that scans an agent skill package for prompt injection, data
exfiltration, privilege escalation and supply-chain risk, and emits JSON,
Markdown and SARIF.

**Where it would attach.** Not as a dimension. It is an evidence producer for
four we already have, and the fit on one of them is exact:

| Dimension | What the scanner would evidence |
|---|---|
| **D12 Tools/Integration Contracts & AIBOM** (gate) | L4 requires "an AIBOM covering every agent, model, framework, tool and MCP server with provenance checked before load". A scan run before load *is* the provenance check. The strongest fit |
| D5 Security & Trust | the injection and malicious-pattern classes -- but see 1 below: this is the dimension where a static result is most likely to be over-read |
| **D14 Execution Sandboxing & Blast Radius** (gate) | privilege escalation patterns in the package. Says nothing about whether the sandbox holds |
| D2 Context Engineering | what a loaded skill can put into the context window |

It says nothing at all about autonomy class, human approval, consequence tier or
rollback. Nineteen of our twenty-three dimensions are untouched by it, which is
the right proportion for a tool and the wrong proportion for a method.

**Recommendation: yes as a named evidence source, no as a score.** Three reasons
to keep the separation strict.

1. **It would move evidence grades, which is the point -- but only to E3.**
   Today a client who says "we review skills before installing them" gets E2 at
   best, and EG-1 caps D12 at L2. A scan report with a run date, a pinned scanner
   version and a SARIF file is E3 Observed, and E3 is the ceiling. **All of its
   analysis is static**, plus an optional stage where a model reads the file
   contents. It proves a package was inspected, never that a control held under
   attack. A CI job that blocks the build is still evidence that the scan is
   *configured*, not that injection was *tested* -- which is precisely what D5 L4
   asks for. A green tick must not be read as E4 on any dimension.
2. **Its 0--100 score must not enter our ladder.** It is an additive severity
   tally -- CRITICAL +50, HIGH +25, and a multiplier if executable scripts are
   present -- not a maturity measure. It collapses the configured / enforced /
   tested distinction that L1--L5 exists to preserve. We have one scoring model
   and one bar, and a second number that means something else is the softer
   restatement the verdict rule forbids. Cite the findings, cite the date and the
   version, never the number.
3. **Its optional LLM stage sends code to a model, which is HD-4.** Static mode
   is local; the semantic stage is not. On an `au_only` engagement, static only.
   Whoever settles HD-4 settles this too.

**The part worth stealing is not the scanner.** Its baseline file suppresses a
known finding by exact fingerprint over `id`, `path`, `message` and a written
`reason`, and **changing either the source or the scanner version re-activates
it**. That is the discipline our `CNA` `reason_code` and `NA` `basis` do not yet
have. Today a basis is free text bound to nothing: an NA recorded once stays
recorded after the thing it was about has changed, and a waiver that cannot go
stale is a waiver nobody has to defend twice. Binding a basis to what it rests on
is a genuine improvement to the instrument and is independent of whether we ever
run their tool.

**Two of its own defects are worth reading before trusting its output.** Issue
[#389](https://github.com/NVIDIA/SkillSpector/issues/389): scan coverage never
affects the exit code, so a run that inspected almost nothing exits green. Issue
[#630](https://github.com/NVIDIA/SkillSpector/issues/630): a baseline entry
suppresses only the first occurrence. The first is exactly the fault this repo
fixed in its own `verify.py` in `3c71213` -- a check that cannot fail is worse
than no check, because it is counted in the total and read as cover. If we cite
a scan as evidence, we cite what it covered, not that it passed.

**Relation to SkillEvaluator**, which this instrument was already benchmarked
against: complementary, not duplicative. SkillEvaluator embeds SkillSpector as
its Tier 1; its Tier 3 live evaluation is the part that could produce E4, and
that is a separate question.

**Also worth noting for our own hygiene, separately from client work.** This
repo ships a plugin that other people load. Scanning our own `SKILL.md` files
before we publish them is the same argument we would be making to a client, and
refusing to take it ourselves is not a position we could defend.

**Blocks.** Nothing on this branch; deliberately not implemented. Implementing
it means a reference-data entry with `as_of` and `source_refs` like every other
external fact, which lands it straight on HD-12: an unowned list of third-party
tools goes stale faster than the regulatory packs do. Decide HD-12 first.
