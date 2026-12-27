# The lock helper: `session-lock`

> **The tool is beside this file: [`session-lock`](session-lock),** one Python program with nothing to install, and its
> [tests](tests/test_session_lock.py). Part of the setup in [`README.md`](README.md) (Part 1, steps 5 and 6).
> The source fleet's own version has been in daily use for weeks, and its races were run against GitHub. This one was
> written from it for any repo. It passes the same kinds of test against a stand-in for the git host, but has not been
> used in daily work yet.

This page says what the tool does and what it refuses, and why. Read it before you change the tool, or if you would
rather build your own.

The helper is a small command your sessions call to take, release, list and check locks. **It is the
only thing that writes in `locks/`.** Its whole value is that it is the one writer and that it refuses
everything outside its job.

⚠ **Keep your locks in a private repo.** Each lock records the session's name and conversation ID, the computer's name, a
process number and what is being changed, and git keeps every one for good. In a public repo that is a diary of your
machines. The tool also keeps a copy of the repo of its own on each computer, in `~/.cache/session-lock/`.

## What it does

| Command | Does |
|---|---|
| `take <resource> [--project <project>]` | Adds the lock file for this session; `project` defaults to `ALL`. Records the **holder's project** too — see *The holder's project* below |
| `release <resource> [--project <project>]` | Removes this session's own lock file. Of several, each one it can |
| `list` | Shows every current lock, read from the remote |
| `mine` | Shows the locks held in this session's name — run on start, on resume, after a context summary |
| `takeover <resource> [--project <project>]` | Replaces a stale holder's lock with this session's, recording whose it was and why. If the session that took it still runs on this computer, only with a recorded yes from it or the operator |
| `names` | Shows what can be locked |

`session-lock --help` has the exact form of each, the exit codes and the settings. For one change, from start to end:

```sh
session-lock take nas --holder backup-session --changing "the nightly job's start time" --expected-end 18:00
# ... make the change, and check it ...
session-lock release nas --holder backup-session
```

## How it must work

1. **Read the remote's main, never a local copy.** A local checkout can be minutes behind.
2. **Build one commit** on top of that main that adds, changes or removes **exactly one file under
   `locks/`** — without touching any working copy or the main folder. Git can build a commit from a tree
   directly; no checkout is needed.
3. **Check its own commit before pushing**: one file changed, under `locks/`, nothing else. Refuse
   otherwise. This check is what lets the operator give lock commits a standing approval.
4. **Push without force.** The remote accepts a push only if main has not moved since the helper read
   it. If two sessions race, one is accepted; the other is refused, reads main again, and reports the
   lock as held.
5. **Fixed commit-message prefix** (`lock:` / `unlock:`), so lock commits can be filtered out of history.
6. **Time-limit every network call and fail loudly.** Never assume a lock was taken.

## The holder's project

Every lock records the project its holder works on, as well as its name and machine. In this order:

1. a **`--for <project>`** flag, when given;
2. else the **working copy's folder**, when it names a project (`claude -w <project>` gives
   `.claude/worktrees/<project>/`);
3. else the project **`/project` recorded** in that working copy, in `.claude/session-project` — a session
   started by the session server works in a folder the server names, not after a project
   ([`STARTING.md`](STARTING.md) part D, [`project/SKILL.md`](project/SKILL.md));
4. else **`general`** — but only in the main folder, the general session's.

**A working copy that names no project and records none is refused**, never taken for the general session. That holds
for any linked git working copy, wherever it is.
The recorded file is read only inside a working copy; the main folder ignores one.

## What it must refuse

- A resource name not in `locks/README.md`'s list.
- A project that is not an existing project folder, or `ALL`.
- A **holder's project** that has no folder on the remote's main — so a new project's session cannot
  take any lock until its opening commit has landed.
- A working copy with **no project** — its folder names none and nothing is recorded in it.
- A **recorded project** that is not a valid name, or that disagrees with a folder that names a project.
- A second lock on a resource that already has one, **unless** a permission is recorded (from the
  holder, or from the operator).
- Releasing a lock this session does not hold.
- **A lock held in this very name by another session** on this computer: two sessions can have been given one name. It
  says to rename one, or to take the lock over if the other is gone. The tool can tell them apart only if the agent tells
  its commands which session they belong to. Claude Code does (`CLAUDE_CODE_SESSION_ID`, `CLAUDE_PID`); with another agent
  the name alone decides, so there each session needs a name of its own.
- A lock file it cannot read (a hand edit) — report it, never overwrite it. Repair or remove that file with an ordinary
  commit, with the operator's yes.
- A commit when git has no name and address for you: it would make one up from the computer's name.
- Anything when the remote is unreachable — and say so plainly.

## Tests — each with the planted defect that proves it can fail

| Test | Planted defect it must catch |
|---|---|
| An unlisted resource name is refused | the list check removed |
| A second lock without a recorded permission is refused — as a project lock under `ALL`, as `ALL` over a project lock, and as two project locks | the permission check removed |
| Two takes of the same lock at the same moment: exactly one succeeds | a variant that pushes with force (both "succeed") |
| A commit that would change a second file is refused before pushing | a variant that also writes outside `locks/` |
| Releasing another session's lock is refused | the holder check removed |
| An unreachable remote fails loudly and claims nothing | a wrong remote address |
| A lock taken from a working copy records that folder as the holder's project; one whose project is not on main is refused | the holder-project check removed |
| A session-server working copy records the project `/project` wrote there; a record naming no project on main, a malformed record, or one disagreeing with the folder is refused; the main folder ignores a record | the recorded project ignored · the disagreement check removed · the name check on the record removed |
| A working copy that names no project and records none is refused | a fallback to `general` |
| Two takeovers of one stale lock: exactly one succeeds | as the race above |

`tests/test_session_lock.py` holds these and a few more, and `--mutants` builds each defect into a copy of the tool and
shows that a test catches it.

⚠ **A local bare repository can stand in for the git host in fast tests, but it cannot show how the real
host handles two pushes arriving together, its authentication, or its latency.** So run the race once against your own
host, on the name `test`, which the starter page keeps in the list for that: `test_session_lock.py --host <your private
repo's address>`. It pushes about four lock commits to that repo's main.

## Deploying it

1. **The page the tool reads:** copy [`locks-README.md.template`](locks-README.md.template) to `locks/README.md` in your
   repo and fill in your names: lowercase letters and digits, single dashes. If the operator would rather be named than
   called `owner`, change that one line.
2. **The tool:** install it once per machine through your config manager rather than running it from the repo — each
   working copy has its own copy of the repo's files, so a helper run from a working copy could be an older
   version than the one beside it. It needs Python 3.9 or newer, git 2.31 or newer, and macOS or
   Linux. It expects the remote's branch to be `main` and each project to have a folder under `docs/`; both are named at
   the top of the program. Give your computers different names, since a lock tells sessions apart by name and computer.
3. **If `main` is protected** on your git host, lock commits need an exception, or every push is refused.
4. **Try it:** `session-lock take test --holder me --changing "a first try"`, then `list`, then `release`.

⚠ **Then check it is installed — on each machine, with a command (`command -v <helper>`).** A config
manager that installs a folder like `~/.local/bin` from an allow-list skips a file missing from that
list without a word, and git's own ignore files are a separate list. In the source fleet the helper was
added to git's list, never to the config manager's, and sat uninstalled on every machine while its
records said "deployed" — found by chance a day later, while checking something else. Its tests passed
throughout, because they ran it from the repo.
