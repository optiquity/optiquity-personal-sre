# sessions — set up several AI sessions in one repo

> **In use; the formal pilot not yet run.** In the source fleet, several sessions have worked side by side in one repo for several weeks, up to
> seven at once, each taking a lock before it changes a machine. The planned pilot, which records every overlap over a few
> days, has not been run as such, so treat this as working practice rather than a proven design.
> The *why*, and what use has shown, is in
> [16 · Multi-node](../../guide/16-multinode.md#several-sessions-in-one-repo).

**This file is written for your AI session.** Point a session at it and it walks you through building
the setup for your own fleet — asking you for what only you know, proposing each change, and waiting for
your approval before anything is committed. Nothing here is pre-filled for any particular fleet.

**You need this only if** you will run two or more sessions at the same time **in the same repo**, each
on a different project. With one session per repo, principle 12's default
([03 · Governance](../../guide/03-governance-rules.md)) already covers you.

| File | What it is |
|---|---|
| `README.md` | This: the setup steps, then how the sessions work once it is set up |
| [`STARTING.md`](STARTING.md) | **For you and your sessions:** how to start, resume and end each kind of session — the general session, a project session, a new project — with examples |
| [`session-lock`](session-lock) · [`locks-README.md.template`](locks-README.md.template) | The lock helper, ready to install, and the starter for the page it reads: what can be locked, and the rules. With [tests](tests/test_session_lock.py) |
| [`BUILD-LOCK-HELPER.md`](BUILD-LOCK-HELPER.md) | What the lock helper does and refuses, and why; how to install and try it |
| [`session-server`](session-server) · [`session-projects`](session-projects) · [`project/`](project/SKILL.md) | *Optional:* starting sessions from the Claude app — a starter for Claude Code's Remote Control server, a project lister, and the `/project` command that records a session's project and gives you its `/rename` line ([`STARTING.md`](STARTING.md) part D); with [`tests/`](tests/test_session_tools.py) |
| [`session-server.plist.template`](session-server.plist.template) | *Optional, macOS:* the session server started at login, for a machine you restart ([`STARTING.md`](STARTING.md) part E). Its shape and command are checked by the tests; the source fleet's own login item has started the server at both restarts since it was added |
| [`../status/`](../status/README.md) | The status file every project gets — a prerequisite |

---

## Part 1 — the setup (for the session doing it)

Work through these in order. **Ask; do not guess.** Each step that changes the repo is a proposal your
operator approves under their normal rules.

### Step 1 — ask your operator

| Ask | Why |
|---|---|
| Which machines, and which outside accounts or services, will sessions change? (Include anything configured only through a web portal) | These become the names that can be locked (step 5) |
| Which projects will run in parallel first? | Each needs a status file (step 3) and gets its own working copy |
| Which machines do sessions run on? | Each lock records the machine its holder runs on — session names may repeat across machines |
| Do they reach sessions from other devices (remote access)? | Every session must be visible to the others, or a live lock holder looks gone |
| Which of the repo's gitignored files does every working copy need? | They are not copied into a new working copy unless listed (step 2) |

### Step 2 — prepare the repo for working copies

Propose, as one change:

- **`.claude/worktrees/` in the tracked `.gitignore`** — an entry only in `.git/info/exclude` exists in
  one clone.
- **A tracked `.claude/settings.json` with `"worktree": {"baseRef": "fresh"}`**, so each new working copy
  starts from the remote's main. The main folder falls behind while sessions push from their own copies.
- **A `.worktreeinclude`** listing the files from step 1's last answer. ⚠ A leak guard that fails closed
  without its private list will refuse every commit in a working copy that lacks it.
- *Only if you will start sessions from the Claude app* ([`STARTING.md`](STARTING.md) part D):
  **`.claude/session-project` in the tracked `.gitignore`** too — the file `/project` writes in a session's
  working copy.
- ⚠ **Check every commit hook first.** From a linked working copy, git hands hooks `GIT_DIR` and
  `GIT_INDEX_FILE` as absolute paths. A hook that runs `git` in a scratch repository inherits them and can
  rewrite the **shared** config so that no checkout works. Test each hook by committing from a throwaway
  working copy before any session uses one. The fix is one line before a hook touches any other
  repository: `unset $(git rev-parse --local-env-vars)` — git's own list of the variables that tie a
  process to one repository. *(This framework's own pre-commit hook had that defect until 2026-10-06;
  `scripts/test_pre_commit_hook.py` now proves, in CI, that a commit from a working copy and a
  `git commit -a` both work and both still block a leak.)*

### Step 3 — give every project a status file

Follow [`../status/README.md`](../status/README.md): one `STATUS.md` per project, the registry cut to one
line per project. With several sessions, this is what stops them all editing the same registry entry.

### Step 4 — split anything every project writes

List the files every project's work updates — typically the registry and any status dashboard. For each,
propose a split so a project writes only its own part: a status file per project, a data file per
project assembled into the dashboard. **If the dashboard is assembled, write down how** — sections, their
order, which file fills which part, and what happens to a missing or broken file (the build stops and
names it) — so the same files always produce the same page.

### Step 5 — create the lock folder

⚠ **Only in a private repo:** the locks say who is changing what on which machine, and git keeps them for good.

Create `locks/README.md` in the repo — a short page your sessions read — from step 1's answers. The starter,
[`locks-README.md.template`](locks-README.md.template), has all of this but your own names:

- **The lockable names:** one short lowercase name per machine or outside service from step 1's first
  answer. Any name not on this list is refused, so one machine can never be locked under two names.
- **The file name rule:** `<name>--<project>.md`, where `<project>` is a project folder or `ALL`.
- **What a lock file records:** in plain words — which session holds it, **which project that session
  works on**, which machine it runs on, what it is changing, when it started and when it expects to
  finish, and who permitted it if the resource was already locked.
- **The rules in Part 2 §4** below, in short.

Show your operator the page before committing it.

### Step 6 — install the lock helper

It is [`session-lock`](session-lock); what it does and refuses is in [`BUILD-LOCK-HELPER.md`](BUILD-LOCK-HELPER.md).
Install it through your config manager, then **check that it is actually installed on
each machine** (`command -v session-lock`) before any record says so — see that file's last section. Then
ask your operator one question: **may the helper commit and push lock changes without asking each
time?** Its self-check (it can only ever change one file under `locks/`) is what makes that safe.
Their answer is theirs; without it, every lock waits for them. If it is yes, write it into principle 2 as a named exception: *a lock commit made by the helper needs no approval*.

### Step 7 — the rules

Propose adding to your rules file, under principle 12: *several sessions may work in this repo at once,
each on one project, each in its own working copy, keeping its project's status file and taking a lock
before changing a machine or outside service — except one **general session** in the main folder, which
owns what is shared (the rules, the practices, the templates, the lockable list, the repo's tools) and
work that spans projects*. Point the rule at [`STARTING.md`](STARTING.md) for how each kind is started.
Two more sentences belong with it. *A session may edit a related project's files when its work needs them,
saying so in the commit and messaging that project's session first if one is open — isolation between
sessions is best effort, not strict at any cost.* And, if you will use the session server (part D): *a
session started by the session server runs on this machine in its own working copy, whatever the server's
own instructions say, and follows this file.* If you keep a restart record (part E): *after a restart of
the machine the sessions run on, if the restart record says sessions are paused, the general session gives
you the steps to bring them back before anything else.*
Then the peer-messaging standard's current version
([`../peer-messaging/`](../peer-messaging/PEER-MESSAGING.md)) for naming and logging.

### Step 8 — detection, then a pilot

- **Propose three checks for your monitoring:** a lock older than a day; an open project whose status
  has not changed in two weeks; a working copy with unpushed work and no change for a week. Prove each by
  planting the condition. What worked in the source fleet: one result per check, listing every offender
  (its holder, project and change for a lock); the locks and status files read from a clone your config
  manager already keeps current, so the check needs no new credential; working copies on every machine
  sessions run on, with a laptop that is away counted as unknown, not failed. ⚠ **A migration that stamps
  every status file with one date makes them all go stale together two weeks later.** That is expected:
  it is the prompt to update each one, or change its status word.
- **Pilot with two sessions** on two low-risk projects for a few days before a third. Record every
  overlap and every machine change as it happens.

---

## Part 2 — how the sessions work, once set up

### §1 Starting a session

**How to start, resume and end each kind — the general session, a project session, a new project — with
examples: [`STARTING.md`](STARTING.md).** What the rest of this part relies on: a project session works
in **its own working copy** (`claude -w <project> …`), so it cannot commit another session's unfinished
edits; **the name is whatever you choose** (letters, digits, and `. _ -`); and **on start, on resume, and after a context summary**, a
session reads its project's `STATUS.md` and lists the locks held in its own name.

### §2 Landing a commit

One approval covers all of it: if your config manager will apply the commit to machines, the commit's lock
check first (§4), read before anything is staged → commit in its own working copy (exact paths, never
"everything") → fetch → rebase onto the remote's main → run the repo's checks → push **without force**; if
the remote refuses because main moved, go back to the fetch, and for such a commit to the lock check, since
a lock taken meanwhile is one way main moves. ⚠ **Name the checks.** Write down which check runs for which
files, or give one command that runs them all. With "the repo's checks" and no list, the check people
remember is the one that runs. In the source fleet, a change to the session server landed with its own test
failing, and another session found it.

⚠ **If you commit only part of a file, test the commit itself.** The file in your folder is not the one you
are committing, so checks run there test something else.

- **Keep the lines around each piece:** use `git add -p`, or a patch from a plain `git diff`; never `-U0` or
  `git apply --unidiff-zero`. Without those lines git can put a piece in the wrong place and report success.
  In the source fleet it did: the checks had passed on a scratch copy made another way, and a clone of the
  commit showed the fault before the push.
- **Rebase with `git rebase --autostash <remote>/main`:** the rest of the file is still uncommitted, and a
  plain rebase refuses to start. Read what it prints: if your uncommitted edits clash with main it still
  exits 0, leaving the file in conflict and the edits in the stash. Resolve the file, then drop that one
  stash entry by its name; every working copy of the repo shares the same stash.
- **Then clone and run the checks there:** `git clone -q . <empty temporary folder>`. A plain copy without
  git's history makes some checks fail for no real reason. The clone has no ignored files and no hooks, so
  copy in what the checks need; and its `origin/main` is your local `main`, so give a check that compares with
  the remote the commit it should compare with.

A conflict in its own files: it resolves it. In a file another live session is working on: it messages that
session first, and asks the operator when in doubt. Each request to
the operator stands alone — it names the session and the project, and is never buried in a status report.

### §3 Who edits what

One **general session**, in the main folder, owns what is shared — the rules, the practices, the
templates, the lockable list, the repo's tools — and work that spans projects. Owning is not exclusive
editing; the table says who may edit what.

| What | Who | How overlaps resolve |
|---|---|---|
| The project's own folder | its session | — |
| Its own registry line, its own dashboard data | its session | at landing |
| Shared code several projects use | any session that needs to, saying so in the commit | at landing; message the other session if its work is affected |
| A related project's files | a session whose work needs them, saying so in the commit | message that project's session first if one is open; at landing — isolation is best effort, not strict at any cost |
| Rules files and templates | any session, **with the operator's approval** | at landing; then it tells every live session to re-read them |
| The agent's per-machine memory, if it keeps one | any session — behavioural notes only | ⚠ not in git and shared by every working copy, so a later write silently replaces an earlier one: one small edit at a time, re-read straight after |
| Exchanges with **another repo's** sessions | any session talking to that peer | append-only, per the peer-messaging standard |
| Exchanges **between sessions of this repo** | the project's own `STATUS.md` | no shared log per short-lived session |

A user-level rules file every session reads is the same problem at its worst — two sessions can each
write it with approval and the later one silently wins. Manage it from the repo through your config
manager, so its changes go through git too.

### §4 Locks — for changing a machine or an outside service

- **Locks are for changes, never reads**, and cover one change from its start until it is verified — not
  a project's whole life. Long-running jobs are machine state that monitoring watches, not locks. A
  session that only reads a locked resource treats what it sees as possibly mid-change.
- **`ALL` is the default** — it is how much of the resource a change reaches, **never who owns it**; the
  lock records the holder's project separately. **Any second lock on a resource needs permission** from
  each existing holder, or from the operator — recorded in the new lock. That permission covers sharing
  the lock only; the change itself still needs the operator's approval.
- **The holder releases it** once the change is verified, and before the session ends.
- **Deciding a lock is stale:** the holder is listed and answers → its answer decides · listed as
  offline, or listed but silent for ten minutes → **ask the operator** · not listed at all, while
  every session runs with remote access → stale; on the same machine, its recorded process is gone.
  **Can't tell is never "stale".**
- **Taking over a stale lock:** the earlier change may be half-done. Read what the lock says it was
  changing, check the resource without changing anything, and include both in the request to the
  operator. A resumed session that finds its lock taken over has lost it: it stops and reports.
- **Several resources at once:** lock them in alphabetical order; if one is refused, release the rest.
- **The operator's own hands-on step:** the session that prepared it holds the lock for them.
- **Automation ignores locks.** A change that clashes with a scheduled job pauses that job, with approval.
  A commit that your config manager will apply to machines is itself a change to them: check their locks
  before landing it, and do not land while another session holds one — unless each holder (or the
  operator, told which lock is held) confirms that nothing the apply will write, restart or run touches
  what it is changing. Name the lock, who agreed and when in the commit message, and tell the holder
  when the commit lands, since its machines apply it on their next run.
  ⚠ **The lock check is a step of its own, and its result is read before anything is staged.** Never
  chain it into the command that commits and pushes: a held lock is then printed, and the push goes
  ahead anyway. In the source fleet that is recorded once (no file overlapped, and the
  holder was told straight after); since the check became its own step, a held lock has stopped
  a landing until its holder agreed. ⛏ Not built in the source fleet: a lock-helper check that exits
  non-zero when another session holds a lock on a machine the commit reaches; the helper in
  [`BUILD-LOCK-HELPER.md`](BUILD-LOCK-HELPER.md) only lists locks, and a person or session reads them.
- **The git host unreachable:** no lock can be taken or checked, so a locked change goes ahead only with
  the operator's go, and is recorded once the host is back.

### §5 Every overlap, and its handling

| Overlap | Handled by |
|---|---|
| Two sessions editing the same file | Separate working copies — unfinished edits cannot meet; finished ones meet at landing |
| Two sessions pushing at once | Push without force; the refused one rebases and retries |
| Files every project updates | A status file per project; the registry an index; assembled dashboards |
| Rules files and shared memory | Operator approval, then a re-read message to every live session |
| Two sessions changing one machine or service | A lock; a second lock needs permission |
| A commit your config manager applies to a locked machine | A lock check read before staging and again after a refused push; landing only when each holder, or the operator, confirms the apply cannot touch the held change |
| Two sessions with one name | The agent de-duplicates names on one machine; a lock records its holder's machine as well as its name |
| The operator's attention | Each request stands alone and names its session |

### §6 What this does not catch

- **A session that changes a machine without taking a lock.** Lock-taking is a rule, not enforced;
  deciding which commands are "state-changing" in a hook is not reliable. A missing lock leaves no trace
  except the machine's own state. **A practice the source fleet kept:** every request to the operator
  for a change to a machine or service carries a `Lock:` line naming the lock to take before its first
  step (or *none — read-only*). Every step list for such a change starts with taking it, including steps
  the operator does by hand, which is where the misses were. A missing line then shows at the moment the
  operator approves. After several weeks with no missed lock noticed, it became a standing rule.
- **Checks scheduled inside a session die with it** — the status file's dated list is the record.
- **Anything a pilot has not yet shown** — see the banner.
