# 04 · Structure — projects, the registry, and the dashboard

Governance Rule 8 says *status lives in tracked docs, not memory*. This section defines where.
The framework organizes all work into **projects**, indexed by a **registry**, and optionally
surfaced through a **status dashboard** — so the state of your whole system is legible without
holding it in your head.

## Work is organized into projects

A **project** is a tracked unit of work — a migration, a service you're standing up, a tool
you're adopting, a recurring maintenance thread. Each project is a folder:

```
docs/
  <project-name>/
    DESIGN.md        # what it must survive — agreed before the work (below)
    STATUS.md        # where it stands and what happens next (below)
    POSTMORTEM.md    # what was tried and what went wrong — started at open, finished at close (below)
    PLAN.md          # the plan or runbook, if it needs one
    ...              # any supporting reference docs
  peer-conversations/  # one log per peer session, if your sessions message each other (E19);
                       # gitignored by default
```

Projects are **the unit of organization and the unit of memory**. When the operator finishes a
migration, the record isn't in the chat — it's in `docs/<project>/`, with what was done, verified,
and deferred. Six months later, that folder answers "what did we do and why."

### Too small to be a project

Not every change needs a folder. **Make it a project if any of these is true:**

- something in it has to keep working, and nobody would notice if it stopped;
- it holds data you can't recreate, or makes something reachable from outside;
- it takes more than one session, or has to wait for something;
- someone will ask later why it was done this way.

Otherwise it is a small change. The rules still apply; the commit message says why it was made. If it touches
something you already run, add a line to that project's `STATUS.md`. The source fleet keeps a few standing
projects for this, such as the upkeep of one machine, so that a small fix has a home without a folder of its
own. **If a small change grows into one of the four, open the project then.**

### Where a project lives

A project in the registry has its folder in this repo. Its **work** may be elsewhere:

| The work lives | For example | In this repo | In the other repo |
|---|---|---|---|
| **Here, all of it** | a script of your own; a set of tools kept the same on two machines | everything | — |
| **In two repos** | a website | the platform: hosting, how a site is published, its checks and backups | the site's content, design and own tests |
| **Elsewhere, except for fleet work** | an app with a repo of its own | what the app needs from the fleet: a container, an address, a health check, a scheduled job | the app itself |

For the second and third, put two short lists in the project's design: **what each side provides, and what each side
relies on.** Each session changes only its own side ([principle 12](03-governance-rules.md)). What it needs from the
other is a request, not an edit: written in its own hand-off file, which the other side reads, or sent as a message that
both sides log.

⚠ **One copy, one owner.** In the source fleet, one setup folder was kept in two repos and edited by two sessions, with
changes flowing both ways. It ended with one owner, one copy, and a pointer where the second copy had been.

*The table is this guide's own sorting of the projects the source fleet has. The fleet has no written rule for choosing.*

## Where files live — mechanism, not topic

Projects organize *work*. They do not organize *files*, and conflating the two is how a repo
turns into a pile of top-level directories nobody can classify.

**Name each top-level directory for its mechanism — what happens to files in here — not for
its topic.** Topic lives one level down, named after a registry entry.

| Mechanism | Typical name |
|---|---|
| **deployed to a machine** | `home/` — the config manager's source tree |
| **read by a human** | `docs/`, `guide/` |
| **run by the repo itself** | `scripts/` — hooks, guards, checks that never leave the repo |
| **generated, never hand-edited** | a clearly-named output dir, gitignored or committed deliberately |

⚠ **In a config manager's source tree, the source layout *is* the destination layout.** A
top-level directory in the source maps to a top-level directory in `$HOME`. That axis is
already spoken for, so it cannot also carry your topic grouping — and if you put the source
tree at the repo root, every deployment target becomes a top-level directory that looks
exactly like a project folder and is nothing of the kind.

The fix is a **source-root marker**: chezmoi reads `.chezmoiroot`, and a single line naming a
subdirectory confines the whole managed tree to it. Everything else in the repo becomes
invisible to the config manager, and the root is yours again.

⚠ **Migrating to one is where this bites, and it bites twice.**

**The marker is read at startup, before the tool pulls.** A combined "pull and apply" command
resolves the source root *first*, so the very run that introduces the marker still applies with
the **old** root — and your new subdirectory is treated as a *destination* directory. You get a
full duplicate tree at `~/<subdir>/`. On the migration run only, **pull and apply as two
separate commands**; every run after that is fine. Anything on a schedule needs the same care:
pull ahead of it, or pause it until the marker has landed.

**And a pull moves only *tracked* files.** Untracked or ignored ones — staged config awaiting a
decision, caches, anything a machine generated locally — stay at the old root, where the ignore
file that used to cover them no longer reaches. Check *every* machine for leftovers, not just
the one you did the work on, and keep root-anchored ignore patterns for anything
config-manager-shaped so a stranded file cannot become committable.

⚠ **A project's docs and its deployables cannot be co-located, and you should stop trying.**
A service you run has design docs *and* a deployment directory that must land at a specific
path. Nesting them under one project folder changes where it deploys. Tie them together in the
project's **status file** instead — its *Machines and services it changes* section names what it
deploys. The status file already says where the project stands; let it carry this too.

⚠ **Ignore files are anchored by position, and moving one silently changes what it matches.**
Any `.gitignore` pattern containing a slash is relative to the directory holding that file. A
cascade like `config/*` followed by `!config/keep-this/` stops matching the moment the tree
moves beneath it — and it fails *open*, quietly widening what can be committed. Prefer moving
the ignore file **with** the tree it describes over rewriting its patterns, and keep repo-wide
defences (`**/`-anchored secret and junk patterns) in a separate root-level file so they still
cover the docs tree.

**What to write down:** one table in your `README.md` saying what each top-level directory
means, and what each project deploys, in its status file. Both are short. The reason they earn their
keep is that six months later "where does this go?" has one answer instead of a judgement call.


## The registry — one index of everything

A single file at the repo root — call it `PROJECTS.md` — is the **master index**: every
project, its status word, one line, and its status file. It's the entry point to the whole system.

```markdown
| Project | Status | Summary | Status file |
|---|---|---|---|
| <project-name> | **<status>** | <one line: what it is and where it stands> | `docs/<project-name>/STATUS.md` |
```

The registry is **authoritative**. If a doc and the registry disagree, the registry wins and
the doc is reconciled to it. This gives you one place to look and one place to trust.

The registry is authoritative for **which projects exist and each one's status word**; the project's
own `STATUS.md` (below) holds where it stands — its documents, related projects and running notes
included. A row changes only when the status word or the line changes, and the line is the status
file's summary, word for word. A registry that carries every project's running notes becomes the file
every change touches.

### Status decays

The registry is authoritative over the docs, not over the machine. A status line such as *stable*,
*next: X*, *standby* or *pending decision* was true when someone measured it. Nobody re-measures it
by default, so it quietly becomes a claim.

- **Stamp status with how it was known:** `verified <date> (<command>)`. A line without one is a
  memory ([03 · Governance](03-governance-rules.md), rule 18).
- **Re-measure before acting on or reporting a recorded status.** In one audit, three of four
  approved updates were already current. A listed "next" item turned out to be done already.
- **Re-check on a schedule, not only when a commit touches the line.** A status nobody touches is
  never re-checked, and a setup that works only by accident still reads "stable". One "primary
  with a hot spare" stood in the registry, the plan and the dashboard for four weeks, on a platform
  that could not express that preference at all ([E12](examples/E12-dedicated-mesh-gateway.md)).

### A copy recorded as identical

*Identical* is a status too, and it decays like the others. The source fleet kept a private copy of this guide after
publishing it, and its registry said that the two were the same. Nothing had ever compared them. When somebody did, after
more than three weeks, about 40 files differed, and the copy still had chapter numbers that were wrong by then, so anyone
citing it would have sent a reader to the wrong page.

It was deleted, not brought back into line. Re-syncing it was turned down, because a copy labelled *derived* drifts just
the same: only the label is new.

- **Keep one original, and link to it.** That is what replaced the copy: one page that says where the original lives.
- **If two copies must exist** (a file installed by hand on a machine, say), **have something compare them.** The starter
  health checker's `hash` check does that for a file ([17 · Monitoring](17-monitoring.md)); for a folder,
  `diff -rq <original> <copy>` prints nothing when they match.
- **Read *identical*, *in sync* and *up to date* as claims.** Ask which command said so, and when.

## Status taxonomy

A small, fixed vocabulary keeps statuses meaningful across every project:

| Status | Meaning |
|---|---|
| **pending** | Approved/intended, not started. |
| **open** | Actively in progress. |
| **stable** | Works as-is; nothing to do now, but scope may grow. |
| **resolved** | Done and closed; no expected further work. |
| **deprecated** | Being phased out. |
| **superseded** | Replaced by another project (see its Related). |
| **cancelled** | Abandoned. |

Track status **per project and per doc** — a project can be `open` while one of its sub-docs is
`resolved`. The distinction between `stable` and `resolved` matters: `stable` invites future
growth ("the base config works, but I'll add to it"); `resolved` is closed.

## What a project settles before it starts

**A project can be delivered, work correctly, and still be incomplete.**

The pattern, which happens to everyone eventually: a configuration change is made, verified
against its requirement, and closed. It works. Months later the platform has silently reverted
it and **nothing noticed** — because there was no check that it persisted, because durability
was never stated as a requirement, so was never designed for, so was never tested.

The work was not wrong. It was **functional but not durable**, and nothing in the process
asked the difference.

So every project opens with a **design pass**: not a plan of steps, but a record of *what this
must survive*. It lives at `docs/<project>/DESIGN.md` and is agreed before implementation
begins.

### The two questions that earn the practice

**"What can silently undo this?"** OS or vendor updates — which routinely *repair* service
configurations, policy keys, power settings and firewall rules back to defaults. Another tool
overwriting it. A reboot, a rebuild, a restore, the machine being replaced. **If the answer is
"it would be silently undone", the design is incomplete** until that is either prevented or
detected.

**"How would we know it stopped working?"** Name the signal. Say whether it exists yet or must
be built. Say what looks at it, and how often.

⚠ *"We'd notice"* is not an answer. And **a monitor pointed at the wrong layer is worse than
none, because it manufactures confidence** — reachability is not function. A host answering
pings while doing no work is the classic shape of that mistake.

### Constraints, and the verdict you are not allowed to dodge

Every design states the constraints it works under — platform edition, hardware, budget,
downtime tolerance, decisions already made. Then, for the requirement *as constrained*, it
gives one of three verdicts: **impossible as constrained**, **possible with effort**, or
**possible but not worth the effort**.

⚠ **"Remove the constraint" is not one of them.**

This matters more with an AI operator than without one. Constraints are usually decisions
someone made for reasons that outlive the project, and removing one always produces a tidier
design — so a fluent operator will propose it, repeatedly, with increasing reasonableness.
**Treating the constraint as the problem is the shortest path to a clean design and the
fastest way to be useless.** Raise it once, with the cost of keeping it quantified. Then
design within it.

### Every section answered; `N/A` carries a reason

A blank section means nobody thought about it. `N/A — <reason>` means somebody did and decided
it did not apply. **Only the second is due diligence**, and the difference is the entire value
of the form.

Two forms — short for small reversible work, long for anything touching multiple machines,
security, storage, persistence, or anything hard to undo. **Start short if unsure; switching
to long when an answer turns out hard is the form working.**

### Versioned, so changing your mind is cheap

A design doc carries its own version, independent of the template's. Revising an agreed design
is a version bump plus a line in a revision log — **not a rewrite and not an admission.**

⚠ This is deliberate. **If changing a design is expensive, known-worse designs survive.** The
cost of a refactor is visible — links, references, renames — while the cost of a worse design
is diffuse. That asymmetry biases every operator, human or otherwise, toward the change that
touches fewer files.

**Leave known problems where impact is low; refactor where it matters** — where behaviour will
be silently wrong, or where staying safe depends on someone remembering a quirk. And if you
start a refactor, finish it: **a half-updated set of references is worse than none.**

### When somebody is waiting, build the small version first

A design can also go on for too long. The source fleet spent about seven weeks on how to track work, and changed course more than
once on the way. By then a real project stood ready to use the result, and still came more questions and more parts to agree on,
one at a time, until the owner said that there was nothing to use. A small working version was built that same day
([issue tracking](../issue-tracking/README.md)). Using it then showed what design had not: its monthly review asked about
the wrong month.

Once a real user is waiting:

- **Ask which small version they could start with in a few days,** and build that one.
- **Before you put a question to the owner, check that they haven't answered it.** One had, that same morning.
- **Before you add a tool, check whether a few commands in the document would do.** The first version came with an install
  script. Three written steps replaced it.
- **List what you leave out, and get the owner's yes for each part.** That went wrong here: one of the parts put off was a
  tool the owner had asked for by name, and it was mentioned only in one line of a summary.

This doesn't argue against designing first. It says when to stop.

**Starter files:** [`skeleton/design/`](../skeleton/design/) — both forms, rules, and a
three-step install.

## Where a project stands — its status file

> **Version 1.0 of the template — in daily use in the source fleet, by several sessions at once.** Its
> sections have not needed to change since every project's running notes moved into one.

Between the design (before) and the postmortem (after) sits the question every session asks first:
**where is this now, and what do I do next?** Each project answers it in one file,
`docs/<project>/STATUS.md`, **created when the project opens** alongside the other two.

| Section | Holds |
|---|---|
| Current state | Dated; each claim carries its evidence or says "unverified" ([rule 18](03-governance-rules.md)) |
| Resume here | What a new session does first |
| Queue | Ordered items: what, who, what each waits for, its state |
| Dated items | What is due, and when — the record, since checks scheduled inside a session die with it |
| Deferred | Each with a reason and a revisit date |
| Machines and services | What this project changes — the names it would lock ([16 · Multi-node](16-multinode.md#several-sessions-in-one-repo)) |
| Documents, related, session log | The project's docs and their status; neighbouring projects; exchanges with other sessions |

**If the repo also tracks its work as GitHub issues** ([`issue-tracking/`](../issue-tracking/README.md)), the
queue and its status live there, and `STATUS.md` keeps the rest: what is true now, how to resume, the
documents. With a queue in both, one of them is soon wrong. The source fleet uses status files in the repo
this guide comes from and issues in another, and has not settled whether issues should replace the files.

**The test of a status file:** if the session that wrote it ended an hour ago, can a new one continue
from this file alone? If "resume here" lives only in a chat, the answer is no.

**All of it filled in:** [one complete project folder](examples/B21-offsite-backup/README.md), from a real
project.

**Opening a project** — the order its design, postmortem draft, status file and registry row are written
and landed in, as one commit once the design is agreed:
[`skeleton/sessions/STARTING.md`](../skeleton/sessions/STARTING.md) part C (it applies with one session
too).

**Starter files:** [`skeleton/status/`](../skeleton/status/) — the template, its rules and a three-step
install.

## What a finished project leaves behind

A status of `resolved` is not the end of a project. **The most expensive thing a project
produces is not the work — it is the knowledge of what else was tried.** Six months later the
code is still there and the reasoning is gone, so the same rejected idea gets proposed again
and costs the same argument a second time.

So every completed project leaves a **postmortem** — the retrospective counterpart to the
design pass above: a short, structured retrospective sitting
beside its runbook at `docs/<project>/POSTMORTEM.md`.

### It is created when the project OPENS

This is the part that makes the difference, and it is counterintuitive.

Three of its sections — *what else was considered*, *what went wrong*, and *what would have
caught this sooner* — **are only knowable while the work is happening.** An option weighed at
2am and never written down is gone. Written from memory at the end, those sections become
reconstruction: plausible, authoritative-sounding, and partly invented.

So the file is created with `status: draft` by the same action that creates the runbook, and
**accumulates dated one-line entries** as the work proceeds:

```markdown
## 2. Solutions considered
- **<date>** — Considered <option>. Rejected: <reason>.
- **<date>** — Owner refused <option> outright. Do not re-propose.
```

The draft headings are identical to the finished ones, so **appending *is* drafting** — at
close you tidy entries into prose rather than starting a document. The bar is "append one
line when something happens", not "write a report".

### Drafts that stay drafts

About three months after the source fleet took up this practice, more than half of its postmortems were drafts. Most of
those belonged to work that was still going on, which is how it should be. For a few, the work was done and nobody had closed
the page. The index of finished ones had fallen behind as well, and some older projects had no postmortem at all.

That is less bad than it sounds, and it is why the file is created at the start: the entries nobody could rebuild later are
already in it. What a draft lacks is the answer to *what is still open?* So:

- **Make closing it a step of the project's plan,** with the same standing as the last test. *I'll tidy it up later* is how
  the drafts came about.
- **Keep the tidying small.** Open each section with its answer in a few sentences of prose. The dated entries can stay under
  it where their dates matter.
- **An old project with nothing to teach can go without,** with the reason written down. A page with empty sections is worse
  than none: it looks as if the questions were asked.

### The section that earns the practice

Every postmortem answers **"what would have caught this sooner?"** — and that is a question
about *detection*, not *remedy*:

> Replacing a failing part is the **fix**.
> Noticing it three weeks earlier is the **improvement**.

The test for an entry: *could someone act on it before the next incident?* If not, it is
restating the fix.

The most common honest answer is also the most uncomfortable — **a signal that already
existed, cost nothing to read, and nothing was reading.** A vendor tool that had already made
the correct judgement. A log line. A counter. That answer is worth more than the fix, because
it generalises: it tells you what *class* of thing you are not watching.

A related case belongs here too: **an alert path that exists but has never been tested.** An
alarm nobody has proven will fire is an assumption, not a safety net.

⚠ **An empty "what would have caught this sooner" on a triage project is almost always a
section nobody thought about.** If something broke, something failed to warn you first. For a
clean install it can legitimately be `N/A` — but even then, *what would tell us if this
degrades later?* usually has an answer.

### Two documents, two jobs

The postmortem does **not** replace the project's working notes, and those are not retired.
The working record is open-ended and context-independent: evidence, command output,
timestamps, dead ends. The postmortem is structured and narrow, and **links** to that record
rather than restating it.

Expect the postmortem to be much the shorter of the two.

### If you publish

Keep postmortems private and detailed — detail is what makes them useful for running your own
fleet. What gets published is a **case study**: the same lesson, generalised, with hardware
classes and versions kept only where they carry the explanation and names, addresses and
paths stripped. See [19 · Public/shared repos](19-sharing.md).

**Starter files:** [`skeleton/postmortems/`](../skeleton/postmortems/) — template, rules, and
a three-step install.

## The loop — how the two practices feed each other

Design and postmortem are usually described as separate habits: one before, one after. **Treating
them as a closed loop is what turns them from paperwork into a system that improves.**

```
        ┌──────────────────── design (before) ────────────────────┐
        │  what must this survive?                                │
        │  what could silently undo it?                           │
        │  how would we know if it stopped working?               │
        └────────────┬────────────────────────────────────────────┘
                     │  alternatives considered, verbatim
                     ▼
        ┌──────────────────── postmortem (during → after) ────────┐
        │  §2  what else was considered   ◄── inherited, not rewritten
        │  §5  what went wrong                                    │
        │  §6  what would have caught this sooner                 │
        └────────────┬────────────────────────────────────────────┘
                     │  a §6 finding becomes a standing question
                     ▼
              design template, version bumped
```

**Downstream: the design's *alternatives considered* becomes the postmortem's §2 directly.** This
is the half that saves work — §2 is the section most often reconstructed from memory, and a design
pass has already written it down while the reasoning was live. The postmortem inherits it rather
than inventing it.

**Upstream: a §6 finding becomes a prompt in the design template.** This is the half that compounds.
⚠ **The move is to generalise the finding into a *question*, not to record the incident.** A
postmortem that concludes *"nothing checked that the service stayed disabled"* does not produce a
template line about that service — it produces a standing question every future design must answer:

> *What could silently undo this, and what would report it if that happened?*

Asked once, it is a lesson. Asked automatically, forever, by a template, it is a control.

### Why the template is versioned

Because the loop only works if the template is allowed to change. ⚠ **An operator's strong default
is to preserve what exists** — so without an explicit, cheap mechanism for changing it, a template
calcifies and the upstream arrow quietly stops carrying anything.

Versioning makes the change **routine rather than a correction**: a bump, a line in the revision
log, and the new prompt is live. The design docs themselves carry the template version they were
written against, so you can tell at a glance which ones predate a lesson.

⚠ **Watch for the loop going one-way.** Postmortems keep getting written, designs keep getting
written, and the template has not changed in a year — that is the failure mode, and it looks
exactly like the practice working. **If no §6 finding has changed the template recently, either
nothing was learned or nothing was fed back.** The second is far more likely.

### Where it starts, when you have neither

You do not need both to begin. **Start with the postmortem**, because it is the one that generates
content: after two or three, the §6 sections will have told you what your design template should
ask. A design template written from first principles asks generic questions; one written from your
own §6 findings asks the questions *your* system actually gets wrong.

⚠ **The reverse order does not work as well.** A design pass with no postmortems behind it has no
evidence about which questions matter, so it tends to become a checklist people fill in.

## Why this structure earns its keep

- **Legibility.** The registry is a one-screen answer to "what is going on across everything."
- **Memory that survives sessions.** Rule 8's requirement has a home; nothing important lives
  only in a conversation.
- **Onboarding (including the operator's).** A new session — or a new person — reads the
  registry and the relevant `docs/<project>/` and is caught up, without you re-explaining.
- **Honest deferral.** Rule 9's "no silent deferral" works because deferred items land in a
  project doc with a reason and a when.

The overhead is real but small: a folder and a registry row per project, updated as work moves.
The payoff is never again wondering what state something is in.

## The dashboard (optional, recommended)

For a system of any size, a **status dashboard** turns the registry + project docs into a
single at-a-glance view. The framework's pattern is a **single self-contained HTML page** —
one file, no server, no external dependencies — driven by **data** you edit.

### The shape

- One HTML file with a `DATA` object at the top (the page's only input) and render logic
  below it. **You edit only the `DATA` block**; the rendering is mechanical. With one session in the repo,
  this is all you need.
- **Once several sessions work in the repo, split that block** into files, because every session would
  edit the same lines ([16 · Multi-node](16-multinode.md#several-sessions-in-one-repo)), and let a small
  script assemble them into the same single page. This is how the source fleet runs it:

  | File | Holds | Edited by |
  |---|---|---|
  | one per project | its card, and its page while it is active | that project's session |
  | one per node | that node's facts | any session that changes them |
  | one shared file | the status words, the order, the shared pages | rarely, and the commit says so |
  | the template | the layout and the drawing code | layout changes only |
- It renders: an **overview** of all projects grouped by status; a **detailed page per active
  project**; a page per **node**; and a page for the **config-management foundation**.
- Self-contained so it can be opened anywhere (a file, an artifact host, an internal page) with
  no infrastructure.

### Two page formats

The dashboard deliberately uses **two different formats**, because a plan and a machine are
different kinds of thing:

1. **In-flight project pages = a phased runbook.** For each active project: `phases` →
   numbered `steps` → per-step `detail` + `evidence` → per-phase `gate` / `rollback` /
   `warning`. Depth reflects **reality** — a deep migration has many verified-evidence phases;
   a barely-started project honestly has two thin ones. **Never invent phases or fake evidence
   to look further along.** The value is seeing true progress and true remaining work.
2. **Node + foundation pages = stateful, not a plan.** No phases — these show **current state
   at a glance**: a status header, per-service **status pills** (running / on-demand / passive
   / stopped / gated), verified "as of" dates on measured facts, and — for config management —
   an adoption matrix and a divergence ledger (Rule 7's unavoidable-vs-temporary splits). Live,
   drifting figures (free space, backup size) appear only as **dated snapshots** under a
   drift note — never as fake real-time health.
   - Each node page also carries a **static hardware inventory** — CPU (cores, plus any
     performance/efficiency split), GPU and other accelerators (a Neural Engine, a discrete
     card), total memory, internal **and** external/expansion storage (capacity + layout), and
     OS. It's the reference you reach for when sizing work or diagnosing, so keep it complete.
     **Query it from the host itself, never guess** (`system_profiler`/`diskutil` on macOS,
     `lscpu`/`lsblk` on Linux, `systeminfo`/`Get-CimInstance` on Windows, `/sys/block` +
     `/proc/mdstat` for a NAS array). Stamp the whole block with a single "as of" date and
     refresh it only when the hardware actually changes (a RAM or disk upgrade, an OS bump) —
     it belongs **with state, distinct from the drifting snapshots**, precisely because it
     rarely moves.

### What the assembling script refuses

*(The framework has no starter for this script yet. The list is what to ask of yours.)* It stops and names the file,
and never builds a page with something quietly missing, when:

- a file is broken, lacks a field, or has an unknown status word or a date in the wrong format;
- a project is marked as having a page and has none, or has a page that nobody would ever see;
- the files and the registry disagree about which projects there are, or their status.

The same files always give the same page, byte for byte. Its tests plant several of these faults and check
that each is refused.

### Keeping it honest and current

The dashboard is only useful if it's **true**, so make refreshing it **deterministic**:

- **Refresh trigger:** any change that moves a project's status, adds/removes a project, or
  advances an in-flight thread (a step's state, a new phase, new evidence, a gate flip)
  **refreshes the dashboard's data in the same commit** as that change. Tie this to a governance rule
  so it isn't optional.
- **Publishing comes after landing.** The session that landed the change assembles the page from the
  remote's main and publishes it, always at the same address. Three things keep two sessions from
  overwriting each other's page: each edits its own files; the script won't build for publishing unless the
  checkout equals main; and the publishing step refuses to replace a version it hasn't seen.
- **Build again before every publish.** One session skipped that step and published an old build that was still
  in its folder. For less than a minute the page lacked the newest records.
- **When you split the page, find everything that reads the old file.** In the source fleet a weekly check went on
  reading the retired single page, and failed every week for almost two months before anyone fixed it.
- **Reality, not padding:** the dashboard mirrors the registry and the real project docs. It
  never shows more progress than exists.
- **The registry is still the source of truth** — the dashboard is a view of it, reconciled to
  it when they differ.

If you build one, keep it to a single self-contained page whose data lives in one place (the `DATA`
block, or the per-project files it is assembled from), and record the refresh procedure alongside it so
it's reproducible. Treat it as
the **state of record** — what you and the operator agreed is true — not as live health: dated
snapshots are not a monitor. For live up/down and alerting, see
[E16 · Health & alerting](examples/E16-fleet-health-and-alerting.md).

## The playbook — where the operator starts

The registry, the runbooks, the guide, and the dashboard each answer a different question. When you
(or the operator) sit down to actually *do* or *fix* something, you need a **single front door** that
routes you to the right one. That's the **playbook** — a thin **`PLAYBOOK.md`** at the repo root.

It is deliberately a **hub, not a home for content** — a map that links out and in, so it never goes
stale:

- **Which doc for what** — a short table: procedure → the project's runbook; known problem → the
  troubleshooting index; concept → the guide; status → the registry; the whole picture, as last
  recorded → the dashboard; what is up right now → your health page.
- **Layered sections, not one flat list** — index **every** project, grouped by purpose/level rather
  than dumped in a single list: *hardware → foundation (cross-cutting: config management, the mesh,
  container runtime, the dashboard) → networking → servers/hosts → storage → monitoring →
  applications*. Add or drop layers to fit your system; the point is that someone scanning for "the
  monitoring stuff" or "the networking stuff" lands in one place. A per-host "what runs where" section
  complements the layers.
- **A troubleshooting index** — the highest-value part: a growing "seen this symptom?" table where
  each row points to the doc that fixed it. Seed it from this guide's documented **traps**, then add
  a row every time you solve something non-obvious. This is what turns scattered fixes into a
  reference someone can actually search.
- **External references** — the upstream vendor docs for every tool you run, so the operator links
  out to the current source instead of trusting stale memory.

Keep it thin on purpose: content lives in the runbooks and the guide; the playbook only *routes*.
The distinction from the registry matters — the **registry says what state a thing is in; the
playbook says how to do or fix it.** The framework ships a **starter `PLAYBOOK.md`**
(`skeleton/onboarding/`); you copy it to your root and grow the three tables as you build, your first
project supplying the first real rows.

## Scaling down and up

- **One machine, three projects?** You still benefit: the registry is your to-do-with-context,
  and the per-project docs are your memory. Skip the dashboard until it earns itself.
- **Many nodes, many services?** The structure doesn't change shape — more rows in the
  registry, more folders under `docs/`, more pages on the dashboard. That invariance is the
  point: the same organizational model works from a laptop to a fleet.

Next: [05 · chezmoi](05-chezmoi.md) — the config manager that makes the repo the source of
truth and applies it to each node by role.
