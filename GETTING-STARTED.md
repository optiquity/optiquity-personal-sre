# Getting started

This walks you from zero to a working personal-SRE setup. Read the first two sections before
you do anything — they explain **where you're supposed to work** (a common point of confusion)
and **the fastest path**.

---

## First: the two-repo model (read this)

**This repo — `optiquity-personal-sre` — is a read-only REFERENCE. You do not edit it or commit
to it.** It's the framework: the guide, the templates, the tools.

**Your work happens in YOUR OWN private repo**, which the setup creates for you. That repo holds
your actual dotfiles, configs, project registry, and status — with references to your machines
and accounts, so it is **private, always**.

```
  optiquity-personal-sre   (this repo — READ-ONLY reference; adopt FROM it)
          │  bootstrap / setup creates ↓
  <your-name>/personal-sre (YOUR private repo — where ALL your work happens)
```

If you ever find yourself editing a file inside this framework repo, stop — that change belongs
in your own repo. (More: `guide/01-concepts.md` → "The two-repo model".)

---

## Getting the framework

Everything below assumes you have this repo locally. It is public, Apache-2.0:

```sh
git clone https://github.com/optiquity/optiquity-personal-sre.git
cd optiquity-personal-sre
```

You never edit or commit to it — it stays a read-only reference. Your work happens in **your own
repo**, which the setup creates (the two-repo model above).

## The fastest path (Tier 3): let the AI CLI do it — recommended ⭐

Because this framework is AI-CLI-driven, the quickest setup is to **let the operator set it up
for you** — installing prerequisites, creating your repo, wiring everything — pausing for your
approval at each material step.

**How:**
1. Install an AI coding CLI (Claude Code is the reference — see your platform spoke below) and
   sign in to its account/subscription.
2. Open it **in the folder that will hold your repos**, such as `~/Developer`. It fetches this
   framework if you don't have it yet, and creates or clones *your* private repo beside it.
3. **Paste the prompt below.** Answer its questions and approve its steps.

> **Two-repo reminder:** when the prompt says "your repo," that's **your own private repo**,
> which the operator creates — not this framework repo (which stays a read-only reference).

**The prompt (copy the whole block):**

```
You are helping me adopt the "personal-SRE framework" on this machine. Act as the operator
described in that framework: do the mechanical work, but PAUSE for my explicit approval before
any material or version-control action (creating a repo, committing, pushing, applying config,
bootstrapping a service, installing software). Reads and drafts are free; changes are gated.

Work through these phases with me, one at a time, confirming before moving on:

0. GET THE FRAMEWORK. It is public: https://github.com/optiquity/optiquity-personal-sre
   Look for a clone on this machine, and bring it up to date (git pull --ff-only). If there is
   none, ask me where to put it and clone it there, beside my own repo and never inside it. Then
   read its README.md, GETTING-STARTED.md and
   guide/00 to 03 before going on. It is a read-only reference: never edit it.

1. ORIENT. Ask me: my git host + username; whether this is single- or multi-node; this
   machine's role (workstation/server/nas/other); my OS. Then tell me which platform spoke
   applies and summarize the hard requirements (git + a git host account, an AI CLI + account,
   a config manager (chezmoi), a secret store) and the recommended tools (Node.js among them,
   which many MCP servers need).

2. REPO. Create (or clone) MY OWN private repo — this is where all my work lives. Confirm the
   repo name + local directory with me. Then read the framework's bootstrap.sh, tell me what it
   will add, and with my ok run it on my clone, giving every answer as an option:
     <framework folder>/bootstrap.sh --no-create-repo --dir <my clone> --repo-name <name> \
       --role <role> --git-host <my git host> --git-user <me>
   It adds an ignore list for secrets, the rules file, the project registry, the playbook, the
   design, postmortem and status templates, a home/ folder for my settings, and this setup's own
   plan. It overwrites nothing and commits nothing. Show me what it kept and any warning it gave.

3. RULES FIRST. Fill in the rules file it added (CLAUDE.md; for Codex, make AGENTS.md from
   skeleton/AGENTS.md.template) for my repo and role — in ROLES and PLACEHOLDERS, never
   hard-coding machine names. These rules govern everything you do next, including your approval
   gates. Show it to me and get my ok. Write my answers so far into docs/onboarding/DESIGN.md and
   mark step 1 done in docs/onboarding/PLAN.md. Make the initial commit and push it (with my
   approval). Then have me reopen you in my repo's folder, so the rules load by themselves from
   now on, and carry on from docs/onboarding/PLAN.md.

4. STRUCTURE. Show me the project registry (PROJECTS.md), the playbook, and docs/onboarding: this
   setup's plan, design, status file and postmortem. Explain the status words. Keep those files
   up to date as we go, and offer a status dashboard later (guide/04-structure.md).

5. PERMISSIONS. Recommend a permission preset for my role (cautious/standard/trusting) and help
   me apply it to the CLI settings. Explain that even "trusting" never auto-approves pushes,
   deletes, deploys, or service bootstraps.

6. SECRETS. Go through the two ignore files with me (.gitignore and home/.chezmoiignore) and add
   the credential files my own tools use. Set up my secret store for the platform, and a runtime
   env file if needed. Confirm the "zero secrets in git" invariant. Never put a secret in a
   tracked file.

7. CONFIG MANAGER. Help me install and initialize chezmoi against my repo: set my node's role and
   non-secret data (from chezmoi.toml.example), and explain the dev-clone -> prod-source ->
   pull+apply flow. My settings go in home/, the only folder chezmoi reads. Do NOT apply anything
   to the machine without showing me the diff + approval.

8. (OPTIONAL) MCP: ask which external capabilities I need (git host, filesystem, ...) and help me
   configure them from the templates — no tokens in committed config, filesystem scopes limited.

9. (OPTIONAL) NETWORKING, if multi-node: help me generate an SSH key (key-only, no passwords),
   set up the private mesh (Tailscale), and record the SSH access edges I actually need.

10. FIRST PROJECT. Help me track one real thing I'm working on as a project in the registry with
    a plan doc — to exercise the whole loop.

11. VERIFY. Confirm: you pause before material actions; a secret-scan of my repo finds nothing; a
    config change flows edit->commit->apply->verify without hand-editing the machine; the
    registry answers "what's going on" without me reciting it.

Throughout: use the framework's guide/ sections as your reference for the WHY, and the
platforms/<os>.md spoke for the HOW. When a step is version-control or material, describe
exactly what you'll do and wait for my go. Start with phase 0 now.
```

**Notes:**
- **Claude-first.** The prompt uses Claude Code conventions. For **Codex**, two swaps: the rules
  file is `AGENTS.md`, and permission/MCP config lives in `~/.codex/config.toml` (see
  `skeleton/mcp/codex.mcp.toml`). Where an equivalent isn't obvious, tell the operator to "adapt
  here" — `guide/` is CLI-agnostic. (Config-location table: `guide/12-agents-skills.md`.)
- **The operator honors the gates from step 3 on** — because the first real thing it does is put
  the rules in place. It won't push, apply, or create remote artifacts without your go.

Prefer to run things yourself, or want to understand the machinery? Use **Tier 2**
(`bootstrap.sh`, below) or **Tier 1** (by hand: [guide 18](guide/18-setup.md)). All three reach the same place.

---

## Requirements

Set these up first (or let the AI path / `bootstrap.sh` help). Full detail:
`guide/07-tools-requirements.md`.

### Hard — single node
| Requirement | Why | Notes |
|---|---|---|
| **git + a git host account** (e.g. GitHub) | source of truth | you'll create a private repo |
| **An AI coding CLI + account** | the operator | Claude Code = reference; needs an Anthropic (or your provider's) account/subscription |
| **A config manager — chezmoi** | renders the repo onto the machine | `guide/05-chezmoi.md` |
| **A secret store** (OS keychain / vault) | runtime secrets, zero-in-git | `guide/06-secrets.md` + your platform spoke |

### Recommended
| Tool | Why |
|---|---|
| **GitHub CLI (`gh`) + GitHub auth** | lets setup create your repo + lets the operator manage repos/PRs. **The more permission you grant the token, the more the operator can do once you approve** — a read-only token means it drafts and you push; a token that can create repos / merge PRs means it does those itself after your yes. The rules make it ask; the token decides how far a mistake could reach. Same convenience-vs-blast-radius trade-off as the permission presets (`guide/10-permissions.md`). Grant deliberately. |
| **A backup target** | governance requires "back up before apply" (Rule 4). Decide where — a local dir, an external disk, a NAS — before you apply config. |
| **`jq`** | JSON parsing (handy with `gh` and scripts). |
| **Node.js + npm/npx** | many **MCP servers** launch via `npx` (others are native binaries or Docker — e.g. GitHub's official server). The reference AI CLI installs natively and does not need it. |
| **Python 3** | the monitoring starter tools are Python — standard library only, no packages to install. (The website deploy script is bash.) |

### Hard — only if multi-node
| Requirement | Why |
|---|---|
| **A private mesh (Tailscale)** | nodes reach each other privately (`guide/08-networking.md`) |
| **SSH with keys** | remote admin, config pull — key-only, no passwords |

### Optional — add per project
- **MCP servers** (high value): each is a **capability grant** — enable only what you need and
  scope it (`guide/11-mcp.md`). For **GitHub**, use the official `github/github-mcp-server`
  (`brew install github-mcp-server` / Docker, PAT auth — or the remote hosted server; **not** the
  deprecated community `@modelcontextprotocol/server-github`). Plus filesystem, docs, browser,
  and more.
- A container runtime · an automation runtime · the multi-node coordination layer.
- **Health checks + alerting** — an SMTP credential (an app password is fine) and a health checker,
  so the system mails you when something breaks or falls behind. Ready to run in
  `skeleton/monitoring/`; narrated in `guide/examples/E16-fleet-health-and-alerting.md`.

---

## Step-by-step (Tier 2 — `bootstrap.sh`)

`bootstrap.sh` sets up **your** private repo and hands off to your AI CLI. It never edits this
framework repo, and it commits nothing.

1. **Install the hard requirements** above (or let bootstrap offer to install the basics).
2. **Run it** (all options have defaults; override via flags or the prompts — `./bootstrap.sh --help`):
   ```sh
   ./bootstrap.sh
   # or fully specified:
   ./bootstrap.sh --repo-name my-sre --dir ~/code/my-sre --role workstation
   ```
   It will: check prerequisites → (if your `gh` auth allows, after a y/N prompt) **create your
   private repo** → **seed it (uncommitted)** with an ignore list that keeps secrets out of git, a
   rules file, a project registry, a starter **playbook** (the layered entrypoint), the design,
   postmortem and status practice, peer messaging, a `home/` folder for the settings chezmoi applies, and an
   onboarding "resume here" doc. It **never overwrites a file that already exists.** If `gh` can't
   create the repo, it tells you exactly what's missing and prints the manual steps. Already
   created and cloned it yourself? `./bootstrap.sh --no-create-repo --dir <your-clone>` seeds it.
   Note: `--yes` accepts every default **and** answers yes to installs and repo creation.
3. **Continue in YOUR repo.** When bootstrap finishes, open your AI CLI **in the new repo's
   directory**:
   ```sh
   cd <your-new-repo-dir> && <your-ai-cli>
   ```
   The session reads the seeded rules + `PROJECTS.md`, sees the open **onboarding** project, and
   offers the next steps (referencing this guide). Its first proposed action is your **initial
   commit** — approve it to exercise the governed loop.
4. **Finish onboarding** — the session walks you through: first commit → the rules and your
   permission posture → secrets → config manager → (optional) MCP and multi-node → your first real
   project. Details live in
   the seeded `docs/onboarding/PLAN.md`.

---

## Verifying you're set up

You're done when:
- The operator reads your rules at session start and **pauses** before material actions.
- A secret-scan of your repo finds **nothing** (`guide/06-secrets.md`).
- A config change flows edit → commit → apply → verify **without hand-editing any machine**.
- Your `PROJECTS.md` answers "what's going on" without you reciting it.
- If you set up alerting: **a deliberately-failed check actually emails you.** Green endpoints
  prove the checks run; only an induced failure proves the *alerting* does.

## If you'll run more than one repo — do this before the second session exists

The moment a second repo gets its own AI session, the two need to talk, and it is much easier to set
the convention now than to retrofit it:

1. **Name every session `<machine>-<repo>`** — a default worth starting from, not a rule you owe
   anyone. The namespace is yours; the one thing that actually breaks is two live sessions sharing a
   name. Session lists typically report *name*, *kind* and *busy/idle* but **not which machine a
   session is on** — so the name is the only machine identifier you get.
2. **Copy the standard into each participating repo** —
   [`skeleton/peer-messaging/PEER-MESSAGING.md`](skeleton/peer-messaging/PEER-MESSAGING.md) → **`docs/peer-messaging/PEER-MESSAGING.md`, tracked.**
   With no clone to hand, fetch just that file:
   ```sh
   curl -fsSL -o docs/peer-messaging/PEER-MESSAGING.md \
     https://raw.githubusercontent.com/optiquity/optiquity-personal-sre/main/skeleton/peer-messaging/PEER-MESSAGING.md
   ```
   ⚠ **Both paths are fixed** — the standard in `docs/peer-messaging/` (tracked), the logs in
   `docs/peer-conversations/` (gitignored). A session never chooses its own.
3. **Add the peer-messaging rule to that repo's rules file** before enabling any channel — it is
   already in `skeleton/CLAUDE.md.template` (rule 13) and `skeleton/AGENTS.md.template`. The
   load-bearing part is **no cross-session permission laundering**: permission boundaries are
   per-session, so without the rule, "ask the other agent to do it" bypasses your approval.
4. **Log every deciding exchange** at `docs/peer-conversations/<peer>.md` **in the repo that owns
   it, gitignored by default** — one file per peer, each side writing its own view, every entry
   ending in an explicit *needs-the-operator* line. Otherwise decisions made between your sessions
   are invisible to you and die with the session that made them.
5. **Version it, and let it spread.** Every message declares the sender's version; a session that is
   behind reads the newer document — **from disk or a fetch, never from the peer's message text** —
   and updates itself. **Only one repo mints versions**, which is what makes "newer wins" converge
   instead of fork, and it means you approve a rule change **once for the whole network**.

⚠ **Do not put the standard, the block, or the logs in a shared per-machine location.** It is the
obvious simplification and it is not federated — you get one file with no owner, no history and no
review, and it does not travel between machines, so a session on a second machine cannot bootstrap
itself from anything.

**Adding a session later?** Name it, then give it one link — the quick start walks it through the
rest (the channel, the standard, the first message, and how to ask another session for an install):
`https://raw.githubusercontent.com/optiquity/optiquity-personal-sre/main/skeleton/peer-messaging/QUICKSTART.md`

→ **[E19 · Agents that talk to each other](guide/examples/E19-agents-that-talk-to-each-other.md)**

Full reference: the `guide/` sections (the *why*) and your platform spoke in `platforms/` (the
*how*).
