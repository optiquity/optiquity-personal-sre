# Starting a session — the three kinds

> **In use; the formal pilot not yet run** (see [`README.md`](README.md)). The commands are Claude Code's;
> check the flags in your version.

**For you, the operator, and for your sessions:** how to start, resume and end each kind of session in a
repo set up by [`README.md`](README.md), with examples. `<repo>` below is your private repo's folder.

**Part C applies with one session per repo too.** Opening a project follows the same order whether or not
other sessions are running; skip what it says about working copies and locks.

---

## Which kind do you need?

| You want to… | Start |
|---|---|
| See where everything stands; change the rules, the shared practices, the dashboard's template or the tools; anything that spans several projects | **A · the general session** |
| Work on a project that already has a folder under `docs/` (a row in the registry) — including new work on a finished one | **B · a project session** |
| Start something that has no folder yet | **C · a new-project session** |

Not sure which? Ask the general session. **From the Claude app instead of a terminal** — any of the three,
with `/project` to choose the project: part D. **Restarting the machine the sessions run on:** part E.

- **One general session at a time.** It works in the main folder, and two sessions there would pick up
  each other's unfinished edits.
- **One session per project at a time.** A project's session works in that project's own working copy;
  a second session on the same project would share it.

## What all three have in common

- **Where:** a terminal in `<repo>` on a machine that runs sessions — or the Claude app, through the session
  server (part D).
- **The name** is anything you like that no live session already uses, in letters, digits, and `. _ -` (the lock helper
  takes no others). Other sessions message it by
  that name, and its locks record it with the machine it runs on.
- **Remote access is always on** (`--remote-control` in Claude Code). Without it, a session on another
  machine is invisible to the others, and a lock it holds would look abandoned. After resuming a session,
  turn it back on if it is off (`/remote-control`).
- **What every session does first, without being asked:** reads its project's `STATUS.md`, design and
  postmortem, and lists the locks held in its name.
- **What it asks you:** each request names the session and its project and stands on its own. One
  approval covers a commit, landing it on the remote's main and pushing it ([`README.md`](README.md)
  Part 2 §2). If you gave lock commits a standing approval (Part 1, step 6), taking and releasing a lock
  needs none; the change the lock covers still does.

---

## A · The general session

**What it is for:** oversight, and everything shared — the rules files, the shared practices
(`docs/status/`, `docs/design/`, `docs/postmortems/`), the dashboard's template, the lockable list,
the repo's own tools, and work that spans several projects. It does not do a single project's own work;
that is a project session's job. Its locks record its project as `general`.

**Start it:**

1. Open a terminal.
2. `cd <repo>`
3. `claude -n general --remote-control general` — no `-w`: it works in the main folder.
4. Type: *"You are the general session for this repo. Pull from the remote, read the rules file and the
   registry, list the locks, then tell me what needs my attention across all projects."*

It pulls before it works because the main folder falls behind while project sessions push from their own
copies.

**Come back to it:** in the same folder, `claude --resume` and pick it by name.

**Examples of what to ask it:**

- *"Where does everything stand? What is waiting on me?"*
- *"Rule 7 should also cover X — draft the change for my approval."* Once a rules change lands, it tells
  every live session to re-read the rules.
- *"Two projects both need the NAS this week. Where do they overlap?"*

---

## B · A session for an existing project

**Before you start:** find the project's folder name in the registry. Check that no other session is
working on it.

**Start it:**

1. Open a new terminal window.
2. `cd <repo>`
3. `claude -w <folder> -n <name> --remote-control <name>` — for example
   `claude -w backup-audit -n backup --remote-control backup`.
4. Type: *"You are the session for the `backup-audit` project. Read the rules file and the project's
   `STATUS.md`, design and postmortem, check for locks in your name, then tell me where it stands and
   what's next."*

**What `-w` does:** gives the session its own working copy of the repo at
`.claude/worktrees/<folder>/`, on its own branch, started from the remote's main (with
`"baseRef": "fresh"` — Part 1, step 2). Its unfinished edits cannot mix with another session's, and
Claude Code stops it from editing the main folder. If that working copy is still there from an earlier
session, the same command reopens it with its work intact.

**What it does by itself:** keeps the project's `STATUS.md` and dashboard data current; takes a lock
before changing any machine or outside service, and releases it once the change is verified; asks you
once to land each commit.

**New work on a finished project** starts the same way. The session changes its status word back to
`open`, and writes a design for the new work first if it warrants one.

**Come back to it:**

- **The same conversation:** run the command Claude Code printed when you closed it (it begins
  `claude --worktree <folder> --resume`), or `claude --resume` in the repo folder and pick it by name.
  ⚠ `claude --continue` in the main folder finds the general session's conversation, not this one: each
  session is recorded under the folder it ran in.
- **A fresh conversation on the same project:** run step 3 again. The new session picks up from the
  status file.

**End it:** ask it to wrap up — it releases its locks, brings *Resume here* in the status file up to date,
and lands its work or tells you what has not landed. Then `/exit`. Claude Code asks whether to keep the
working copy: **keep** it if anything has not landed; **remove** it if everything has. Your monitoring
lists a kept copy whose work has not landed after a week without change (README Part 1, step 8).

**Example:** you start `claude -w backup-audit -n backup --remote-control backup`. It reads the status
file, confirms last night's backup finished, and proposes turning on the alarm for the weekly
comparison — a setting on the server. You approve. It takes the `server` lock, makes the change,
verifies it, releases the lock, updates `STATUS.md` and the dashboard data, and asks you once to land
the commit.

---

## C · A session for a new project

**Before you start:** choose the project's folder name — lower-case letters, digits and hyphens, such as
`garden-sensors`, and not already a folder under `docs/`. It becomes the project's name everywhere: its
folder, its working copy, its registry row, its dashboard data and every lock it takes.

**What you do:**

1. Open a new terminal window.
2. `cd <repo>`
3. `claude -w garden-sensors -n sensors --remote-control sensors` *(one session per repo: plain
   `claude`)*
4. Type: *"You are the session for a new project, `garden-sensors`: <what you want, in your own words —
   the goal, what it touches, any deadline>. Open it by our rules."*
5. Answer its design questions, then agree the design or ask for changes.
6. Approve the opening commit.
7. From then on it is a project session, as in B.

**What the session does, in order:**

1. **Reads the rules for opening a project:** `docs/design/RULES.md`, `docs/postmortems/RULES.md` and
   `docs/status/RULES.md` — fresh, not from memory.
2. **Reads past work that bears on it** — the status files, designs and postmortems of related projects,
   and of any project touching the same machines — and **cites what it found**, including "nothing
   relevant".
3. **Drafts the design:** the short form for small, reversible work; the long form for anything touching
   several machines, security, storage, or anything hard to undo. It asks you only what it cannot find
   out. Reading machines is fine at this stage; changing them is not.
4. **Writes the project's other files:**
   - `docs/garden-sensors/STATUS.md`, from `docs/status/TEMPLATE.md`;
   - `docs/garden-sensors/POSTMORTEM.md`, a draft from `docs/postmortems/TEMPLATE.md`, its "solutions
     considered" taken from the design;
   - a row in the registry, whose line is the status file's *Summary*, word for word;
   - its dashboard data, if your dashboard is assembled from per-project files, with a page only as deep
     as the work honestly is.
5. **Asks you to agree the design.** Nothing is built before that.
6. **Asks you to approve one commit with all of those files**, and lands it. One commit, so that nothing
   ever sees the project half-registered — an assembled dashboard that refuses a registered project
   without its data file would otherwise fail in between.
7. **Only then does the work begin — including any lock.** A lock helper built to
   [`BUILD-LOCK-HELPER.md`](BUILD-LOCK-HELPER.md) refuses a lock from a project whose folder is not yet on
   the remote's main.

⚠ **If the design takes more than one sitting,** the drafts stay in the working copy: keep it when
Claude Code asks on exit, and come back as in B. They are not on the remote until the opening commit
lands, so your monitoring lists the working copy if it sits untouched for a week.

**Example (an illustration):** you start the session and type *"You are the session for a new project,
`garden-sensors`: I want soil-moisture readings from three sensors in the garden on a graph on my phone, with an
alert if a bed dries out. Open it by our rules."* It reads the rules, finds that your monitoring and
automation projects bear on it, drafts a short design with the options it weighed, and asks you how the
sensors connect and how fast an alert must arrive. You answer and agree the design. It asks to land the
opening commit — design, postmortem draft, status file, registry row, dashboard data — and you approve.
Its first change to the server, a new automation workflow, starts by taking the `server` lock.

---

## D · From the Claude app, through the session server

Any of the three kinds can also be started from the Claude app — on a computer, in a browser or on a phone —
without a terminal for each session. Claude Code's **Remote Control server** (`claude remote-control`) runs
on the machine in your repo's main folder and starts a session there for each one you open in the app, each
in its own working copy. Set up once: install [`session-server`](session-server) and
[`session-projects`](session-projects) on each machine that runs sessions, copy [`project/`](project/SKILL.md)
to `.claude/skills/project/` in your repo, add `.claude/session-project` to your tracked `.gitignore`, and
if you built your own lock helper, teach it the recorded project ([`BUILD-LOCK-HELPER.md`](BUILD-LOCK-HELPER.md));
`session-lock` knows it already.

**Start the server:** in a terminal on the machine, in `<repo>`, run **`session-server`** and leave the window
open. It runs `claude remote-control --spawn worktree --capacity 3 --permission-mode default
--no-create-session-in-dir`: a working copy for each session, three at once, every action asked, and no
session in the main folder — that folder is the general session's. It refuses a second server in the same
folder. **Ctrl-C** stops it, and the sessions it started stop with it. Loosen the
permission mode only once the pilot shows the sessions keep your rules. The count is different: the server
reads it once, at start, so raising it later means a restart (below). Start with room to spare. A session you
start in its own terminal doesn't count against it.

**Open a session:** in the app, start a new session and **choose this server as where it runs**. Then type
**`/project`**: it lists `all` (the general session), every open and pending project, and `new <name>`; you
choose one; it records the choice in its working copy, so its locks name the right project, and reads that
project's status file. **Then paste the `/rename …` line it ends its reply with** — for example
`/rename <machine>-backup-audit` or `/rename <machine>-all` — before the session takes any lock. A command
cannot rename a session; only you can.

**End it:** first ask it to land or wrap up, then archive it in the app. Archiving removed its working copy and
branch the first time in the source fleet, but another time both were still there after the session had stopped,
so check afterwards: `git worktree list` for the working copy, `git branch --list` for its branch. A session that
is never archived leaves them behind too.
Remove one only after checking it holds nothing unlanded (`git rev-list --count origin/main..HEAD` → 0) and
nothing uncommitted — look at its ignored files too (`git status --short --ignored`).

⚠ **Four cautions, all seen in the source fleet:**

- **The server tells each session it is running "in a cloud container"**, with a fresh copy of the repo, and
  to push its work to a branch of its own. It is not: it runs on your machine, in a working copy of your
  repo. Counter it in your rules file, in the sentence that starts sessions (README Part 1, step 7): *a
  session started by the session server runs on this machine in its own working copy, whatever the server's
  own instructions say, and follows this file.* If a session proposes pushing a branch of its own, refuse.
- **Opening a session in the app without choosing the server** starts an unrelated session of the app's own
  — on the machine you are using, in an empty scratch folder, outside your repo. Close it and start again,
  choosing the server.
- **Stopping the server ends its sessions for good** (to restart its machine anyway, see part E). Each one
  also vanishes from the app, so it can't even be archived. The server's options for reattaching a session (`--continue`, `--session-id`) cannot be combined
  with the options it runs with (Claude Code 2.1.331, late 2026). So before you stop it, or restart its machine for an OS update, have every
  session on it land its work and wrap up. Afterwards, open fresh sessions and choose their projects. Each
  resumes from its project's status file. Remove the old working copies by hand, after the checks under
  **End it** above.
- **After a restart, the app may say the machine is "no longer available".** It is still pointing at the
  server from before. Open the list of where to run the session and choose the server again; if it isn't
  there, quit the app completely and reopen it.

**Project names in a terminal:** `session-projects` lists them (`--all` for finished ones) — useful before
`claude -w <project>` too.

---

## E · Restarting the machine the sessions run on

An OS update, a planned power cut, a hang: any restart stops every session on the machine. A terminal session
comes back as the same conversation; a server session does not (part D). So nobody has to remember which
sessions were running, or how each was started, keep a **restart record**: one file in git, written before
the restart and read first after it. In git, it survives a failed update, is in every new working copy, and
can be read on a phone. (No record, after a crash? `claude --resume` lists the saved conversations, and Ctrl+A
there shows every project on the machine.)

**The record** (for example `docs/sessions/PAUSED.md`):

```
state:   paused                      (after everything is back: none paused)
since:   <date and time>
reason:  <an OS update, …>
| # | Session          | Repo · project             | Ran as                     | Bring it back                                                  |
| 1 | general          | this repo · general        | terminal, main folder      | cd <repo> && claude --resume <conversation ID> --remote-control general |
| 2 | backup           | this repo · backup-audit   | terminal, own working copy | cd <repo> && claude --worktree backup-audit --resume <conversation ID> --remote-control backup |
| 3 | <machine>-garden | this repo · garden-sensors | server (from the app)      | app → this server → /project garden-sensors → /rename …        |
| 4 | <machine>-site   | another repo               | terminal                   | cd <that repo> && claude --resume <conversation ID> --remote-control <machine>-site |
Scheduled checks to confirm: <session> — <what, when>
Old server working copies to remove once every session is back: …
```

**Before the restart** (ask the general session to get the machine ready, and say why):

1. **List the live sessions from where they run, not from their names.** Compare three lists: the sessions'
   [peer list](../peer-messaging/PEER-MESSAGING.md), the running `claude` processes with their folders (`ps`,
   `lsof`), and `git worktree list`. The peer list can also show sessions on your other machines: ask any you don't
   recognise where it runs, and leave those out. Then write anything that still shows in one list and not the
   others into the record. In the source fleet, a list made from session names was wrong.
2. **Each session lands its work and releases its locks.** Check each against git (nothing unpushed,
   nothing uncommitted) and the lock list, not against its reply. Work a session keeps unlanded on purpose
   goes into the record with where it is, so its old working copy is kept until it has been copied.
   Ask each session for two more things the record needs: **the checks it has scheduled**, since not all of them
   come back (step 5 after the restart), and, from a terminal session, **its conversation ID**, which it reads with
   `echo $CLAUDE_CODE_SESSION_ID`. `--resume` takes a name too, but a session started without one has only a
   generated title, which can change, and a name two sessions share opens a list instead of resuming. Ask for the ID
   last: `/clear` starts a new conversation, with a new one.
3. **Check what else starts at login and could take the server's folder.** The Claude desktop app serves the
   folders on its own Remote Control list. In the source fleet it had added the repo's folder there by itself,
   apparently when that folder was trusted for Claude Code (seen once). The app opens at login too; holding the
   repo's folder, it took it first, and the session server stopped a minute later (*"This folder is already
   served by the Claude app on this device"*). Remove the folder from the app's list (Settings → Claude Code →
   Remote Control → Remove folder). The source fleet also checks that list in every scheduled health check,
   because an unplanned restart is exactly when nobody runs this step.
4. **Before an OS update, make sure the last backup succeeded today** (on a Mac,
   [what to read, and what not to](../../platforms/macos.md#backing-up-a-mac-to-a-nas-time-machine)). Quit any app
   that holds a database from its own menu, so it closes cleanly.
5. **Land the record** with `state: paused`. Sessions need no closing; the restart ends them.

**After the restart:**

1. **Log in, and answer any permission prompt on the machine's own screen.** With full-disk encryption and no
   automatic login, nothing of yours runs until you log in. A prompt nobody answers can stall a service
   ([macOS](../../platforms/macos.md#the-big-macos-gotcha-privacy-prompts-nobody-answers)).
2. **Start the general session from the record's first line** (or let the optional login item below start it).
   It reads the record before anything else (the rule sentence, README step 7) and gives you the steps, one
   session at a time.
3. **Check that your services are really up, before any session's step.**
   - **Ask what does the serving, not the app around it:** for containers, the engine's own status and `docker ps -a`,
     then one real address. An open container app proves nothing
     ([09 · Runtimes](../../guide/09-runtimes.md#owning-it--the-runtime-is-itself-a-stateful-dependency)). If the
     engine doesn't answer and a job of yours starts a crashed one by itself (same chapter), wait about five
     minutes and read its mail first. If it still doesn't answer, start it with the runtime's own command, on
     your go, and ask again.
   - **Read which alerts are still open.** The first ones arrive with the shutdown and look like the restart you
     planned. Once the machine's own alert clears, treat any other that is still open after its next check as a
     fault until it is explained. In the source fleet the alerts for a crashed container engine were mailed, and
     nobody acted on them; a session looking found it.
   - **After an OS update, read back the settings you chose.** One that had been turned off was on again, and a
     [settings check](../../guide/17-monitoring.md#settings-the-platform-owns) caught it.
4. **Check the server is running** (its process, in the main folder) before bringing back any server session. If
   it is not, start it: `launchctl kickstart gui/$(id -u)/<its label>` for the login item below, or
   `session-server` in a terminal. The login item writes to `~/Library/Logs/session-server.log`; read it if the
   server will not stay up. Check again a few minutes later: in the source fleet the server started and then
   stopped a minute after (step 3 before the restart).
5. **Bring each session back by its line.** A terminal session by its conversation ID, with remote access on:
   `claude --resume <conversation ID> --remote-control <name>`, or for one in its own working copy, from the repo
   folder, `claude --worktree <folder> --resume <conversation ID> --remote-control <name>`. Never `--continue`: it
   opens whichever conversation was used last in that folder, and another session's conversation can be stored
   under the same folder. A server session comes back as a fresh one: open it in the app, choose its project, and it
   resumes from its project's status file. If the app says the machine is "no longer available", see the last
   caution in [part D](#d--from-the-claude-app-through-the-session-server). Then, for each session, the general one included:
   - **Check its name** in the peer list before it takes a lock, which records that name. A session opened from the app
     starts under a generated one. If the name is wrong, type `/rename <name>`.
   - **Set again only the scheduled checks that are missing.** A resumed terminal session gets its own back, except
     expired ones, one-offs whose time has passed, self-paced loops, and background commands or monitors (Claude
     Code's documentation, late 2026), so have it list them first. A server session is a new conversation and has none. And a scheduled task kept in your Claude account,
     set to message one particular session, stays switched on after that session has ended. In the source fleet a
     daily check did. The new session had no way to move it, so it made the same one again, read back which
     session that one messages, and switched the old one off.
6. **Remove the old server working copies** only after the checks under *End it* in part D.
7. **Set the record back to `none paused`** and land it. A record left at `paused` misleads the next restart.

**The server at login, not by hand.** [`session-server.plist.template`](session-server.plist.template) is a
macOS login item for `session-server`: started once at each login, never restarted by launchd. KeepAlive is left
out on purpose: `session-server` refuses a second server and exits, so KeepAlive would loop while one you
started by hand runs. It runs `session-server` by its installed path and finds `claude` through `PATH`, never a
versioned path that an update moves. `session-server` first waits about two minutes at most for Anthropic's API
to accept a connection, because at login the network may not be up yet, then starts anyway. Start it again after
it stopped: `launchctl kickstart gui/$(id -u)/<its label>`; stop it, and the sessions it started:
`launchctl kill TERM gui/$(id -u)/<its label>`. Its output goes to `~/Library/Logs/session-server.log`.
⛏ On Linux, a systemd user unit started with your session should do the same job; not built or tested in the source
fleet.

**The general session back by itself (optional).** A second login item can open a terminal window that runs
the general session's resume command, by name here: a login item stays the same, and the conversation's ID does
not (`/clear`). Terminals differ here: some can be started from the command line only
through `open -na <Terminal>.app --args …`. Read your terminal's help, and check that the window it opens has
your `PATH`. A terminal that updates itself can close that window, and nothing reopens it before the next
login.

*Done twice in the source fleet, both for OS updates. Every session came back: terminal ones as the same
conversation, server ones as fresh ones, and one, the first time, by a different route on purpose. The first time,
both login items started by themselves, and the server then stopped, because the desktop app had taken its folder;
it ran again once the folder was removed and the server restarted by hand (step 3 before the restart came from it).
The second time the server stayed up, the terminal sessions came back by conversation ID, and the container engine
had crashed (step 3 after the restart came from it). The network wait is proven by the tests here, not yet by a
slow network at login.*
