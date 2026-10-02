<div align="center">

<img src="assets/hero.svg" alt="PhoenixDX Agentic Solution Health Check — 23 dimensions, 8 go-live gates, 5 maturity levels, 4 clusters. The bar is L4 on every gate, L3 as the floor everywhere else." width="100%">

<br><br>

![Claude Code](https://img.shields.io/badge/Claude_Code-plugin-D97757?style=flat-square)
![MCP](https://img.shields.io/badge/MCP-stdio_server-6E56CF?style=flat-square)
![Python](https://img.shields.io/badge/python-3.11+-3776AB?style=flat-square)
![Commands](https://img.shields.io/badge/slash_commands-3-1F883D?style=flat-square)
![Skills](https://img.shields.io/badge/skills-3-1F883D?style=flat-square)
![Gate checks](https://img.shields.io/badge/consistency_checks-113-FFCC2C?style=flat-square)
![OWASP](https://img.shields.io/badge/OWASP-ASI01–ASI10-000000?style=flat-square)

<br>

**That one question separates an agentic solution that demos well from one that can go live.**

This repo is the apparatus that asks it **23 times**, records the answer, and refuses to
let the report contradict itself.

</div>

---

## The problem it solves

You are asked whether an AI agent is safe to put in front of customers.

The honest answer is almost never "yes" or "no" — it is *"these four things are enforced,
these nine are written in a prompt and hoped for, and this one can take an action nobody
can undo or detect."* Getting to that answer takes a structure, or you end up writing
impressions.

Two failure modes this is built against:

| | Without the apparatus | With it |
|---|---|---|
| **Coverage** | You review what you notice. The subsystems nobody mentions never get looked at. | 23 fixed dimensions, scored in a fixed order, gates first. Nothing is skipped because nobody raised it. |
| **Consistency** | The executive summary says 6 Criticals, the register lists 7, the deck says 5. Somebody hand-edited one of them. | Every number is computed from one run record. A build gate fails the build rather than shipping a stale figure. |

<br>

---

## How it works — the whole thing in one picture

<img src="assets/pipeline.svg" alt="The solution feeds /harness-eval, which writes one JSON run record. /health-check-artefacts reads that record and builds the Word report and the HTML scroll story. verify.py runs 113 consistency checks and fails the build on any mismatch." width="100%">

<details>
<summary>Same pipeline as a flowchart, if you prefer it that way</summary>

<br>

```mermaid
flowchart LR
    A["<b>The solution</b><br/>repo · logs · configs<br/>identity · the team"]

    subgraph S1["/harness-eval  —  score it"]
        direction TB
        B["<b>evaluate-agentic-maturity</b><br/>skill"]
        C["23 dimensions<br/>gates first"]
        B --> C
    end

    D[("<b>run record</b><br/>JSON<br/><i>single source of truth</i>")]

    subgraph S2["/health-check-artefacts  —  build it"]
        direction TB
        E["<b>produce-health-check-artefacts</b><br/>skill"]
        F["engine/build_all.py"]
        E --> F
    end

    G["<b>Word report</b><br/>.docx"]
    H["<b>Scroll story</b><br/>single-file .html"]
    I{{"<b>verify.py</b><br/>113 consistency checks"}}

    A --> S1
    S1 -- "MCP tools write" --> D
    D -- "MCP tools read" --> S2
    S2 --> G
    S2 --> H
    G --> I
    H --> I
    I -- "any failure" --> J["<b>build fails</b><br/>nothing ships"]

    style A fill:#F5F5F5,stroke:#353535,color:#000
    style D fill:#005EB8,stroke:#000053,color:#fff
    style G fill:#E8F1FB,stroke:#005EB8,color:#000
    style H fill:#E8F1FB,stroke:#005EB8,color:#000
    style I fill:#FFF8E1,stroke:#FFCC2C,color:#000
    style J fill:#FDE7E9,stroke:#C1121F,color:#000
```

</details>

**The one idea worth remembering:** the run record in the middle is the only place a
number exists. The Word report and the HTML deck are both *rendered* from it. Neither is
written by hand, so neither can drift from the other.

<br>

---

## The ladder — how every dimension is scored

Five levels. The same five for all 23 dimensions. The label is not the point — **the
enforcement column is the point.**

<img src="assets/ladder.svg" alt="The five-level ladder as a rising staircase: L1 absent, L2 stated, L3 human enforced, L4 system enforced — the go-live bar — and L5 self improving, which is never a target." width="100%">

| | Level | What enforces it | What it actually means |
|:--:|---|---|---|
| ░ | **L1** Absent or implicit | *Nothing* | No control. The intent may exist in someone's head. **Behaviour depends on who is on shift.** |
| ▒ | **L2** Stated | *A rule, which is a hope* | Written into a prompt, a spec or a wiki. Nothing enforces it and compliance is unverified. |
| ▓ | **L3** Human enforced | *Human gate* | A named person checks it every run or on a defined sample, and the check is recorded. It works, and **it scales at the rate that person scales.** |
| █ | **L4** System enforced | **Technical gate — the bar** | Enforced by architecture, in code or config, **outside the model**. It fails closed, it is tested, and evidence is produced automatically. |
| ▚ | **L5** Self improving | *Directional only* | The system detects its own drift and remediates. **Never a target** — the model's authors reserve it as a direction. |

> ### The bar
> **L4 on every gate. L3 as the floor everywhere else.**
>
> The gap that matters is **L2 → L4**. L2 is a sentence in a prompt. L4 is a system that
> cannot do the wrong thing. Most solutions that present as mature are sitting at L2 with
> good documentation.

<br>

---

## The four clusters — and why you must never average them

<img src="assets/clusters.svg" alt="Foundation, Governance, Delivery and Outcomes as a left-to-right causal chain. An illustrative solution scores 4, 1, 4, 3 — Governance at level 1 is flagged as the bottleneck that caps the value of everything downstream." width="100%">

The clusters are a **causal chain**, not four independent scores.

> **A weak cluster caps the value of a strong one.** World-class Delivery on top of absent
> Governance is not a good solution with one problem — it is a fast way to do the wrong
> thing. So the weaker cluster is the bottleneck, and clusters are always **reported
> separately**. Averaging a weak cluster into a strong one to make a total look better
> destroys the only useful signal the assessment produces: *which dimension is the
> bottleneck.*

<br>

---

## The board — all 23 dimensions

<img src="assets/board.svg" alt="All 23 dimensions laid out in four cluster columns — Foundation 4, Governance 5, Delivery 9, Outcomes and Learning 5 — with the 8 go-live gates outlined and dotted." width="100%">

<details>
<summary>The same board as text, if you want to copy a dimension name</summary>

<br>

**● = go-live gate** (must reach L4) · ○ = scored, floor is L3

<table>
<tr><td valign="top" width="50%">

### ![Foundation](https://img.shields.io/badge/FOUNDATION-Inputs-005EB8?style=flat-square)

| # | Dimension | |
|:--:|---|:--:|
| 1 | Purpose & Value | ○ |
| 2 | Context Engineering | ○ |
| 3 | Memory & State | ○ |
| 4 | Team/Ownership & Accountability | ○ |

### ![Governance](https://img.shields.io/badge/GOVERNANCE-Constraints-000053?style=flat-square)

| # | Dimension | |
|:--:|---|:--:|
| 5 | Security & Trust | ○ |
| **6** | **Identity/Access & Secrets** | **●** |
| 7 | Architectural Governance & Business Rules | ○ |
| **8** | **Boundary Enforcement & Escalation** | **●** |
| **9** | **Data Governance/Privacy & Compliance** | **●** |

</td><td valign="top" width="50%">

### ![Delivery](https://img.shields.io/badge/DELIVERY-Execution-418FED?style=flat-square)

| # | Dimension | |
|:--:|---|:--:|
| 10 | Human-Agent Interaction | ○ |
| 11 | Workflow & Process | ○ |
| **12** | **Tools/Integration Contracts & AIBOM** | **●** |
| **13** | **Inter-Agent Communication & Delegation** | **●** |
| **14** | **Execution Sandboxing & Blast Radius** | **●** |
| 15 | Model Selection & Switching | ○ |
| 16 | Reliability & Operations | ○ |
| 17 | Performance & Scale | ○ |
| **18** | **Release/Versioning & Environments** | **●** |

### ![Outcomes](https://img.shields.io/badge/OUTCOMES-Measurement-1F883D?style=flat-square)

| # | Dimension | |
|:--:|---|:--:|
| 19 | Verification & Quality | ○ |
| **20** | **Observability & Decision Trail** | **●** |
| 21 | Knowledge & Feedback Loops | ○ |
| 22 | Drift/Metrics & Retirement | ○ |
| 23 | Cost & Unit Economics | ○ |

</td></tr>
</table>

</details>

<br>

---

## The 8 gates — where being wrong is worst

<img src="assets/gates.svg" alt="The eight gating dimensions — 6 Identity/Access and Secrets, 8 Boundary Enforcement, 9 Data Governance, 12 Tools and AIBOM, 13 Inter-Agent Communication, 14 Execution Sandboxing, 18 Release and Versioning, 20 Observability — each targeting L4, with their OWASP ASI mappings." width="100%">

> A gate is a dimension where failure is either **unrecoverable** (the action cannot be
> undone) or **undetectable** (it cannot be proven afterwards).
>
> The 8 gates are **not the eight most likely to be wrong.** They are the eight where being
> wrong is worst. All 8 must reach L4 before go-live **regardless of the other 15 scores.**

| # | Gate | Target | OWASP ASI |
|:--:|---|:--:|---|
| **6** | Identity/Access & Secrets | `L4` | `ASI03` |
| **8** | Boundary Enforcement & Escalation | `L4` | `ASI01` `ASI09` |
| **9** | Data Governance/Privacy & Compliance | `L4` | — |
| **12** | Tools/Integration Contracts & AIBOM | `L4` | `ASI02` `ASI04` |
| **13** | Inter-Agent Communication & Delegation | `L4` | `ASI07` |
| **14** | Execution Sandboxing & Blast Radius | `L4` | `ASI05` `ASI08` |
| **18** | Release/Versioning & Environments | `L4` | `ASI04` |
| **20** | Observability & Decision Trail | `L4` | `ASI10` |

<br>

---

## The verdict — five forms, and it is never a number

<img src="assets/verdict.svg" alt="The five fixed verdict forms — Incomplete not assessable, Ready, Ready with conditions, Not ready remediable, Not ready rebuild — each with the exact condition that produces it." width="100%">

<details>
<summary>How the five forms are reached — the decision path</summary>

<br>

```mermaid
flowchart TD
    START(["23 dimensions scored"]) --> Q0{"Is any <b>gate</b><br/>Not assessed?"}

    Q0 -- Yes --> V0["<b>INCOMPLETE — NOT ASSESSABLE</b><br/><i>a finding against the engagement</i>"]
    Q0 -- No --> Q1{"All 8 gates<br/>at L4?"}

    Q1 -- No --> Q4{"Can the gap be<br/>scoped and estimated?"}
    Q1 -- Yes --> Q2{"Every dimension<br/>at L3 or above?"}

    Q2 -- No --> Q4
    Q2 -- Yes --> Q3{"Any Critical or<br/>High findings open?"}

    Q3 -- "None" --> V1["<b>READY</b>"]
    Q3 -- "High, each with<br/>an owner and a date" --> V2["<b>READY WITH CONDITIONS</b>"]

    Q4 -- Yes --> V3["<b>NOT READY — REMEDIABLE</b><br/><i>scoped for the next engagement</i>"]
    Q4 -- "No — same failure persists,<br/>or L4 is unreachable<br/>without rework" --> V4["<b>NOT READY — REBUILD</b>"]

    style V1 fill:#1F883D,stroke:#0B4D1F,color:#fff
    style V2 fill:#FFCC2C,stroke:#8A6D00,color:#000
    style V3 fill:#E8710A,stroke:#7A3B00,color:#fff
    style V4 fill:#C1121F,stroke:#5C0009,color:#fff
    style V0 fill:#6E7781,stroke:#30363D,color:#fff
    style START fill:#F5F5F5,stroke:#353535,color:#000
```

</details>

> **The verdict is not a score, and the 23 dimensions are never averaged into one number.**
> Averaging destroys the only useful signal the assessment produces — which dimension is
> the bottleneck. Mixed maturity across dimensions is the **norm**, not a failure. The
> verdict is stated **once**, in the executive summary, in one of the five fixed forms, and
> never restated in softer terms elsewhere.

> ### Why the fifth form exists
> **Incomplete — not assessable** is tested *first*, before any of the other four. If the
> evidence for a gating dimension never arrived, the honest output is not
> *Not ready* — that reads as a judgement on the solution, and it is a judgement on the
> engagement. Without this form the instrument's own arithmetic converts an unanswered
> question into a failed control, which is the exact dishonesty the three assessment modes
> exist to prevent.

<br>

---

## Findings — severity, and the test that settles arguments

<img src="assets/severity.svg" alt="The four severity bands with their definitions and timelines: Critical before go-live without exception, High as quickly as possible, Medium when capacity is available, Low backlog." width="100%">

> ### The anchor test
> ## *"Can the action be undone, and would anyone find out?"*
> **Everything else is argument.**

The complexity band is what lets the action plan be sequenced by **effort** as well as by
risk — so a Critical that is a one-line config change is not queued behind a Medium that
needs architectural rework.

<br>

### Three modes — and why a missing answer is never a low score

```mermaid
flowchart LR
    A["<b>Assessed</b><br/>The solution exists and<br/>can be examined.<br/><i>→ level + findings</i>"]
    B["<b>Advisory</b><br/>Nothing built yet, or it turns<br/>on a decision not yet made.<br/><i>→ options, no findings table</i>"]
    C["<b>Not assessed</b><br/>Evidence never arrived.<br/><i>→ a finding against the<br/>engagement, not the solution</i>"]

    style A fill:#E3F5E8,stroke:#1F883D,color:#000
    style B fill:#E8F1FB,stroke:#005EB8,color:#000
    style C fill:#F5F5F5,stroke:#6E7781,color:#000
```

> **A low score on absent evidence is a finding against the engagement, not the solution.**
> This is the discipline that keeps the assessment honest: if access was refused or late,
> the dependent dimensions are marked *Not assessed* and said out loud — never quietly
> scored L1 to fill the cell.

<br>

---

## Install

Two routes. Pick the one that matches how you run Claude. **The archives are named for the
route, not for who they are for** — both client-facing archives hold the same files, and only
the shape differs.

| If you run Claude in | Use |
|---|---|
| the **desktop app** | `agentic-harness-eval-desktop-upload.zip` |
| a **terminal** | `agentic-harness-eval-terminal-install.zip` |

### Desktop app — upload the archive

**Settings** → **Plugins** → **Upload local plugin** → choose
**`agentic-harness-eval-desktop-upload.zip`**. No terminal, nothing to configure, nothing to
type.

> [!IMPORTANT]
> **Only that archive can be uploaded.** It is a *plugin* archive — `.claude-plugin/plugin.json`
> sits at its root, which is the one thing the uploader looks for. The other two are
> *marketplace* archives, where the same manifest is four directories down and therefore
> invisible to it. Uploading one fails with `No manifest found in directory. Expected
> .claude-plugin/marketplace.json or .claude-plugin/plugin.json`, which names the symptom and
> not the cause, so it reads as though the plugin is broken when the wrong file was simply
> chosen.

### Terminal — one line

In an ordinary terminal — **not** inside a Claude Code session — paste this one line:

```
claude plugin marketplace add Phoenix-DX/agentic-harness-eval && claude plugin install agentic-harness-eval@phoenixdx-agentic-plugins
```

Then start `claude`. The three commands are there.

> [!IMPORTANT]
> **Run it from the terminal, not from inside Claude Code.** The slash form,
> `/plugin marketplace add`, opens a dialog when it is given no argument — and a second line
> pasted behind it is read as the answer to that dialog, which then fails with a confusing
> message about GitHub shorthand. The terminal form takes its argument inline and cannot
> prompt. If you are already in a session, run the two `/plugin …` commands **one at a
> time**, waiting for the first to finish.

> [!NOTE]
> **MCP servers attach only at session start**, so the tools are not live in a session that
> was already open. Start Claude Code after installing and run `/mcp` to confirm
> `agentic-harness-eval` is listed. The commands detect this and say so plainly rather than
> failing with a confusing symptom.

Requires [`uv`](https://docs.astral.sh/uv/) on the machine running Claude Code. The MCP
server runs via `uv run --with mcp …` — no manual `pip install`, and no system Python.
Install `uv` with its **official installer** rather than dropping the binary in a folder: the
installer is what puts it on the account's `PATH`, which is how the desktop app finds it when
it is launched from the Start menu or Dock instead of from a shell.

If you installed from a local folder (`./` rather than a GitHub repo), **that folder is the
plugin**: Claude Code runs the server out of it rather than from a copy. Put it somewhere it
can stay. `claude mcp list` shows the exact path it resolved, and whether it connected.

<details>
<summary><b>Claude desktop app</b> — the detail behind the upload</summary>

<br>

The desktop app and the CLI **share one plugin store** — `~/.claude/plugins/` and the
`enabledPlugins` block in `~/.claude/settings.json`. Either route above fills the same store,
so it does not matter which one you used; a plugin installed from a terminal shows up in the
app, and one uploaded in the app is available to the CLI.

After uploading or installing:

1. Restart the app, or run `/reload-plugins` in an open session. The MCP server attaches at
   session start, so a session that was already running will not have the tools.
2. Open the folder you want to work in. The app runs Claude Code only in folders you have
   trusted, so expect a trust prompt the first time.
3. Type `/` and the three commands are in the menu. **Settings** → **Plugins** shows the
   plugin as enabled.

**Add plugin** (as distinct from **Upload local plugin**) only browses marketplaces that are
already configured, which is why the upload route exists for a plugin handed to you as a file.

The app is launched from the Start menu or Dock, not from a shell, so it sees the account's
`PATH` rather than a shell profile. `uv` installed by its official installer is on that
`PATH`; `uv` copied into a folder by hand is usually not, and the symptom is a plugin that
installs cleanly and exposes no tools.

</details>

<br>

## Use — three commands

```
/design-my-pipeline  a refund agent for our billing team   →  design it, before it exists
/harness-eval  Acme Claims Agent  v2.3                     →  score it, once it does
/health-check-artefacts  acme-claims-2026                  →  build the deliverables
```

The last two are one job in two halves and run in that order. The first is the same canvas
asked in the future tense, and closes the loop: **what the spec said it would be, measured
against what got built.**

<br>

<img src="assets/session.svg" alt="A replayed /harness-eval session: the tool starts a run, pulls the canvas live, asks dimension 12 whether the agent can take an action nobody can undo, hears that the control is a line in the prompt, scores it L2, records a Critical gate finding, and returns the verdict Not ready - remediable." width="100%">

<br>

That is the whole shape of it. **An answer that sounds like a control — "there is a line in
the prompt telling it to confirm" — is L2, not L4,** and on a gate dimension that is a
Critical. No total, no score out of ten, no averaging it away against the fifteen things
that are fine.

<br>

<table>
<tr><th colspan="2">

`/design-my-pipeline` — **before it exists**

</th></tr>
<tr><td colspan="2" valign="top">

**Designs. Writes `PIPELINE-SPEC.md` and `PIPELINE.html`.**

A guided walkthrough ending in a build brief a **fresh** Claude Code session can build from —
purpose, outcomes, orchestration, decision rights, tools and MCP servers, knowledge,
**agent architecture, every `SKILL.md` to be written, and the token budget**.

| | |
|---|---|
| **Not a questionnaire** | Your profile — does it act, how far does it run, what does it cost when it is wrong — drives an **emphasis map**: which of the 23 dimensions get real questions, which get one, which get asked only whether they apply at all. No two walkthroughs are the same. |
| **Popups, not free text** | Questions with a knowable answer set arrive as options **with the consequence written beside each one**, drawn against an ASCII figure of the design so far. The vocabulary is fixed by the reference data, and mapping prose back onto it is where a design silently becomes a different design. |
| **The bar is not retyped** | Section 3 and section 13 are derived from the canvas by the same `target_level` function `/harness-eval` uses. The design and the later assessment **cannot disagree about what L4 means.** |
| **Gaps stay visible** | Anything you did not decide becomes an **open decision carrying your name**, not a default carrying ours. `export_spec` reports `complete: false`, the spec prints a banner naming each gap, and the HTML draws every unfilled section as a **hole with a red dashed border**. |

</td></tr>
</table>

<br>

<table>
<tr><th width="50%">

`/harness-eval`

</th><th width="50%">

`/health-check-artefacts`

</th></tr>
<tr><td valign="top">

**Scores. Writes the run record.**

Starts a run — or **resumes** one for the same solution and version, so an assessment can
span days without losing a thing.

Pulls the canvas live via `list_canvas` and holds its exact text as the reference.
**It never scores from memory of the canvas.**

Scores the **8 gates first**, then the remaining 15. Records a finding for every dimension
below target. Ends with the gate scorecard, cluster averages reported separately, and a
suggested verdict.

</td><td valign="top">

**Scores nothing. Reads the run record.**

Finds the finished run, sanity-checks it out loud — dimensions scored, findings, gates at
target, anything *Not assessed* — **before** building.

Runs the engine in a fixed order: report markdown → Word → HTML → **verify**.

If the gate fails, it **fixes the cause, never the check.** Silently loosening the gate is
the one failure mode the whole design exists to prevent.

</td></tr>
</table>

<br>

---

## What comes out

### From the design half

<table>
<tr><td valign="top" width="50%">

### ![md](https://img.shields.io/badge/Markdown-build_brief-000000?style=for-the-badge) The spec

`PIPELINE-SPEC.md` — written for a machine. The reader is a **fresh Claude session that did
not see the conversation**: it cannot ask a follow-up and will quietly invent anything the
page leaves out. That single fact decides the whole format.

- Every section states its **own purpose**, because the builder cannot ask why it is there
- Decisions are **quoted as you made them**, never summarised — a paraphrase of a decision
  is a second version of it
- **Start here** carries the literal first message to paste into that session. Not advice
  about what to say: advice gets paraphrased, a block gets pasted
- Section 14 names, by hand, **what nobody has decided yet**

</td><td valign="top" width="50%">

### ![html](https://img.shields.io/badge/HTML-pipeline_walkthrough-7B4FE0?style=for-the-badge) The walkthrough

`PIPELINE.html` — the same record, for a person. One self-contained file, no network.

- The **autonomy ladder** with your marker on it, and the bar it sets
- The **blast-radius grid** — agency scope against consequence tier, because neither one
  alone is the blast radius
- The **six capability switches**, drawn on *and* off, since "no personal data" is a design
  decision and not a gap
- The acceptance criteria by cluster, and every unfilled section as a **hole**

</td></tr>
</table>

<br>

### From the assessment half

<table>
<tr><td valign="top" width="50%">

### ![docx](https://img.shields.io/badge/Word-.docx-2B579A?style=for-the-badge) The report

Poured into the PhoenixDX template. Contains:

- The **verdict**, stated once, with its basis
- The **scoreboard** — 23 dimensions: current level, target, gate status, mode
- The **register** — findings by cluster: severity, complexity, gate flag, status, owner
- The **action plan** — pre-go-live gate items, next-engagement backlog, accepted risk with named acceptors and review dates
- A **self-assessment appendix**, so the client can re-score between engagements without us — the delta at re-assessment is the real measure

</td><td valign="top" width="50%">

### ![html](https://img.shields.io/badge/HTML-scroll_story-E34F26?style=for-the-badge) The deck

A **single file**. One `.html` you can email, and it opens.

- **Zero third-party imports** — pure Python standard library to build
- **No CDN, no web fonts, no external images.** Every asset is embedded
- Opens from `file://` with **no network**
- Charts, radar, filterable findings, the ladder worked through three levels

Because a client's security team should never have to whitelist anything to read your
report.

</td></tr>
</table>

<br>

### What they actually look like

Everything above is a description. These are the real files, built by the commands in this
repo from the content pack that ships with it — no mock-ups, nothing hand-drawn.

<table>
<tr><td width="50%">

<img src="assets/screens/deck-gates.webp" alt="The eight gates frame of the assessment deck: a 4 of 8 headline above eight tiles, each naming a gate dimension with its measured level against the required L4, failures carrying a red bar and passes a green one." width="100%">

**The deck — the eight gates.** The frame the whole assessment turns on. Four of eight passing
is the headline, and each tile carries the measured level *against the bar* rather than on its
own, because a level with no bar beside it cannot be read as pass or fail.

</td><td width="50%">

<img src="assets/screens/deck-cover.webp" alt="The assessment deck cover: the title Agentic Solution Health Check over the solution name, with four counters beneath reading 23 dimensions, 4 clusters, 8 go-live gates and 8 findings raised." width="100%">

**The deck — the cover.** The counters are read from the run record, so the number of findings
on the cover and the number in the register cannot disagree. `verify.py` fails the build if
they do.

</td></tr>
<tr><td width="50%">

<img src="assets/screens/pipeline-ladder.webp" alt="The pipeline walkthrough's autonomy ladder: four cards from Observes to Acts autonomously, with a YOU ARE HERE marker above the chosen Acts with approval card." width="100%">

**The walkthrough — the autonomy ladder.** One answer sets the bar on all 8 gates and decides
which of the 23 dimensions are load-bearing. It is drawn with the marker on it because this is
the decision people most often make by accident.

</td><td width="50%">

<img src="assets/screens/pipeline-blast.webp" alt="The pipeline walkthrough's blast radius grid: agency scope along the x axis against consequence tier on the y, with the design's position ringed in one cell." width="100%">

**The walkthrough — the blast radius.** Two axes rather than one: how far it runs alone,
against what being wrong costs. Neither alone is the blast radius — a single wrong number in a
report is not a crisis, and the same error running unattended for a week is.

</td></tr>
</table>

<br>

---

## How it is built

```mermaid
flowchart TB
    subgraph P["agentic-harness-eval  ·  one plugin, one install"]
        direction TB

        subgraph CMD["commands/"]
            C0["/design-my-pipeline"]
            C1["/harness-eval"]
            C2["/health-check-artefacts"]
        end

        subgraph SK["skills/"]
            S0["<b>design-agentic-pipeline</b><br/>the bar in the future tense<br/>→ PIPELINE-SPEC.md"]
            S1["<b>evaluate-agentic-maturity</b><br/>canvas · ladder · workflow<br/>+ depth probes"]
            S2["<b>produce-health-check-artefacts</b><br/>the method, not just mechanics"]
        end

        subgraph SRV["server/  —  MCP, stdio"]
            M1["canvas.json<br/><i>23 dims · 8 gates</i>"]
            M2["server.py<br/><i>16 tools</i>"]
        end

        subgraph ENG["engine/  —  the generator"]
            E0["designspec.py + gen_spec.py<br/><i>the spec</i>"]
            E1["build_all.py<br/><i>enforces build order</i>"]
            E2["verify.py<br/><i>the gate</i>"]
        end

        CT["content-template/<br/><i>per-engagement pack</i>"]

        C0 --> S0
        C1 --> S1
        C2 --> S2
        S0 <--> M2
        S1 <--> M2
        M2 --- M1
        M2 --> E0
        S2 --> E1
        E1 --> E2
        CT -.-> E1
    end

    style M1 fill:#005EB8,stroke:#000053,color:#fff
    style E2 fill:#FFF8E1,stroke:#FFCC2C,stroke-width:3px,color:#000
    style S0 fill:#E8F1FB,stroke:#005EB8,color:#000
    style S1 fill:#E8F1FB,stroke:#005EB8,color:#000
    style S2 fill:#E8F1FB,stroke:#005EB8,color:#000
```

<details>
<summary><b>Why three skills rather than one?</b> — the most common question about this repo</summary>

<br>

Scoring a solution and building its report look like one job, so the natural instinct is one
skill. They are separate, deliberately — and designing a solution that does not exist yet is
separate again:

|  | `design-agentic-pipeline` | `evaluate-agentic-maturity` | `produce-health-check-artefacts` |
|---|---|---|---|
| **When** | Before anything is built | Over many sessions, against the live solution | Once, at the end |
| **Direction** | **Writes** a design record | **Writes** the run record | **Reads** it |
| **Touches** | The canvas, live research | MCP tools, the canvas | Python, the filesystem |
| **Rerun cost** | Cheap — re-export the spec | Expensive — it is the assessment | Cheap — rebuild ten times while fixing a layout gate |

Claude Code loads a skill's **entire** `SKILL.md` the moment it triggers. Merged, that is
1,364 lines, so every scoring turn would carry build mechanics it cannot use yet, every
rebuild would drag along a canvas it no longer needs, and a design session would carry both.

**Three skills. One plugin. One install.** And they are wired to each other —
`/design-my-pipeline` ends by pointing at `/harness-eval`, `/harness-eval` hands over to
`/health-check-artefacts`, and each states where it stops. None can leave you stranded not
knowing the rest exists.

</details>

<details>
<summary><b>The MCP tools</b> — 16 tools, one fixed JSON shape</summary>

<br>

The point of putting this behind an MCP server rather than leaving it as prose: **two
different people assessing two different apps produce directly comparable output.**

**Assessing something that exists**

| Tool | Purpose |
|---|---|
| `list_canvas` | The full canvas — 23 dimensions with per-level L1–L5 text, evidence-to-request, standards crosswalk, clusters, ladder, gate flags, verdict/severity/complexity/status definitions, governance metrics, method, glossary. |
| `start_run` | Opens an evaluation run for one app and version. |
| `set_engagement_profile` | Autonomy class, agency scope, consequence tier and access tier — this is what sets the target level on every dimension. |
| `record_score` | One dimension: level, confidence (`Confirmed`/`Plausible`/`Not assessed`), evidence, note, recommendation. |
| `record_finding` | One finding in Description/Note/Recommendation form, with severity, complexity and gate flag. `Closed` requires evidence; `Accepted Risk` requires an owner **and** a review date. |
| `list_findings` | Findings for a run, filterable by dimension or status. |
| `get_evaluation` | Every score, cluster averages, the gate scorecard, findings summary, advisory suggested verdict. |
| `export_markdown` | Renders the run as a Markdown report on disk. |
| `list_runs` | Every run recorded so far — this is what makes resume work. |

**Designing something that does not exist yet**

| Tool | Purpose |
|---|---|
| `start_design` | Opens — or resumes — a design for one pipeline. |
| `set_design_profile` | The same profile vocabulary, asked in the future tense. Returns the bar **and** the emphasis map: per dimension, how hard to go and why. |
| `record_design_decision` | One section of the spec, as prose. Refuses the two derived sections, and refuses an empty body. |
| `record_open_decision` | Something deliberately left open, with the user's name on it, rather than a default with ours. |
| `get_design` | Progress, the bar, the emphasis map, and what is still missing. |
| `export_spec` | Renders `PIPELINE-SPEC.md`, and reports `complete: false` while any required section is unfilled. |
| `list_designs` | Every design recorded so far. |

Each run is one JSON file under `${CLAUDE_PLUGIN_DATA}/runs/<run_id>.json` and each design
one under `designs/`, so both survive plugin updates. **Separate directories on purpose** —
a design is not a half-finished assessment and must never be read as one.

</details>

<details>
<summary><b>The depth probes</b> — the three subjects that sit at L2 while presenting as L4</summary>

<br>

**Memory/state**, **retrieval/RAG** and **architecture** are each spread across several
dimensions rather than owning one, so a scorer without explicit prompts tends to skip them.
The probes add **no new dimension** — findings route to the existing 23, so runs stay
comparable.

Each probe leads with **applicability**, because absent is not the same as immature: a
deliberately stateless agent removes memory poisoning as a class and can be correct at L4;
a solution with no retrieval is *Advisory*, not L1. But an intention is not credited —
stateless-by-prompt with a durable table the agent writes to is **not stateless**.

The two highest-value probes:

- **The memory write boundary.** If a model-extracted or user-supplied value can become
  durable fact without validation, that is ASI06, and it is **at least High** — because a
  poisoned entry is read back as trusted on every later run.
- **Permission-aware retrieval.** A flattened index every caller can reach is a
  confused-deputy exfiltration path, so it belongs on **d6/d9 as a gate finding**, not d2
  as context hygiene. This is the one most often missed.

</details>

<details>
<summary><b>The vocabulary sweep</b> — the method lesson that changed the reference engagement</summary>

<br>

Finding-first review is **structurally** unable to find what nobody mentioned. So after the
report is otherwise complete, you take **every concept the canvas names**, search all
modules for each term, and account for **every** hit rather than every interesting one.

On the reference engagement this returned **twelve subsystems nobody had read** — including
one the report had explicitly and wrongly said did not exist. It takes under an hour.

Same test on the document pack: open **every** file, including the ones that look like
commercial paperwork. One unopened workbook reframed half the report.

Findings it produces go into the run record **before** the build — not into the prose after
it. That is the whole discipline in one sentence.

</details>

<br>

---

## The method — nine steps

```mermaid
flowchart LR
    S1["1<br/><b>Discovery</b><br/>pin the version,<br/>agree access"] --> S2["2<br/><b>Collection</b><br/>inventory, registry,<br/>identity scopes"] --> S3["3<br/><b>Artefact review</b><br/>score against<br/>the canvas"]
    S3 --> S4["4<br/><b>Observed runs</b><br/>one normal,<br/>one failed,<br/>one exception"] --> S5["5<br/><b>Adversarial</b><br/>injection via<br/>retrieved content"] --> S6["6<br/><b>Cross-layer</b><br/>declared vs<br/>enforced"]
    S6 --> S7["7<br/><b>Cluster workshops</b><br/>with the build team,<br/>one cluster at a time"] --> S8["8<br/><b>Internal review</b><br/>second sign-off on<br/>every gate finding"] --> S9["9<br/><b>Draft and release</b><br/>joint review,<br/>re-assessment date"]

    style S5 fill:#FDE7E9,stroke:#C1121F,color:#000
    style S8 fill:#FFF8E1,stroke:#FFCC2C,color:#000
    style S9 fill:#E3F5E8,stroke:#1F883D,color:#000
```

> **The collector produces evidence, never findings.** Severity, the legitimacy of an
> exception and the verdict stay **human** — because they turn on client exposure no tool
> can see.

Time-boxed engagement? Score the **8 gates first**, then the remaining 15; one observed run
if time allows; fold the adversarial pass and per-cluster workshops into one combined
session with the app team.

<br>

### The five governance metrics

These are the instrumentation that makes **re-assessment** possible. A solution that cannot
produce them cannot be re-scored without repeating the whole engagement.

| Metric | What it counts | What a rise tells you |
|---|---|---|
| **Output volume** | Runs completed per period | Scale is increasing — context for every other metric |
| **Error rate** | Runs that failed or produced a wrong answer | Quality is degrading |
| **Exception rate** | Runs that hit a defined escalation trigger | The boundary is being tested |
| **Override rate** | Human decisions that reversed the agent's proposal | Trust in the agent's judgement is misplaced |
| **Business outcome** | The one metric named under *Purpose & Value* | Whether the solution is still worth running |

<br>

---

## Where it comes from

PhoenixDX proprietary methodology, assembled from — not invented in place of — the
following:

| Source | What it supplies |
|---|---|
| **The Harness Model** (Laskowski & Michalak) | The ladder and the 4-cluster causal-chain structure |
| **Orchestration Design Canvas** (Bornet et al.) | Control detail and the **rule-versus-constraint** test |
| **OWASP Top 10 for Agentic Applications 2026** | The adversarial dimensions, `ASI01`–`ASI10`, built from **disclosed 2025 incidents** rather than speculation |
| **PhoenixDX Factory Review** | Report and triage mechanics |
| **ISO/IEC 42001** | Auditable AI management system standard, third-party certifiable |
| **NIST AI RMF** | Govern / Map / Measure / Manage functions |
| **DTA Policy for responsible AI use in government v2.0** | Mandatory baseline for non-corporate Commonwealth entities |
| **DTA AI technical standard** + agentic addendum | Technical control expectations |
| **DTA AI Impact Assessment** | Pre-deployment impact assessment requirement |
| **Voluntary AI Safety Standard** | Australian baseline for non-government clients |

**Seven dimensions are ours**, added because they are properties of a delivered *solution*
that a team-maturity model does not reach: Memory & State · Model Selection & Switching ·
Performance & Scale · Cost & Unit Economics · Data Governance/Privacy & Compliance ·
Inter-Agent Communication & Delegation · Execution Sandboxing & Blast Radius.

**One dimension is deliberately dropped.** *Planning & Decision-Making*, the tenth Harness
Model dimension, is a property of the **delivery team**, not of the delivered solution.

<details>
<summary><b>Glossary</b></summary>

<br>

| Term | Meaning |
|---|---|
| **Gate** | A dimension where failure is unrecoverable or undetectable. Must be at L4 before go-live. |
| **Rule versus constraint** | A rule is written down. A constraint makes the wrong action **impossible**, or forces a check first. Only the second is enforcement. |
| **Blast radius** | The union of every credential, tool and API an agent can reach. The measure of what a single compromise can affect. |
| **Least agency** | Granting an agent only the minimum autonomy, tools and permissions its task requires. |
| **Non-human identity** | A dedicated machine identity issued to an agent, distinct from any human's credentials. |
| **AIBOM** | AI bill of materials — a maintained inventory of every agent, model, framework, tool and MCP server, with provenance. |
| **ASI01–ASI10** | The ten categories of the OWASP Top 10 for Agentic Applications 2026. |

</details>

<br>

---

## Repository layout

```
agentic-harness-eval/
├── .claude-plugin/marketplace.json     the marketplace manifest
├── README.md                           you are here
└── plugins/agentic-harness-eval/
    ├── .claude-plugin/plugin.json
    ├── .mcp.json                       wires the server via  uv run --with mcp
    ├── requirements.txt                python-docx — the Word half only
    │
    ├── commands/
    │   ├── design-my-pipeline.md       /design-my-pipeline
    │   ├── harness-eval.md             /harness-eval
    │   └── health-check-artefacts.md   /health-check-artefacts
    │
    ├── skills/
    │   ├── design-agentic-pipeline/         design it
    │   ├── evaluate-agentic-maturity/       score it
    │   └── produce-health-check-artefacts/  build it
    │
    ├── server/
    │   ├── canvas.json                 THE CANVAS — 23 dimensions, 8 gates
    │   └── server.py                   MCP server, stdio, 16 tools
    │
    ├── engine/
    │   ├── build_all.py                entry point, enforces build order
    │   ├── gen_report.py  build_docx.py
    │   ├── gen_deck.py    deck_theme.py  diagrams.py
    │   ├── deck_shell.py               the scroll-story shell both decks share,
    │   │                               because the JS↔DOM contract is implicit
    │   │                               and a second copy fails silently
    │   ├── verify.py                   THE GATE — 113 checks, exits non-zero
    │   ├── contract.py                 what the engine needs from a content pack
    │   ├── deck_audit.py               the visual review, carried inside the deck
    │   ├── canvas.py                   THE BAR — the one answer to "what level
    │   │                               does this dimension have to reach"
    │   ├── designspec.py               the design read of that same bar: which
    │   │                               dimensions are load-bearing for a system
    │   │                               not built yet, and its acceptance criteria
    │   ├── gen_spec.py                 renders PIPELINE-SPEC.md, and refuses to
    │   │                               call an unfinished one finished
    │   ├── gen_pipeline.py             renders PIPELINE.html from that same
    │   │                               record — a gap drawn as loudly as a
    │   │                               decision, and nothing scored
    │   ├── outcomes.py                 the five gate states and the evidence
    │   │                               grades, derived and never stored
    │   ├── refdata.py  reference/      dated reference data, every file carrying
    │   │                               as_of, source_refs and verification
    │   ├── gen_canvas_docs.py          regenerates the canvas tables in the docs
    │   └── config.py
    │
    └── content-template/               copy, rename, fill in
        ├── README.md                    what feeds what, and the fill order
        ├── run.json                     a smoke run, so a clean checkout builds
        ├── brand.py  narrative.md  actions.py
        ├── candid.py  deck_text.py  registers.py
        ├── diagram_data.py  sweep.py
        └── report_template.docx
```

Plus `tools/make_packs.py` at the repo root, which builds both distributions from
`git ls-files`. The client pack is a **named subtraction** from this tree, never a second
tree kept in step by hand — every withheld file carries its reason, an exclusion matching
nothing fails the build, and so does a link from a shared page into a file we withheld.

> [!NOTE]
> `content-*/` is gitignored, with `!content-template/` as the single exception. That is
> deliberate and structural: `content-<client>/` is exactly where a consultant puts a
> client's narrative, registers and candid prose. **The repo refuses it rather than relying
> on anyone remembering.**

<br>

## Run it locally

```bash
claude --plugin-dir ./plugins/agentic-harness-eval
```

Then `/harness-eval MyApp v2.3`.

Building artefacts by hand, outside the skill:

```bash
cp -r content-template content-myapp          # then fill in brand.py first

uv run --with python-docx python engine/build_all.py \
    --content content-myapp \
    --run runs/myapp.json \
    --out out/
```

> `python-docx` is the **only** third-party dependency, and only the Word half needs it.
> The HTML deck is pure standard library — but `build_all.py` imports the docx stage at
> module level, so run it with `--with` or the deck will not build either.

Run the gate on its own after any hand edit to an output file:

```bash
python engine/verify.py --content … --run … --out …
```

One `PASS` or `FAIL` per check, non-zero exit if anything failed.

<br>

## Update

```
/plugin marketplace update phoenixdx-agentic-plugins
```

<br>

---

<div align="center">

### The two rules the whole design exists to protect

**A number exists in exactly one place.**
Everything downstream is rendered from it, so the prose cannot contradict the table.

**When the gate fails, fix the cause — never the check.**
Silently loosening a check is the one failure mode nothing downstream can catch.

<br>

![PhoenixDX](https://img.shields.io/badge/PhoenixDX-Expert_Services-005EB8?style=for-the-badge)

</div>
