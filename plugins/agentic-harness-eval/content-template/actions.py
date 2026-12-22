"""One short imperative per finding, for the action plan.

The key is the integer finding id from the run record. The value is the
instruction as it appears in the Action column of both action tables and on the
deck's action slides: an imperative sentence, no full stop, no severity, no
owner, no restatement of the finding.

  Bad   "There is no version control on the prompts."
  Good  "Put prompts, rules and thresholds under version control with an
         approval record per change"

The engine fails closed on a gap. engine/gen_report.py checks this dict against
the run record at import time and raises SystemExit naming the finding if one is
missing, so an unwritten action stops the build rather than shipping an empty
table cell. Keep that guard: an action plan with holes in it is worse than no
build.

The entries below correspond to the eight placeholder findings in this pack's
run.json, which exist so a clean checkout builds. Delete both together when the
first real finding lands -- a placeholder that survives into an engagement is
worse than an empty table, because it reads as a judgement nobody made.
"""

ACTION = {
    1: "PLACEHOLDER. Replace with one imperative sentence naming the change",
    2: "PLACEHOLDER. Replace with one imperative sentence naming the change",
    3: "PLACEHOLDER. Replace with one imperative sentence naming the change",
    4: "PLACEHOLDER. Replace with one imperative sentence naming the change",
    5: "PLACEHOLDER. Replace with one imperative sentence naming the change",
    6: "PLACEHOLDER. Replace with one imperative sentence naming the change",
    7: "PLACEHOLDER. Replace with one imperative sentence naming the change",
    8: "PLACEHOLDER. Replace with one imperative sentence naming the change",
}

# Which discipline does the work. One per finding, full coverage enforced at
# import in the same way ACTION is. This is the field that turns a ranked list
# into a plannable backlog: severity says what matters, this says who is free
# to do it, and those are two different conversations.
#
# Valid values - a contract with DISCIPLINE_LABEL in engine/gen_deck.py:
#
#   "Application" application development: data model, server logic, screens,
#                 CRUD, write-boundary validation, role checks in code
#   "Agent"       prompt and agent engineering: prompt text and versioning,
#                 context assembly and fencing, inter-agent contracts, tool
#                 registries, memory design
#   "Platform"    platform configuration: secret store, guardrail toggles,
#                 environment separation, egress allowlists, non-human
#                 identities, promotion gates
#   "Model"       model selection, version pinning, provider switching,
#                 per-model cost configuration
#   "Governance"  produces a DOCUMENT, a DECISION or a ROLE rather than a code
#                 change: threat models, impact assessments, named owners,
#                 agreed quality bars, retention policy, contract variations
#   "Testing"     test assets: golden sets, load and soak tests, injection
#                 passes, CI automation, fixtures
#
# Tag by where the WORK is, not where the PROBLEM shows. "No owner is named"
# is Governance even though the symptom is everywhere; "validate extracted
# values at the write boundary" is Application even though a model produced the
# bad value. Where a finding is genuinely split, tag what must happen first.
#
# Expect Governance to be large, and do not spread the tags to make the split
# look balanced. A backlog that is mostly documents and decisions is a real
# and useful thing to learn early: it is resourced completely differently from
# a backlog of dev tickets, and it is the part that silently does not get done
# when it is filed among them.
DISCIPLINE = {
    1: "Platform",
    2: "Governance",
    3: "Application",
    4: "Agent",
    5: "Testing",
    6: "Governance",
    7: "Model",
    8: "Governance",
}

# The Owner column. Both tables and the deck read these, so an engagement that
# does have named owners changes them in one place. OWNER_CELL is the markdown
# table cell; OWNER_LABEL is the same text without table escaping.
OWNER_CELL = "[unassigned]"
OWNER_LABEL = "unassigned"
