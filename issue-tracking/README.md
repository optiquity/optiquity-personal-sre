# Issue tracking in GitHub Issues — setup, version 0.1.0006

**For an AI session (or a person) working in one GitHub repo, whose owner has asked it to set up issue
tracking.** It sets up one standard way to track work in GitHub Issues — the same labels, priorities, issue forms,
rules and monthly review in every repo that uses it, and a read-only local copy of the issues for searching.
Everything you need is in this folder.

**Why it exists.** The source fleet first designed its own way of tracking work in files, over about six weeks. It was
dropped when the main reason for files turned out to be a limit that GitHub had lifted a month before, unnoticed.
Issues could do the job: no tracker to build, links between issues kept by GitHub, and use from a phone. The files'
best points, reading offline and searching, come back with the local copy.

**When to use it:** in any repo, code or not, whose owner decides to. **When not to:**

- beside another tracker, or beside a queue in a `STATUS.md`. A fact kept in two places is soon wrong in one
  ([`guide/04-structure.md`](../guide/04-structure.md#where-a-project-stands--its-status-file));
- outside GitHub;
- if you must be able to change issues offline. The local copy is for reading, and it is not a backup.

**What is proven, and what isn't.** One repo uses it, a small web app. Its own session installed it and has updated it in
place since. The job that opens the periodic issues has run for real: it opened its issue and made no duplicate. That
first run also showed that the monthly review asked for the wrong month, since corrected. **Not yet seen:** a completed
monthly review, two sessions wanting the same issue, a repo that had issues before, and use by anyone else.

**Before you start:** if the repo already tracks its work somewhere else — another tracker, or GitHub issues
that don't follow this standard — stop and settle with the owner what happens to it first. That is the repo's
own work; this folder does not cover it.

## Four steps

Run them at the root of the repo's working copy, with `gh` signed in with write access (`gh auth status`).

**1. Copy the `.github/` folder** from this folder into the repo:

```sh
tmp=$(mktemp -d) && gh repo clone optiquity/optiquity-personal-sre "$tmp/std" -- --depth 1
src="$tmp/std/issue-tracking/.github"
(cd "$src" && find . -type f) | while read -r f; do
  f=${f#./}
  if [ -e ".github/$f" ]; then echo "KEPT the repo's own: .github/$f"
  else mkdir -p ".github/$(dirname "$f")" && cp "$src/$f" ".github/$f" && echo "copied: .github/$f"; fi
done
```

It works whether or not the repo already has a `.github/` folder: it adds the files and never overwrites
one. For each `KEPT` line, show the owner the repo's file and this folder's, and do what they decide.
It brings: `ISSUES.md` (the rules), four issue forms, the periodic-tasks list and its daily job, and a
postmortem template.

**2. Create the labels and the `Later` milestone on GitHub.** In a new repo, first delete GitHub's default
labels — no issue uses them yet:

```sh
for l in bug documentation duplicate enhancement "good first issue" "help wanted" invalid question wontfix; do
  gh label delete "$l" --yes 2>/dev/null; done
```

Then:

```sh
gh label create "type: task"          --force --color 1d76db --description "Work to do: build, change, write, research or set up something."
gh label create "type: bug"           --force --color d73a4a --description "Something that does not work as intended."
gh label create "type: decision"      --force --color 5319e7 --description "A question only the owner can answer."
gh label create "type: manual test"   --force --color 0e8a16 --description "A test only a person or a real device can run."
gh label create "status: research"    --force --color c5def5 --description "Finding out what is needed or possible."
gh label create "status: design"      --force --color c5def5 --description "Deciding how; the design file is being written."
gh label create "status: planned"     --force --color fbca04 --description "Ready to start, not started."
gh label create "status: in progress" --force --color f9d0c4 --description "Claimed and being worked on now."
gh label create "status: in review"   --force --color f9d0c4 --description "The work is done and being reviewed."
gh label create "status: testing"     --force --color f9d0c4 --description "Reviewed; being tested."
gh label create "status: done"        --force --color 0e8a16 --description "Finished, landed and tested."
gh label create "status: not planned" --force --color cfd3d7 --description "Will not be done (owner only)."
gh label create "status: duplicate"   --force --color cfd3d7 --description "Same as another issue, which it links (owner only)."
gh label create "priority: P0"        --force --color d93f0b --description "Required: its release waits for it."
gh label create "priority: P1"        --force --color fbca04 --description "Wanted: if not ready, it moves to the next release."
gh label create "priority: P2"        --force --color c2e0c6 --description "Can wait: if not ready, it moves to Later."
gh label create "regression"          --force --color b60205 --description "Caused by earlier work; a postmortem is due."
gh label create "periodic"            --force --color bfdadc --description "Opened by the periodic job."
gh api -X POST "repos/{owner}/{repo}/milestones" -f title=Later -f description="Only the owner puts issues here."
```

Ask the owner the current release's version and create its milestone the same way (`-f title=1.0`).

**3. Add this paragraph** to each of `CLAUDE.md`, `AGENTS.md` and `GEMINI.md` the repo has (create
`CLAUDE.md` if it has none):

> **Work is tracked in GitHub Issues**, by the standard in `.github/ISSUES.md` (version 0.1.0006). Read it before you
> open, change, claim or close an issue. At the start of each session, refresh the read-only local copy of the
> issues with `[ -d .issues/.sync ] || gh-issue-sync init; gh-issue-sync pull --all --force`; if it fails, tell
> the user what section 13 of that file says to do.

**4. Set up the read-only local copy of the issues.** It needs
[`gh-issue-sync`](https://github.com/mitsuhiko/gh-issue-sync) 0.3.0, a third-party tool that copies a repo's issues
into Markdown files, on this machine (`gh-issue-sync --version`), and `gh` signed in with the `read:project`
permission (`gh auth status`). This setup never installs either: if one is missing, tell the owner what section 13
of `.github/ISSUES.md` says. Then:

```sh
add() { [ -f "$2" ] && [ -n "$(tail -c1 "$2")" ] && echo >> "$2"; grep -qxF -- "$1" "$2" 2>/dev/null || echo "$1" >> "$2"; }
add '.issues/' .gitignore; add '!.issues/' .graphifyignore; add '.issues/.sync/' .graphifyignore
add '!.issues/open/*' .graphifyignore; add '!.issues/closed/*' .graphifyignore
[ -d .issues/.sync ] || gh-issue-sync init; gh-issue-sync pull --all --force
```

The first `add` keeps the copy out of git. The other four matter only if the repo uses graphify, a tool that
indexes a repo for searching: they let it index the issues but not the tool's own second copy of each one
(tested with graphify 0.9.129). The `!.issues/` line names the folder itself: a `!` for a file inside a folder
`.gitignore` excludes brings nothing back. The `!.issues/open/*` and `!.issues/closed/*` lines keep every issue
in even when another line, such as a pattern for archived files, matches its name. A graphify that cannot reach
past `.gitignore` at all indexes no issues, so if the repo uses graphify, run the check in section 13 of
`.github/ISSUES.md` after its next graph build. Running the lines again changes nothing. The last line builds
the copy in `.issues/`; each checkout — each machine, each worktree — builds its own, and every session
refreshes it at its start.

**Then** commit and push with the owner's approval, and tell the owner it is set up. A public repo: also ask
the owner to limit who can open issues to collaborators, in the repo's settings under Issues.

## Updating to a newer version

**1. Bring in the newer files.** Step 1 above never replaces a file, so on a repo that has the standard already it brings
nothing. This does, from any version, at the root of the repo's working copy with nothing uncommitted in `.github/`:

```sh
tmp=$(mktemp -d) && gh repo clone optiquity/optiquity-personal-sre "$tmp/std"
std="$tmp/std"; dir=issue-tracking/.github
(cd "$std/$dir" && find . -type f) | while read -r f; do
  f=${f#./}; new="$std/$dir/$f"; mine=".github/$f"
  if [ ! -e "$mine" ]; then mkdir -p "$(dirname "$mine")" && cp "$new" "$mine" && echo "added:    $mine"
  elif cmp -s "$new" "$mine"; then echo "same:     $mine"
  elif git -C "$std" rev-list --objects HEAD -- "$dir/$f" | grep -q "^$(git hash-object --no-filters "$mine") "; then
    cp "$new" "$mine" && echo "replaced: $mine"
  else echo "YOURS:    $mine - compare it with $new"; fi
done
```

It replaces a file only if the repo's copy is exactly what some earlier version of this folder had, so nothing of the
repo's own is lost. **A `YOURS` line needs a look** (`diff` the two files it names):

- `periodic-tasks.txt`: take the new file, then add the repo's own lines at its end again.
- A file the repo had before the standard, or changed since: show the owner both, and do what they decide. If they keep
  theirs, write that down in the commit message, so that the next update isn't a puzzle.

An `added` file may be one that the repo had removed on purpose: then remove it again. `git diff` and `git status` show all
that changed.

**2. Run step 2's label commands again.**

**3. Replace the step 3 paragraph** in `CLAUDE.md`, `AGENTS.md` and `GEMINI.md` with the current one, and run step 4.

**4. Do what the list below says** for each version newer than the repo's old one. Then commit and push with the owner's
approval. A repo not yet updated keeps working as it was.

**What each version changed:**
- **0.1.0002** — the read-only local copy of the issues: step 4, the paragraph's last sentence, and section 13
  of `ISSUES.md`.
- **0.1.0003** — graphify reads every issue in the local copy, and a session checks that it does: two lines and
  their explanation in step 4, and one point in section 13 of `ISSUES.md`.
- **0.1.0004** — the monthly review covers everything no earlier review listed, not only the current month: its
  line in `periodic-tasks.txt` and its point in section 9 of `ISSUES.md`. Replace the old line; with both, two
  reviews open each month. If a review issue is already open, replace its Goal with the new line's text and add
  a comment saying the standard changed (section 5 of `ISSUES.md`).
- **0.1.0005** — a priority on every open issue: three labels in step 2, section 4 of `ISSUES.md`, and small
  changes in its sections 1, 3, 6 and 11. After step 2's label commands, list the open issues that still need one:
  ```sh
  gh issue list --state open --limit 1000 --json number,title,labels,milestone --jq '.[]
    | select([.labels[].name] | any(startswith("priority:") or . == "periodic") | not)
    | "#\(.number)  \(.milestone.title // "no milestone")  \(.title)"'
  ```
  Go through them with the owner: suggest a priority for each, with a reason, and set what the owner decides.
- **0.1.0006** — these update steps: which files to replace, which to leave and which to ask about. No rule, label or form
  changed.
