# Onboarding — resume here

**You are setting up your personal-SRE repo (`<repo-name>`, role `<role>`).** `bootstrap.sh`
did the first part; this doc is where your AI CLI session picks up. If you're an AI operator
reading this at session start: this is an **open** project — orient from it, then offer the
user the next uncompleted step. Reference the framework's `GETTING-STARTED.md` and `guide/`
(read-only reference at `<framework-dir>`) for the how/why.

## What bootstrap already did ✅
- Detected the platform + checked hard-core prerequisites.
- Created/cloned (or found) this **private** repo and seeded it (UNCOMMITTED, never overwriting
  an existing file) with:
  - `.gitignore` (keeps secrets out of git from the first commit)
  - `.chezmoiroot` + `home/.chezmoiignore` (chezmoi applies `home/` and nothing else, so this repo's
    own documents never land in your home folder; not added to a repo that already held chezmoi files)
  - `CLAUDE.md` (your rules file — the operator's guardrails; step 2 fills in what only you know)
  - `PROJECTS.md` (the registry, with this onboarding project)
  - `PLAYBOOK.md` (the layered entrypoint — start of every session)
  - `docs/design/` + `docs/postmortems/` + `docs/status/` (the design-pass, postmortem and status-file
    practices: rules + templates)
  - `docs/onboarding/DESIGN.md` + `POSTMORTEM.md` + `STATUS.md` (this project's own design doc,
    postmortem draft and status file, created at open, as the practice requires)
  - `docs/peer-messaging/PEER-MESSAGING.md` (+ a `.gitignore` line for the peer logs)
  - `scripts/grep-guard.sh` + `scripts/pre-commit.hook` (a scan for known kinds of keys, tokens and passwords;
    git runs it before each commit in this clone, unless bootstrap said it could not turn it on)
  - in `home/`, the programs in `dot_local/bin/` and their settings in `dot_config/fleet-monitoring/` (they say what
    is out of date, check this computer's health and make a backup. Step 4 installs them; nothing runs before you
    start it. Where bootstrap said it did not add them, it also said how to: do that before step 5)
  - `docs/onboarding/PLAN.md` (this file)

## Next steps ⬜ (operator: propose these one at a time, pausing for approval on anything material)

Put ✅ in front of a step when it is done, and say so in `STATUS.md`: the next session has nothing else to go by.
*(Optional)* steps can wait: write in `STATUS.md` which ones do.

1. **First commit.** Review the seeded files. Check that git ignores secrets:
   `git check-ignore .env .netrc id_ed25519 api-token.txt` must print all four names. Then make the
   initial commit and push it (governed: show the user what will be committed, get approval — Rule 2).
   This is the first exercise of the loop. Before it commits, git runs the scan for secrets: about ten
   seconds the first time, while the scan proves itself, and a second or two after that. To scan the whole
   repo at any time: `bash scripts/grep-guard.sh --secrets`. It knows the usual shapes of a key or a
   password, not every secret, so the ignore list and your own eyes still come first.
2. **The rules, and how much you may do unasked.** In `CLAUDE.md`, write what this repo is, and list each computer by
   its role, never its name: the placeholders at the top. Without a status page, delete rule 51, its row in the table
   and its line under *File scope*. The other `<…>` words describe a form and stay as they are. Go through the rules
   with the user, and show them where things stand: the registry (`PROJECTS.md`) and its status words, the playbook, and
   this project's four files. Recommend a permission preset for this role (cautious, standard or trusting:
   `guide/10-permissions.md`). With their ok, copy `<framework-dir>/skeleton/settings/settings.<preset>.json` to
   `.claude/settings.json` in this repo, which Claude Code reads for every session here, and commit it. Even *trusting* never lets a push, a deletion or a new service
   through unasked. **Write the answers so far into `docs/onboarding/DESIGN.md`** (short form): role, preset, and
   later the MCP choices are this project's decisions. Add to `docs/onboarding/POSTMORTEM.md` as things happen, not
   at the end.
3. **Secrets.** Go through `.gitignore` and `home/.chezmoiignore`, and add the credential files this
   user's own tools write. Set up the platform secret store, and a runtime secrets file if needed
   (`.env`/shell env) — `guide/06-secrets.md`. Confirm the zero-secrets-in-git invariant. NEVER put
   a secret in a tracked file.
4. **Config manager (chezmoi).** Install it. If the folder that `chezmoi source-path` prints already exists,
   stop and ask: `chezmoi init` would keep that source and say nothing. Otherwise make this repo its source:
   `chezmoi init <address>`, with the address `git remote get-url origin` prints here. It clones what you
   pushed into chezmoi's own folder. Set the role in chezmoi's own settings on this computer,
   `~/.config/chezmoi/chezmoi.toml` (`skeleton/chezmoi.toml.example` shows how). If this repo has a
   `.chezmoiroot` file, settings go in `home/` (`home/dot_zshrc` becomes `~/.zshrc`), and `chezmoi managed` lists
   the tools bootstrap put there. If it has none, they go at the top of the repo. To take in a setting you already
   have, add it to **this** clone, not to chezmoi's: `chezmoi --source <this folder> add ~/.zshrc`.
   **Every change then goes the same way:** edit it in this repo, never the copy in the home folder; commit and push;
   `chezmoi update --apply=false` fetches it; `chezmoi diff` shows it; with approval, `chezmoi apply`. If chezmoi
   says a file *has changed since chezmoi last wrote it*, someone edited the copy: `chezmoi diff` shows how, and the
   user decides which one to keep. Explain the dev-clone → prod-source → pull+apply flow (`guide/05-chezmoi.md`). Do
   not apply to the machine without a diff + approval. The first apply puts the tools in `~/.local/bin` and their
   settings in `~/.config/fleet-monitoring`. If the diff changes or removes anything that is there already, stop:
   that needs a copy first (Rule 4) and the user's decision.
5. **What is out of date here, and is anything wrong?** Both of these only read and print, the first for up to a
   minute: `~/.local/bin/fleet-update-check --dry-run` and `~/.local/bin/fleet-local-check --dry-run`. Go through the
   list with the user: update now, later or never (Rule 11). A *later* or a *never* goes into
   `fleet-update-decisions.conf`, with its reason and a date to look again: without a date it holds nothing. A program
   listed as UNREGISTERED goes into `fleet-binaries.conf`, as `local` if an app put it there and updates it. Both
   files are in this repo, under `home/`, in `fleet-monitoring/`. One error is expected near the top until step 7: the
   daily security check isn't scheduled yet.
6. **A backup, and one file back from it.** Ask which folders the user could not replace, and which disk or share to
   copy them to; make a folder for the archives there. Fill in `fleet-backup.conf` (beside the two files above), and
   bring it over as in step 4. Run `~/.local/bin/fleet-backup --dry-run`, and with their ok the same without
   `--dry-run`: it copies, restores the copy into a scratch folder and compares every file. Then let the user see it:
   `mkdir ~/restored && tar -xzf <archive> -C ~/restored`, open a file, which is under its full path in there, and
   delete `~/restored`. Say plainly what this is not: not encrypted, and not safe from a fire if that disk is in the
   same building (`guide/examples/B21-offsite-backup-to-cold-storage.md`). **No second disk yet?** `same-disk | yes`
   makes a copy that undoes a mistake and dies with the disk: do it, and write in `STATUS.md` that a real one is still
   to come.
   ⚠ Until step 7 nothing repeats the backup, and nothing notices that it stopped.
7. **Mail and a schedule** *(optional)*. Without them the tools speak only when asked.
   - The mail password is a secret: `install -m 600 <framework-dir>/skeleton/monitoring/mail.env.template
     ~/.config/fleet-monitoring/mail.env`, and the **user** types it into that file, not into this conversation. Then
     `~/.local/bin/fleet-mail --kind Report --source Test --text hello --body "it works"`.
   - Prove an alert, with a check that must fail, kept apart from the real ones:
     ```sh
     echo 'command | alarm test | false' > /tmp/alarm.conf
     FLEET_LOCAL_CHECK_STATE=/tmp/alarm.state ~/.local/bin/fleet-local-check --config /tmp/alarm.conf
     ```
     The email must arrive. Then delete the two files.
   - Turn on the `backup` line in `local-checks.conf` (in this repo, brought over as in step 4), so a backup
     that fails or stops is noticed. After the first weekly digest, turn on the `updates` line too: it turns red when
     an update has waited past its limit.
   - With approval (Rule 1), the schedules: on macOS
     `<framework-dir>/skeleton/monitoring/bootstrap-monitoring.sh --timers-only`; on Linux, timers of your own
     (`platforms/linux.md`). On a Mac, run the backup once from its timer while the user is at the screen, as that
     script says: macOS may ask whether it may read a folder, and nobody is there to answer at night.
8. **MCP** *(optional)*. Configure the external capabilities the user needs (GitHub, filesystem)
   from the templates — no tokens in committed config, filesystem scopes limited
   (`guide/11-mcp.md`).
9. **A second computer** *(optional)*. SSH keys (key-only, no passwords) + a private mesh (Tailscale) + record the
   access edges (`guide/08-networking.md`). ⚠ **Before it applies this repo,** decide which files it should get: it
   would receive this computer's tool settings too, over any of its own. The health and update tools belong on one
   computer, the one that is always on. Keep them off the others with a condition on the role in
   `home/.chezmoiignore`, as the example at its end shows. `fleet-backup` can run on each: every computer keeps, and
   deletes, only its own archives.
10. **First real project.** Open something the user is actually doing as a project: a design agreed
   before the work, a postmortem draft and a status file (`docs/design/RULES.md`, `docs/status/RULES.md`)
   with its row in `PROJECTS.md` — to exercise the whole loop end to end. Pick something bigger than one
   setting: `guide/04-structure.md` says what is too small to be a project.
11. **Check the whole.** You pause before every material action. `bash scripts/grep-guard.sh --secrets` finds nothing.
   A change to a setting goes edit → commit → push → apply → verify, and nobody edits the computer by hand. The user
   has opened a file that came back from their own backup. `PROJECTS.md` says what is going on without anyone
   reciting it.
12. **Close onboarding.** Finish `docs/onboarding/POSTMORTEM.md`: what went wrong, and what would have shown it sooner.
   Flip this project to `resolved` in its `STATUS.md` and in `PROJECTS.md`, and offer the next thing: a status page
   (`guide/04-structure.md`), or the next project.

## Notes
- **This repo is yours** — edit freely. The framework at `<framework-dir>` is a **read-only
  reference**; never edit it.
- The fastest way through the steps is to let the operator drive conversationally
  (the Tier-3 prompt in the framework's GETTING-STARTED.md) — that's what this hand-off enables.
