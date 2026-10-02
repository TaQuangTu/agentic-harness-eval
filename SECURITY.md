# Security

## Reporting something

Use GitHub's **Report a vulnerability** button under the repository's Security tab, which
opens a private advisory. If you reached this repo through a PhoenixDX engagement, your
usual engagement contact works too.

Please do not open a public issue for anything that would tell a reader how to extract
client material from an artefact or a distribution. Those two are the interesting attack
surface here, and they are described below so a reviewer knows what to look at.

<br>

## What this software handles

The instrument reads a client's own narrative, registers and candid prose, and renders
them into a Word report and an HTML deck. So the material flowing through it is usually
the client's unflattering internal assessment of their own systems — which is exactly the
sort of thing that must not end up in the wrong archive.

Three properties are load-bearing, and each is enforced rather than remembered:

**Client content is never tracked.** Content packs, run records, built reports and design
records are all gitignored. A commit cannot carry an engagement into the repository by
accident.

**Distributions are built from `git ls-files`, not a filesystem walk.** This is the
backstop for the rule above: even if engagement material is sitting in your working
directory, the pack build cannot see it. Please do not replace this with a directory walk
for convenience.

**The generated artefacts fetch nothing.** The HTML deck and the pipeline visualiser are
self-contained files — no scripts, fonts, images or analytics from a remote origin — so a
client's security team does not have to whitelist anything to open a document we handed
them. There is a test asserting this, and it is written to fail on actual fetch
attributes rather than on the substring `http`, because the loose version of that test
gets switched off the first time an inline SVG namespace trips it.

<br>

## What is deliberately out of scope

The plugin runs inside Claude Code with whatever permissions that session already has. It
does not add a privilege boundary and does not claim one. Treat the skills as code you are
choosing to run, and read them — they are plain markdown and plain Python, on purpose.
