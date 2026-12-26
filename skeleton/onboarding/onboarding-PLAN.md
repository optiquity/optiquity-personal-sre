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
  - `CLAUDE.md` (your rules file — the operator's guardrails; filled for this repo/role)
  - `PROJECTS.md` (the registry, with this onboarding project)
  - `PLAYBOOK.md` (the layered entrypoint — start of every session)
  - `docs/design/` + `docs/postmortems/` + `docs/status/` (the design-pass, postmortem and status-file
    practices: rules + templates)
  - `docs/onboarding/DESIGN.md` + `POSTMORTEM.md` + `STATUS.md` (this project's own design doc,
    postmortem draft and status file, created at open, as the practice requires)
  - `docs/peer-messaging/PEER-MESSAGING.md` (+ a `.gitignore` line for the peer logs)
  - `docs/onboarding/PLAN.md` (this file)

## Next steps ⬜ (operator: propose these one at a time, pausing for approval on anything material)

Put ✅ in front of a step when it is done, and say so in `STATUS.md`: the next session has nothing else to go by.

1. **First commit.** Review the seeded files. Check that git ignores secrets:
   `git check-ignore .env .netrc id_ed25519 api-token.txt` must print all four names. Then make the
   initial commit and push it (governed: show the user what will be committed, get approval — Rule 2).
   This is the first exercise of the loop.
2. **Read the rules.** Confirm `CLAUDE.md` matches how the user wants you to behave; adjust the
   permission posture (cautious/standard/trusting — `guide/10-permissions.md`) for this role.
   **Fill `docs/onboarding/DESIGN.md` (short form) with the user's answers.** Roles, posture and
   MCP choices are this project's decisions, and the design doc is where they live. Append to
   `docs/onboarding/POSTMORTEM.md` as things happen, not at the end.
3. **Secrets.** Go through `.gitignore` and `home/.chezmoiignore`, and add the credential files this
   user's own tools write. Set up the platform secret store, and a runtime secrets file if needed
   (`.env`/shell env) — `guide/06-secrets.md`. Confirm the zero-secrets-in-git invariant. NEVER put
   a secret in a tracked file.
4. **Config manager (chezmoi).** Install it. If the folder that `chezmoi source-path` prints already exists,
   stop and ask: `chezmoi init` would keep that source and say nothing. Otherwise make this repo its source:
   `chezmoi init <address>`, with the address `git remote get-url origin` prints here. It clones what you
   pushed into chezmoi's own folder. Set the role in the config data
   (`skeleton/chezmoi.toml.example`). If this repo has a `.chezmoiroot` file, settings go in `home/`
   (`home/dot_zshrc` becomes `~/.zshrc`), and `chezmoi managed` lists nothing until you add the first one. If it
   has none, they go at the top of the repo. To take in a setting you already have, add it to **this** clone, not to
   chezmoi's: `chezmoi --source <this folder> add ~/.zshrc`. Then commit and push it, and `chezmoi update` applies
   it like any other change. Explain the dev-clone → prod-source → pull+apply flow
   (`guide/05-chezmoi.md`). Do not apply to the machine without a diff + approval.
5. **MCP (optional).** Configure the external capabilities the user needs (GitHub, filesystem)
   from the templates — no tokens in committed config, filesystem scopes limited
   (`guide/11-mcp.md`).
6. **Multi-node (optional).** If >1 node: SSH keys (key-only) + a private mesh (Tailscale) +
   record the access edges (`guide/08-networking.md`).
7. **First real project.** Track something the user is actually doing as a project in
   `PROJECTS.md` with a plan doc — to exercise the whole loop end to end.
8. **Close onboarding.** When the above are done, flip this project to `resolved` in
   `PROJECTS.md`.

## Notes
- **This repo is yours** — edit freely. The framework at `<framework-dir>` is a **read-only
  reference**; never edit it.
- The fastest way through steps 2–7 is to let the operator drive conversationally
  (the Tier-3 prompt in the framework's GETTING-STARTED.md) — that's what this hand-off enables.
