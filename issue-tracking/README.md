# Issue tracking in GitHub Issues — setup, version 0.1.0001

**For an AI session (or a person) working in one GitHub repo, whose owner has asked it to set up issue
tracking.** It sets up one standard way to track work in GitHub Issues — the same labels, issue forms, rules
and monthly review in every repo that uses it. Everything you need is in this folder.

**Before you start:** if the repo already tracks its work somewhere else — another tracker, or GitHub issues
that don't follow this standard — stop and settle with the owner what happens to it first. That is the repo's
own work; this folder does not cover it.

## Three steps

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
gh label create "regression"          --force --color b60205 --description "Caused by earlier work; a postmortem is due."
gh label create "periodic"            --force --color bfdadc --description "Opened by the periodic job."
gh api -X POST "repos/{owner}/{repo}/milestones" -f title=Later -f description="Only the owner puts issues here."
```

Ask the owner the current release's version and create its milestone the same way (`-f title=1.0`).

**3. Add this paragraph** to each of `CLAUDE.md`, `AGENTS.md` and `GEMINI.md` the repo has (create
`CLAUDE.md` if it has none):

> **Work is tracked in GitHub Issues**, by the standard in `.github/ISSUES.md` (version 0.1.0001). Read it before you
> open, change, claim or close an issue.

**Then** commit and push with the owner's approval, and tell the owner it is set up. A public repo: also ask
the owner to limit who can open issues to collaborators, in the repo's settings under Issues.

## Updating to a newer version

Copy the newer `.github/` files over the old ones — keeping the repo's own lines at the end of
`periodic-tasks.txt` — and run step 2's label commands again.
