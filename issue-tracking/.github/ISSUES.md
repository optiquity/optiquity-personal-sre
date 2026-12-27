<!-- issue-tracking standard version 0.1.0006 — copied from the setup folder; change it only by changing the standard (§12). -->
# How this repo tracks work in GitHub Issues — standard version 0.1.0006

This repo tracks its work in GitHub Issues by one standard, the same in every repo that uses it.
**Read this file before you open, change, claim or close an issue.**

## 1. What goes where

- **An issue holds:** a goal, what "done" means, its release and priority, its blockers, the stages it needs,
  links to its files, and — in its comments — the record of the work.
- **Designs, plans, specs and long notes are files in the repo**, linked from the issue. Never paste a design
  into an issue. A plan that covers several issues is one file, linked from each.
- **Each fact lives in one place.** The design file is right about the design; the issue is right about status.
- **Each repo holds its own issues.** There is no combined list. When work here needs work in another repo
  first, open the issue in that repo and mark this one as blocked by it.

## 2. Types — exactly one `type:` label on every issue

| Label | Use it for |
|---|---|
| `type: task` | Work to do: build, change, write, research or set up something. |
| `type: bug` | Something that does not work as intended. |
| `type: decision` | A question only the owner can answer, with options and a recommendation. |
| `type: manual test` | A test only a person or a real device can run. |

A group of issues is a parent `type: task` with the others as its sub-issues.

## 3. Status — exactly one `status:` label on every issue

| Label | Meaning | Issue is |
|---|---|---|
| `status: research` | Finding out what is needed or possible. | open |
| `status: design` | Deciding how; the design file is being written. | open |
| `status: planned` | Ready to start, not started. | open |
| `status: in progress` | Claimed and being worked on now (§6). | open |
| `status: in review` | The work is done and being reviewed. | open |
| `status: testing` | Reviewed; being tested. | open |
| `status: done` | Finished, landed and tested. | closed as completed |
| `status: not planned` | Will not be done. **Owner only.** | closed as not planned |
| `status: duplicate` | Same as another issue, which it links. **Owner only.** | closed as duplicate |

- Change status by swapping the label, never by adding a second one:
  `gh issue edit N --remove-label "status: planned" --add-label "status: in progress"`.
- **An issue with no status label is new** — opened from a form. The next session that sees it gives it a
  type, status, release and priority (§2–§4), or asks the owner if any of them is unclear.

**The only other labels:** `priority:` (§4), `regression` (§8) and `periodic` (§9). **No repo adds labels, types,
statuses or fields of its own** — propose a change to the standard instead (§12).

## 4. Releases and priority

- **Every open issue has a milestone:** the release it ships in — a version such as `1.2` — or `Later`.
- **Only the owner puts an issue in `Later`.** Every other new issue gets a real release when it is opened.
- Each repo numbers its own releases. Periodic issues (§9) have no milestone and no priority.

**Exactly one `priority:` label on every other open issue.** The milestone says when; the priority says how much
that release needs the issue, and so what happens to it if it is not ready when the release is due:

| Label | Meaning | Not ready when the release is due |
|---|---|---|
| `priority: P0` | Required. | The release waits for it. |
| `priority: P1` | Wanted. | It moves to the next release. |
| `priority: P2` | Can wait. | It moves to `Later`. |

- **The owner sets and changes priorities at any time.** A session gives an issue its first priority only
  when it is obvious (§6), and otherwise asks the owner; to change one, it proposes the change to the owner, with
  a reason.
- Change it by swapping the label, never by adding a second:
  `gh issue edit N --remove-label "priority: P1" --add-label "priority: P0"`.
- **When a release is due, the owner decides** what ships and moves the rest. The labels say where each unfinished
  issue goes unless the owner says otherwise; a session moves none itself.
- An issue in `Later` keeps a priority too: how much it will matter once it is given a release.

## 5. Writing an issue

**Title:** at most 80 characters, the outcome in plain words ("Cards print at 300 dpi"), not an activity.

**Body:** these headings, in this order. The issue forms carry them; when you open an issue with `gh` or the
API, write the same headings yourself.

| Type | Headings |
|---|---|
| task | `### Goal` · `### Done when` · `### Stages` · `### Files` · `### Blocked by` |
| bug | `### What happened` · `### Expected` · `### Steps to reproduce` · `### Where` · `### Caused by` |
| decision | `### Question` · `### Options` · `### Recommendation` · `### What it blocks` |
| manual test | `### What to test` · `### How` · `### Expected result` · `### Who or what device` · `### Files` |

**Limits:**
- Goal, Question, What happened: at most 400 characters.
- Done when: a checklist of 1–10 items, each at most 150 characters, each checkable by someone else.
- Stages: a checklist of the stages this issue needs, from §7 — research, design, planning, work and review,
  testing. Tick each when it is passed.
- Files: repo paths, one per line, or `none`.
- Blocked by: `#N` or `owner/repo#N`, one per line, or `none` — and set GitHub's "blocked by" relationship too.
- Caused by: `#N` if the bug comes from earlier work (§8), else `unknown`.
- A comment: at most 2,000 characters. Anything longer is a file, linked.

**How an issue grows:**
- **Comments are the record:** progress, findings, decisions, test results. Do not edit a comment afterwards
  except to fix a typo.
- **The body stays current:** when the goal, "done when" or blockers change, edit the body and add a comment
  saying what changed and why.
- A decision made in a comment is also written into the body or the design file it changes.

## 6. Opening, finding and claiming work

**Before opening an issue,** search for one that exists: `gh issue list --state all --search "<words>"`.

**The owner opens issues freely. A session opens one without asking only when all of this is obvious:**
1. The new work is too large or too different to add to the current issue and finish now. Small work goes
   into the current issue.
2. Its release and priority are clear at once.
3. If it belongs to the current release, it is scheduled right after its blockers.
4. If any of this is unclear, ask the owner before opening it.

Unasked-for new work is scope creep, and scope creep is how projects never finish. When in doubt, ask.

**Ready to start:** open, `status: planned`, in the current release, with a priority, every issue under
"Blocked by" closed. Take P0 first, then P1, then P2:
`gh issue list --label "status: planned" --label "priority: P0" --milestone "<release>"`, then the same with P1
and P2. An issue with no priority is not ready: ask the owner for one (§4).

**Claim before you work:** set `status: in progress` and comment `Claimed by <your session's name>.`
Several sessions may work in one repo at once, **never on the same issue**: never work on an issue another
session has claimed. If you stop before it is done, set the status back and comment why.

## 7. The workflow

Every issue, or group of issues, goes through the same stages, at the points where they fit:

1. **Research** — what is needed or possible.
2. **Design** — technical, and UX/UI where there is one: a design file in the repo, linked.
3. **Planning** — the issues that can run in parallel are grouped, each with its order and blockers.
4. **Work and review** — the work, then a review against the issue's goal and design. Review repeats until
   the reviewer is satisfied — **at most three reviews.** If the third still fails, an architect reassesses
   the design and **the owner decides** what happens next.
5. **Testing** — the "done when" list checked; tests a person or device must run are `type: manual test`
   issues, linked.

**A small issue skips the stages it does not need;** its Stages list says which. If it is unclear which
apply, the owner decides. A project that is not code (writing, a site's content) uses the same stages for its
own work and review.

**Closing as done:** only after the work has landed. Comment with the commit link(s) and how it was tested,
set `status: done`, then close: `gh issue close N --reason completed`. **Closing for any other reason is the
owner's.**

## 8. Regressions and postmortems

- **A bug caused by earlier work** gets the `regression` label and `Caused by #N` in its body.
- **A regression means a postmortem is due:** a file at
  `docs/postmortems/YYYY-MM-DD-<issue number>-<short-name>.md`, from `.github/POSTMORTEM-TEMPLATE.md`,
  linked from both issues.
- A lesson that applies to every repo becomes a proposed change to this standard (§12).

## 9. Periodic work

- **`.github/periodic-tasks.txt` lists this repo's periodic tasks**, one per line:
  `<weekly|monthly|quarterly> | <name> | <what to do>`. The monthly review comes with the setup; a repo may
  add its own lines below it.
- **`.github/workflows/periodic-issues.yml` runs daily on GitHub** and opens `<name> — <period>` when a task
  is due, labelled `periodic`, `type: task`, `status: planned`.
- **Work it like any other issue** and close it with the result. Anything that needs a decision goes to the
  owner.
- **The monthly review** covers every postmortem, and every `regression` issue, open or closed, that no earlier
  monthly review's closing comment lists, whatever month it is from. If no earlier comment lists any, it covers
  them all. If an older review issue is still open, do that one first. Summarise them for the owner with any
  proposed changes, and list the ones covered in the closing comment (issues by number, postmortems by file
  name), so the next review can tell what is new. If there are none, say so there and close the issue. Nothing
  changes without the owner's yes.
- ⚠ GitHub stops scheduled jobs in a **public** repo after 60 days with no repository activity; its
  documentation does not say whether it warns anyone. If a month passes with no periodic issue, turn the job
  back on in the repo's Actions tab.

## 10. Never in an issue or comment — on any repo, private ones included

- Secrets, passwords, tokens, access keys.
- Personal details: email addresses, phone numbers, street addresses, serial numbers, locations and GPS
  positions, paths on personal machines.
- The contents of test-data files — describe them, or link the file, instead.

## 11. Tools

Use `gh` or the GitHub MCP server to change issues; to search them, use the local copy (§13). Quote labels,
which contain spaces. Useful commands:

```sh
gh issue list --label "status: planned" --label "priority: P0" --milestone "1.0"   # ready to start, P0 first
gh issue create --title "…" --label "type: task" --label "status: planned" --label "priority: P1" \
  --milestone "1.0" --body-file body.md
gh issue edit 12 --remove-label "status: planned" --add-label "status: in progress"
gh issue comment 12 --body "Claimed by <session name>."
gh issue close 12 --reason completed --comment "Landed in <commit link>; tested by …"
```

## 12. Changing the standard

**Only the owner approves a change** — a new status, label, type, field or rule. Propose it with a reason,
usually in the monthly review. The standard's version is on this file's first line; the setup folder it came
from holds the current one; its README says how to update this repo.

## 13. The local copy of the issues — read-only

Each checkout keeps a read-only copy of this repo's issues in `.issues/`, made by
[`gh-issue-sync`](https://github.com/mitsuhiko/gh-issue-sync), so tools can search the issues and connect them
with each other and with the code. Git ignores it; graphify, if the repo uses it, indexes it.
Each checkout — each machine, each worktree — has its own.

- **Refresh it at the start of every session.** The session runs this itself; the user never has to:
  ```sh
  [ -d .issues/.sync ] || gh-issue-sync init; gh-issue-sync pull --all --force
  ```
  The first run in a checkout downloads every issue; after that, only what changed.
- **If it fails, tell the user what to do, and carry on without the copy** — read issues with `gh issue list`
  and `gh issue view`:
  - `command not found` — `gh-issue-sync` 0.3.0 is not installed on this machine. Say so; never install it
    yourself.
  - an error naming `read:project` — the user runs `gh auth refresh -h github.com -s read:project` and approves
    it in the browser.
  - `gh` not signed in — the user runs `gh auth login`.
  - anything else — show the user the error.
- **If the user asks how to refresh the copy**, give them the command above.
- **Search it** with graphify if the repo uses it, or with `grep -r "<words>" .issues/open .issues/closed`. The top
  of each file holds the issue's labels, its release, and its parent, blocked-by and blocks links. Comments are not
  copied: read them with `gh issue view <number> --comments`.
- **If the repo uses graphify, check that it reads the copy** after each graph build, once `.issues/open` or
  `.issues/closed` holds a file (with no issues yet there is nothing to check). From the repo root:
  ```sh
  grep -Eq '"source_file": *"([^"]*/)?\.issues/(open|closed)/' graphify-out/graph.json; echo $?
  ```
  `0`: it reads the copy. `2`: there is no graph here yet; check after the next build. `1`: it does not read
  the copy. Tell the user, with the output of `graphify --version`. graphify 0.9.129 reads it with setup step
  4's lines; it misses it when the graph was built with `--code-only`, when an ignore line matches the issue
  files (in `.gitignore`, `.graphifyignore`, or one inside `.issues/`), or, in an older graphify, when
  `!.issues/` cannot bring back a folder that git ignores.
- **It can be behind GitHub.** Before claiming, changing or closing an issue, check it with
  `gh issue view <number>`.
- **Never change it.** Don't edit files in `.issues/`; never run `gh-issue-sync push` or `sync`, which write to
  GitHub, nor `new`, `edit`, `close` or `reopen`, which queue local changes for the next push. Change issues
  only as §11 says. The next refresh erases any local edit.
