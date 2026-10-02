# Contributing

This repo is an instrument. It is used to tell a client that something in their system is
not what they believe it is, so the first thing it has to survive is the same question
asked of itself. Everything below exists to keep that answer honest.

<br>

## The two rules

**A number exists in exactly one place.** Everything downstream is rendered from it. If a
count appears in prose, a table, a chart and a Word document, four copies can disagree and
three of them will be wrong for months without anyone noticing. So the count lives in one
constant and the four readers are generated.

**When the gate fails, fix the cause — never the check.** A loosened check is the only
failure mode nothing downstream can catch, because from that point on the repo reports
success. If a check fires and you believe it is wrong, say so in the pull request and
change it deliberately. Do not quietly widen the tolerance.

These are not aspirations. `engine/verify.py` enforces the first one and CI runs it on
every push.

<br>

## Before you open a pull request

Run both halves. They fail for different reasons, which is why they are two commands and
two CI jobs rather than one.

```bash
cd plugins/agentic-harness-eval

# the server, the design half, the spec generator
uv run --with "mcp>=1.2.0,<2" python server/test_server.py

# the artefact build, ending in the consistency gate
uv run --with python-docx python engine/build_all.py \
    --content content-template --out ../../out
```

The build runs against `content-template`, the stub content pack that ships with the repo.
Real engagement content is gitignored and must stay that way.

If you touched anything a client receives, also rebuild the distributions from the repo
root — the pack build re-derives them from `git ls-files` and checks the README against
what it actually emits:

```bash
uv run python tools/make_packs.py dist
```

<br>

## Things that will bite you

**Do not hand-edit generated files.** Anything under `out/` and the SVGs under `assets/`
are rendered. Editing the output instead of the generator produces a change that survives
exactly until the next build, and in the meantime the repo and the artefact disagree
without either looking wrong.

**Do not add a file to a client pack by copying it.** `tools/make_packs.py` builds the
client distribution as a *subtraction* from the tracked tree, with a named reason for
every exclusion. A second tree somebody keeps in step is how the gap map once shipped
internally while the defects it documented shipped to clients.

**An untracked file cannot reach a client, by design.** If the pack build is missing
something you just wrote, the answer is `git add`, not a change to the pack build.

**Test the check, not just the fix.** A check that has never failed is a check nobody has
tested. When you add one, break the thing it guards, watch it fire, then put the thing
back.

<br>

## Adding a check

Checks live in `engine/verify.py` and are declared with `check(description, condition,
detail)`. The description is read by a person looking at a failing build, so write it as
the claim being made — *"every relative link and image in our own markdown resolves"* —
not as the mechanism.

The total is derived, not written down. If you add one, nothing else needs updating; if
you find yourself editing a number to match, that is the first rule telling you the number
is in the wrong place.

<br>

## Commit messages

Say what changed and why it was worth changing. The repo's own history is the only record
of the reasoning behind a defensive check, and *"fix tests"* throws it away.
