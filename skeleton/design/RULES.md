# Design-phase rules

These rules answer **whether, when, where and which form**. They do **not** describe what to
think about — that is the templates, which own all section-level guidance.

> **One source of truth.** Guidance on filling in a section lives in the template and appears
> here only as a pointer.

---

## D1 · A design pass precedes the work

Every project gets a design document before implementation begins — not a plan of *steps*,
but a record of *what this must survive*.

**Why this exists:** a project can be delivered, function correctly, and still be incomplete —
because durability, detection and testing were never stated as requirements, so were never
designed for. A change that can be silently reverted with nobody noticing is **functional,
not done**.

## D2 · Two forms, chosen deliberately

| Form | For |
|---|---|
| [`TEMPLATE-SHORT.md`](TEMPLATE-SHORT.md) | Small, reversible, low-blast-radius work |
| [`TEMPLATE-LONG.md`](TEMPLATE-LONG.md) | Anything touching multiple machines, security, storage, persistence of configuration, or anything hard to undo |

**Start short if genuinely unsure.** If an answer turns out long, uncertain or uncomfortable,
**switch to long** — discovering that is the form working, not a failure of judgement.

## D3 · Templates are versioned, and so are the documents

Two independent versions: **`template-version`** (which template a document was written
against) and **`design-version`** (this document's own revision — see D9). The templates evolve as incidents teach us what was
missing, and **a document written against an older version stays valid** — it is not
retroactively wrong.

⚠ **Do not let a template freeze a bad implementation.** If a section is fighting the work
rather than improving it, that is a finding about the template. Record it and revise.

## D4 · Every section gets an answer; `N/A` carries a reason

A blank section means nobody thought about it. `N/A — <reason>` means somebody did and
decided it did not apply. **Only the second is due diligence.**

⚠ Reflexive `N/A` across the board means the form is being performed rather than used. Drop
to the short form and be honest.

## D5 · Naming and location

`docs/<project>/DESIGN.md` by default. Where a project has multiple independent threads, use
`DESIGN-<slug>.md` — **matching the postmortem's slug**, so a design thread and its
postmortem thread are visibly paired.

## D6 · The design feeds the postmortem

The design's *alternatives considered* and *chosen approach* become the postmortem's §2 and
§3 **directly**.

⚠ **This is the structural fix for the postmortem's weakest section.** Written at the end,
§2 is reconstruction — or `NOT RECORDED`. Written here, at the moment the alternatives are
actually live, it is simply inherited.

## D7 · The postmortem feeds the design template

When a postmortem's *"what would have caught this sooner"* names a consideration the design
phase should have forced, **that becomes a prompt in the template** — with a version bump.

**This is the loop that makes the practice improve rather than merely persist.**

## D8 · Retrofit only where it will be used — **mirrors `../postmortems/RULES.md` R8**

**Existing completed projects do not get design documents.** **Projects already open when you
adopt this practice do not get a back-dated one either**: a design doc exists to settle
questions *before* the work, and for work already under way that moment has passed. A design
written afterwards would be reconstruction dressed as foresight.

A project that is **reopened** or gains **follow-on work** gets one — covering either the new
work alone or the whole system, whichever the situation calls for.

Two limits, both hard:

- ⚠ **No design doc that will not be used.** A document written to satisfy a rule is
  overhead pretending to be diligence.
- ⚠ **No design doc with incomplete necessary information.** If the durability, detection or
  constraint answers cannot be established for pre-existing work, **either establish them or
  do not write the document.** A design doc with hollow sections is worse than none: it
  implies the questions were answered.

⚠ **This mirrors R8 deliberately.** The design and postmortem practices are a loop (D6/D7); two
halves with different scope rules drift until one stops feeding the other.

## D9 · Revising an agreed design

A design doc carries **`design-version`**, independent of `template-version`.

⚠ **A version bump is for a MAJOR change. A small correction is an edit.**

**Bumping on every small fix creates churn and conflicting histories — and an AI operator reading a
long revision log routinely misreads which version is current.** The version must mean something,
or it means nothing.

| The change | What to do |
|---|---|
| **A fact is wrong** — a stale figure, a misstated tool state, a dead link, a typo | **Edit in place.** No bump, no entry |
| **A finding or conclusion changes** | **Bump + a revision entry** |
| **New work** — the project is reopened or gains follow-on work | **Bump + a revision entry** |
| ⚠ **Unclear which it is** | **ASK THE OWNER.** Do not decide this one alone |

**The test: does the change alter what someone would DO after reading it?** Correcting a fact that
leaves the conclusion standing is an edit. Changing the conclusion is a revision.

**Never live with a design you now know is wrong** — but *"wrong"* means the design, not a
sentence in it.

```markdown
## Revision log
- **v2 — <date>** — <what changed> · <why> · <what it obsoletes>
```

**The point of versioning is to make changing your mind cheap.** If revising a design means
admitting v1 was wrong and rewriting around it, the pressure is to leave it standing. If it
means one version bump and one line of reasoning, the pressure disappears.

⚠ **Do not follow a known-worse path to avoid churn.** The cost of a refactor is *visible* —
links, references, renames — and the cost of a worse design is *diffuse*. That makes the
comparison feel lopsided when it is not, and it is a standing bias of an AI operator, which
will reliably prefer the change that touches fewer files.

**The judgement: leave known problems where impact is low; refactor where it matters.**

| Leave it | Refactor it |
|---|---|
| Cosmetic inconsistency, an awkward name, a stale numbering scheme | A design that will silently produce wrong behaviour |
| Anything whose only cost is tidiness | A structure that makes correctness impossible or verification impractical |
| A wart that is documented and understood | Anything where the workaround must be remembered to stay safe |

⚠ **A partial refactor is worse than none.** Half-updated references produce mixed signals
and two competing sources of truth — the exact condition this practice exists to prevent.
**Scope it before beginning, then finish it or revert it.** Do not discover the blast radius
halfway through.

---

## The lifecycle

```
DESIGN  ──►  WORK  ──►  POSTMORTEM
  ▲                          │
  └──────────────────────────┘
        D7: §6 findings become standard prompts
```

Both documents are created when a project **opens**. The design is agreed before work starts;
the postmortem accumulates entries throughout and is finalised at close.


---

## Template revision log

⚠ **Record what changed between template versions**, so a document's `template-version` resolves to
an actual difference rather than a bare number. **Mirrors the postmortem side.**

| Version | Date | What changed |
|---|---|---|
| **1.11** | 2026-12-20 | **One question** in the constraints section, after the vendor-predictions question and its 1.9 follow-on, from two postmortems' §6 (D7): *"For every value this work writes into another system: what does that system, or the source, change or work out by itself, and when? How would we see it go wrong? Matching text does not prove a correct result."* (both from one program that copies a service into another: the source service, which tracks items live, wrote its estimate over a time that the design treated as the person's own, and the estimate was sent on as the plan; and the receiving service worked out a map position from an address and got the city wrong, while the program reported "in sync" because the two texts matched). Same words in both forms |
| **1.10** | 2026-12-16 | **A question and a sentence**, from a postmortem's §6 (D7). **Privilege** (long form: blast radius; short form: anything else), after the more-rights question: *"When a security switch, allow list, credential or path check is added or moved, who else can write or change what it relies on — including between the check and the use — and what stops them?"* (a trust setting first moved into a folder an AI session could write without asking; a check approved a file path that another user could change before the tool wrote to it — both found by security reviews, neither asked by the design); the short form adds *"Answer this too even if nothing else here applies."* **Testing**, inside *prove each test can fail*: *"And show once that a planted defect which no longer matches the code is reported, not counted as caught."* (the helper that plants a defect by editing the code reported "this text is no longer in the code" with the same error a caught defect raises, so a defect that had stopped matching counted as caught). Otherwise the same words in both forms. **Two wording corrections, same day**, from an outside reader of this copy: the testing sentence says how the defect is planted, and is bold like its neighbours — *"And if a defect is planted by editing the code's text, show once that when that text is gone, the run says so instead of counting it as caught"*; the privilege question reads *"who or what else"* (both cases were a program or an account, not a person) and *"in the time between the check and the use"* (the gap is in time) |
| **1.9** | 2026-12-16 | **One sentence after the vendor-predictions question**, from a postmortem's §6 (D7): *"And was each fact observed where the work will run: on that machine, with the program, launcher and settings the job really uses? Output from your own terminal is not evidence of what a scheduled job sees."* (a health check designed around a network lookup that was run in a terminal; the scheduled job, started with a fixed environment and a different interpreter, got a different answer from the same command). Same words in both forms |
| **1.8** | 2026-12-14 | **Fourteen new questions**, each from a postmortem's §6 (D7): **constraints**: *have you read the actual records it will handle, not just a count or a summary?* (a feature planned through three design revisions around one document that turned out to be a link), and **an outside service's terms**, and when they last changed; **alternatives** (long form: the chosen approach): how the existing things of this kind run, get reached, get listed and get watched, and why this one differs; **durability**: a file **a vendor ships** (what its copy sets, and how an upgrade's copy reaches you); **where else a setting is written** that could put the old value back; **walk every way it can be started**; **the scheduled jobs that run during a long operation**; **detection**: the alert **says what failed and shows the value it saw**; **when it turns green again, and whether that is when the thing is actually fine**; **testing**: **prove a permission by using it**, as the account that needs it; a check **passes on a correct input**; a test that reads what the real job also writes **tells its own entries apart**; **privilege** (long form: blast radius; short form: anything else): whatever runs with more rights than the user runs, writes or loads nothing an ordinary user can change. Layout: the short form's closing durability sentence is its own paragraph again. **Constraints, a fourteenth**, added the same day: *which claims here predict what a vendor's product will do, and what is each based on — its documentation, or a test you ran?* It was first left out on the reasoning that principle 18 (*a claim about system state carries its evidence or its doubt*, [chapter 03](https://github.com/optiquity/optiquity-personal-sre/blob/main/guide/03-governance-rules.md)) covers it; an outside reader showed that principle covers claims about current state, checked by a command, not predictions. **Eight wording corrections, same day** (the same reader): a client library's README is not the service's terms; the neighbours question names how they start, what reaches them, which inventory lists them and what monitors them; a listing does not show what the account can actually do; blank lines between the short form's durability questions; walk the design through every way it can be started; a service running as root or SYSTEM; answer the privilege question even if nothing else applies; scheduled jobs on that machine, or reaching into it. |
| **1.7** | 2026-12-14 | The wording of 1.6's questions, after an outside review: the short form's **interrupted-run question moves from durability to rollback** (it is about a half-finished job, not a silent undo; the long form keeps it under reliability); **inputs**: *"Which inputs will it really receive?"*, the sample files published by the program or format that produces the input, and other people's real files where you can get them; **first run**: plain examples (the network is up, someone is logged in to the screen) and what could be taken first (a folder, a port, a lock, a device); **real alert**: its subject line or title, as it actually arrives (email, phone notification, chat); **"a choice written down is not yet a mechanism"**: says what a decision is (a setting, an order, a default, a rule in a document) and hands off to detection only when nothing in normal use would notice it reversed; the long form's **plans of their own**: which plans (another project's design, a migration under way, a vendor's announced change or end-of-support date), and *say whether this work agrees with it or departs from it, and why* (a change that departed from a plan without saying so; a §6 lesson, D7); **constraints**: *"the one most likely to be worked around"* |
| **1.6** | 2026-12-13 | Eight questions from postmortems (D7): constraints say **what each protects** (one whose purpose nobody can name is the one that gets worked around); durability asks **what runs that would fail if a decision were reverted**, **what must already be true when it first runs, and what else starts at that moment and could claim the same thing first** (a job started at login lost its working folder to another app started at the same login), and **what an interrupted run leaves behind** (the short form asks it under durability, the long form under reliability); detection asks **whether the person who must act has seen a real alert, subject line included**; testing asks to **test a script whole**, under its real options and shell, and **against the source tool's own sample files** (a design built around one clean file, while the tool's own samples were multi-part); the long form's dependencies ask **whether anything this work touches has a plan of its own** |
| **1.5** | 2026-09-30 | Testing asks **which code paths the real thing takes that a test's stand-in never exercises** (a backup's test harness used a local folder for the cloud and a small file for a large one, so it never took the upload path that large files take — the one that went unverified on the real system; a §6 lesson, D7) |
| **1.4** | 2026-09-25 | Testing asks, before an irreversible step, **what must be proven healthy first, and whether that includes the parts you are not changing** (a storage change whose first design tested only the new drives, while the existing ones had to carry weeks of load with no repair possible mid-operation; a §6 lesson, D7) |
| **1.3** | 2026-09-24 | Durability asks **whether the file you are changing is generated**, and if so to change what generates it (a crontab rewritten from a scheduler's database; a §6 lesson, D7) |
| **1.2** | 2026-09-23 | §1 asks for **the end state as the owner will check it**; an **open question blocks** the work that depends on it; testing asks for **the planted defect that proves each test fails**. Two postmortem §6 lessons made standing prompts (D7) |
| **1.1** | 2026-09-14 | ⚠ **Raised the bump threshold** (D9), matching the postmortem side |
| **1.0** | 2026-09-13 | Initial |
