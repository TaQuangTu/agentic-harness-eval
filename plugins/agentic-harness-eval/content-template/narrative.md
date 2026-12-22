# INDEPENDENT ASSESSMENT
# Agentic Solution Review Report

<!--
This is the report. Every heading below is part of the instrument and should
survive; every line of prose is an instruction to be replaced.

Marker names are a contract with engine/gen_report.py. A marker left in place
is filled from the run record. A marker deleted means that content does not
appear in the report - which is a decision, not a default. Delete nothing you
have not decided about. engine/gen_report.py raises on any marker that survives
substitution and engine/verify.py checks both artefacts again afterwards, so a
typo in a marker name is caught, not shipped.

The two `# ` lines above take the Word template's Title style. They must match
brand.DOCX_TITLE_LINES exactly.

Available markers, written below without their braces so that this comment
does not itself trip the unresolved-marker check. Wrap each in double braces
to use it.

  tables    DIMENSION_SCORES  ACTIONS_BEFORE  ACTIONS_NEXT
            ASSUMPTIONS  DEPENDENCIES  CORRECTIONS
  per cluster, for X = FOUNDATION | GOVERNANCE | DELIVERY | OUTCOMES:
            LEVELS_X  FINDTABLE_X  DETAILS_X
  chapter   CANDID
  counts    N_FINDINGS  N_CRITICAL  N_HIGH  N_MEDIUM  N_LOW
            N_BEFORE  N_AFTER  N_GATE_FINDINGS
            N_NONGATE_CRITICAL  N_BEFORE_SIMPLE  N_BEFORE_COMPLEX
            N_GATES_AT_BAR  N_BELOW_L3
            N_X  N_X_CRITICAL  N_X_HIGH  N_X_MEDIUM  N_X_LOW  AVG_X
            N_ASSUMPTIONS  N_DEPENDENCIES  N_DEPS_CRITICAL
            N_CORRECTIONS  N_CORRECTIONS_WITHDRAWN
  the bar   GATE_BAR  N_GATES  N_DIMENSIONS
  gate      N_GATE_PASS  N_GATE_FAIL_CONFIRMED  N_GATE_NOT_DEMONSTRATED
  states    N_GATE_CNA  N_GATE_NA

Never type a number this list can compute for you. That is the whole point of
the instrument: the report cannot contradict the run record.

GATE_BAR rather than a typed "L4". The bar is L4 by default and the engagement
profile can move it -- an observing or advising system is held to L3, a
high-consequence one is held up, never below L3. A report with "level 4" typed
into it is a report that will be wrong on the first engagement where that
happens, and wrong in the sentence executives read first.

The five gate-state counts are not five ways of saying "failed". N_GATE_PASS
and N_GATE_FAIL_CONFIRMED are claims about the solution. N_GATE_NOT_DEMONSTRATED
and N_GATE_CNA are claims about the assessment -- the control may well be
present and working, and what is established is that it was not shown. Both
block go-live; only the first two are failures. Write them that way: "could not
confirm", never "fails". engine/verify.py reads the note and recommendation on
every gate in one of those states and fails the build on the language of
failure, so this is enforced rather than hoped for.
-->

**Client:** Client Name

**Subject:** the system under review

**Version:** 0.1 Draft  ·  **Date:** DD Month YYYY

Prepared by Your Firm  ·  Commercial in Confidence

---

> **What is still open in this draft, and why.** State plainly what is not yet
> filled in and who owns each piece. Split it: what the assessor still has to
> complete, what the client still has to decide, and anything deliberately left
> blank because the blank is itself a finding.

---

## Document control

### Revision history

| Version | Author | Date | Notes |
| --- | --- | --- | --- |
| 0.1 | Author | DD/MM/YYYY | Draft for internal review |

### Review team and gate sign-off

Who performed the review, and how the work was divided.

| # | Name | Date | Clusters reviewed | Gate sign-off |
| --- | --- | --- | --- | --- |
| 1 | Name | DD/MM/YYYY | All four | Outstanding |

State the second-reviewer rule and how many of the {{N_GATE_FINDINGS}} findings
on gating dimensions have sign-off outstanding.

### Contributors

| Name | Credential | Role |
| --- | --- | --- |
| Name | To be confirmed | Lead reviewer and author |

### Distribution

| Name | Organisation | Role |
| --- | --- | --- |
| Name | Your Firm | Lead reviewer and author |

---

# Executive Summary

Two or three paragraphs a board member can read on their own. What was
assessed, against what, and what the answer is. No jargon, no forward
references.

**Headline position.** {{N_GATES_AT_BAR}} of the {{N_GATES}} gating dimensions
are at {{GATE_BAR}}, the level this engagement's profile requires of them.
{{N_BELOW_L3}} dimensions sit below level 3. {{N_FINDINGS}} findings were
raised across the four clusters, of which {{N_CRITICAL}} are Critical and
{{N_HIGH}} are High.

**What the gates that are not at the bar actually mean.** Of the gates below
it, {{N_GATE_FAIL_CONFIRMED}} were examined and found deficient;
{{N_GATE_NOT_DEMONSTRATED}} were not evidenced to the grade the level requires,
which is a statement about what was shown rather than about the control, and
{{N_GATE_CNA}} could not be assessed at all. Say which is which here, in
sentences, and do not merge them: all of them block go-live, and only the first
group is a finding against the solution.

State the confidence position: what access was granted, what was not, and
therefore that the assessment rests on {{N_ASSUMPTIONS}} named assumptions and
is blocked on {{N_DEPENDENCIES}} dependencies, {{N_DEPS_CRITICAL}} of them
Critical. Say that {{N_CORRECTIONS}} claims made during the engagement were
changed by later measurement and {{N_CORRECTIONS_WITHDRAWN}} were withdrawn or
refuted outright.

Then the reading of the pattern: which cluster is the bottleneck, at an average
of {{AVG_DELIVERY}}, and why the {{N_CRITICAL}} Critical findings are not
{{N_CRITICAL}} independent problems.

Close on the shape of the remaining work: {{N_BEFORE}} items before go-live -
the {{N_GATE_FINDINGS}} findings on gating dimensions plus the
{{N_NONGATE_CRITICAL}} Criticals outside them - of which {{N_BEFORE_SIMPLE}}
are contained changes and {{N_BEFORE_COMPLEX}} are not. The remaining
{{N_AFTER}} items form the next engagement backlog.

{{CANDID}}

---

# Action Plan

How to read the two tables, and the rule that splits them: everything on a
gating dimension plus every Critical goes before go-live, the rest is the next
engagement.

## Before go-live

One paragraph on the sort order and what it means for sequencing.

{{ACTIONS_BEFORE}}

Note anything about the ordering a reader would otherwise misread - for example
why the last {{N_NONGATE_CRITICAL}} rows sit at the bottom despite their
severity.

## Next engagement

{{ACTIONS_NEXT}}

## Accepted risk

Anything the client has consciously accepted, and on whose authority. If
nothing has been formally accepted, say so - an empty section here is a
finding, not an omission.

---

# Scope and Access

What was in scope, what was out, and on whose instruction.

## Version under review

The exact artefact set, with a pin: a commit, a tag, or an export timestamp.
Say which, and say if there was no version-control system to pin against.

## Access granted

## Supplied by the client

## Standards and obligations referenced

## Limitations

Everything that would change a finding if it were not true. Independence first
if the assessor built the solution. Then access, then evidence type. Say how
many of the {{N_FINDINGS}} findings each limitation touches, and whether any
changed a dimension level.

## Assumptions

Why an artefact-only assessment rests on assumptions and why naming them is the
only honest way to report one. The {{N_ASSUMPTIONS}} assumptions below each
carry a way to close them.

{{ASSUMPTIONS}}

## Dependencies

{{N_DEPENDENCIES}} dependencies stand between this assessment and a complete
one, of which {{N_DEPS_CRITICAL}} are Critical. Each is listed with the party
who can supply it.

{{DEPENDENCIES}}

## Corrections to this assessment

{{N_CORRECTIONS}} claims made during this engagement were changed by later
measurement, {{N_CORRECTIONS_WITHDRAWN}} of them withdrawn or refuted outright.
Publishing them is deliberate.

{{CORRECTIONS}}

## The second assessment

OPTIONAL - delete this whole section if only one review was run. Otherwise: how
the two reviews were run, when they were merged, and what each got right and
wrong. Mirror deck_text.DIFF; do not restate it differently.

## What a second search found

OPTIONAL - delete if no vocabulary sweep was run. Otherwise: what prompted the
second search, what it found, and whether it moved any dimension level. Mirror
sweep.SWEEP.

---

# Assessment Summary

## The maturity ladder

The five levels, defined once, in the words the rest of the report uses.

## Dimension scores

One paragraph on how to read the table: the gate column, the target column and
what "Assessed" versus "Advisory" means.

{{DIMENSION_SCORES}}

---

# Findings and Recommendations

How a finding is structured and what each field means.

## 1. Foundation

### 1.1. Summary

What this cluster covers, in one paragraph.

{{LEVELS_FOUNDATION}}

Of the {{N_FOUNDATION}} findings in this cluster, {{N_FOUNDATION_CRITICAL}} are
Critical and {{N_FOUNDATION_HIGH}} are High. The cluster average is
{{AVG_FOUNDATION}}. Name the bottleneck dimension and say what it caps.

The table below highlights the severity and complexity of each finding.

{{FINDTABLE_FOUNDATION}}

### 1.2. Finding Details

{{DETAILS_FOUNDATION}}

### 1.3. Sessions

What was discussed with the delivery team on this cluster, or that no sessions
were held and why.

## 2. Governance

### 2.1. Summary

What this cluster covers, in one paragraph.

{{LEVELS_GOVERNANCE}}

Of the {{N_GOVERNANCE}} findings in this cluster,
{{N_GOVERNANCE_CRITICAL}} are Critical and {{N_GOVERNANCE_HIGH}} are High. The
cluster average is {{AVG_GOVERNANCE}}. Name the bottleneck dimension and say
what it caps.

The table below highlights the severity and complexity of each finding.

{{FINDTABLE_GOVERNANCE}}

### 2.2. Finding Details

{{DETAILS_GOVERNANCE}}

### 2.3. Sessions

What was discussed with the delivery team on this cluster, or that no sessions
were held and why.

## 3. Delivery

### 3.1. Summary

What this cluster covers, in one paragraph.

{{LEVELS_DELIVERY}}

Of the {{N_DELIVERY}} findings in this cluster, {{N_DELIVERY_CRITICAL}} are
Critical and {{N_DELIVERY_HIGH}} are High. The cluster average is
{{AVG_DELIVERY}}. Name the bottleneck dimension and say what it caps.

The table below highlights the severity and complexity of each finding.

{{FINDTABLE_DELIVERY}}

### 3.2. Finding Details

{{DETAILS_DELIVERY}}

### 3.3. Sessions

What was discussed with the delivery team on this cluster, or that no sessions
were held and why.

## 4. Outcomes and Learning

### 4.1. Summary

What this cluster covers, in one paragraph.

{{LEVELS_OUTCOMES}}

Of the {{N_OUTCOMES}} findings in this cluster, {{N_OUTCOMES_CRITICAL}} are
Critical and {{N_OUTCOMES_HIGH}} are High. The cluster average is
{{AVG_OUTCOMES}}. Name the bottleneck dimension and say what it caps.

### Governance metrics baseline

The five measures that make re-assessment possible, with what each counts, its
baseline today, its target, and whether it is emittable at all.

| Metric | What it counts | Baseline | Target | Status |
| --- | --- | --- | --- | --- |
| Output volume | Total outputs delivered per period | | | |
| Error rate | Outputs failing the quality bar or needing correction | | | |
| Exception rate | Escalation triggers fired as a share of outputs | | | |
| Override rate | Human corrections or reversals as a share of outputs | | | |
| Business outcome | The single metric named in Purpose & Value | | | |

The table below highlights the severity and complexity of each finding.

{{FINDTABLE_OUTCOMES}}

### 4.2. Finding Details

{{DETAILS_OUTCOMES}}

### 4.3. Sessions

What was discussed with the delivery team on this cluster, or that no sessions
were held and why.

## 5. Delivery Practice Review

### 5.1. Summary

OPTIONAL. Findings about the delivery factory rather than the solution -
platform warnings, code quality, project hygiene. These are deliberately NOT
counted in the {{N_FINDINGS}} findings of this report; say so explicitly
wherever a number appears here, or a reader will add them up.

### 5.2. Finding Details

### 5.3. Sessions

---

# Appendix — Self-Assessment and Definitions

## The production readiness verdict

The verdict, stated once, and what it is measured against. This must not
contradict deck_text.VERDICT.

## Severity

Critical, High, Medium and Low, each defined by consequence rather than by
adjective.

## Complexity

Low, Medium, High and Very High, each defined by what has to change and who
has to agree.

## Status

All {{N_FINDINGS}} findings in this report are Open unless stated otherwise.
Define each status value used.

## The eight gating dimensions

Which eight, and why a gate is different from a low score.

## Glossary
