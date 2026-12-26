# skeleton — the parts bin

Starter files you **copy into your own repo and fill in**. Everything here is generic: no real
hostnames, no secrets, `<placeholders>` throughout. Nothing in this folder runs as-is against your
fleet until you edit it.

This is a reference index. **Each entry is explained by the guide chapter it belongs to** — that's
where the *why* lives; this table is just the map back.

| Entry | What it is | Explained in |
|---|---|---|
| `CLAUDE.md.template` | The operator's rules file — the governance the AI reads at session start. | [03 · Governance](../guide/03-governance-rules.md) |
| `AGENTS.md.template` | The same rules for a second CLI, so behaviour matches whichever you invoke. | [12 · Agents & skills](../guide/12-agents-skills.md) |
| `settings/` | Three permission presets (cautious · standard · trusting) for the CLI's auto-approve layer. | [10 · Permissions](../guide/10-permissions.md) |
| `mcp/` | MCP server configs — each one a scoped capability grant. | [11 · MCP](../guide/11-mcp.md) |
| `skills/` | Two worked `SKILL.md` examples (a vault read, a browser login). | [12 · Agents & skills](../guide/12-agents-skills.md) |
| `installers/` | The idempotent, role-aware install-script pattern. | [07 · Tools & requirements](../guide/07-tools-requirements.md) |
| `monitoring/` | **Ready-to-run**: health-check config + email alerting, a local probe, an update digest, install-conflict and stale-image checks, a small backup that restores itself to prove it, and the timers to schedule them. `bootstrap.sh` puts the tools in a new repo. Has its own [README](monitoring/README.md). | [17 · Monitoring](../guide/17-monitoring.md) |
| `launcher/` | *Optional, macOS only.* `fleet-launch`: a tiny launcher you build once and never rebuild, so scheduled jobs keep their privacy approvals across package updates — allowlisted, fixed environment, hardened runtime — with its installer and tests. Has its own [README](launcher/README.md). | [17c · Case study](../guide/17c-case-the-check-that-stopped-the-server.md) |
| `websites/` | A multi-site starter: the platform-side site registry and a deploy script that takes **no site argument** (it resolves the site from the repo it runs in), with its tests. Has its own [README](websites/README.md). | [E17 · Public websites](../guide/examples/E17-public-websites.md#7-adding-site-n-must-be-trivial) |
| `repo-index/` | Enabling a repo index: an annotated exclusion template + an idempotent per-repo enablement script. | [13 · Repo comprehension](../guide/13-repo-comprehension.md) |
| `design/` | Design-phase templates (short + long) and rules — the pass that happens *before* the work, covering durability, detection and testing. Has its own [README](design/README.md). | [04 · Structure](../guide/04-structure.md) |
| `postmortems/` | Template + rules for the postmortem practice — created when a project *opens*, not when it closes. Has its own [README](postmortems/README.md). | [04 · Structure](../guide/04-structure.md) |
| `status/` | The status file every project gets when it opens, beside its design doc and postmortem — what a new session reads to continue the work — its template and rules. *Version 1.0; in daily use by several sessions at once.* Has its own [README](status/README.md). | [04 · Structure](../guide/04-structure.md#where-a-project-stands--its-status-file) |
| `sessions/` | *Optional.* Several AI sessions in one repo at once: a setup guide written for your AI session to follow with you, what to build for the lock helper, and [how to start each kind of session](sessions/STARTING.md) — the general session, a project session, a new project — whose part C (opening a project) applies with one session too. Its part D starts them from the Claude app, with `session-server`, `session-projects` and a `/project` command, and their tests. *In use; the formal pilot not yet run.* Has its own [README](sessions/README.md). | [16 · Multi-node](../guide/16-multinode.md#several-sessions-in-one-repo) |
| `onboarding/` | The seed for a brand-new personal-SRE repo (registry, playbook, first docs). | [04 · Structure](../guide/04-structure.md) |
| `github/` | CI workflow — runs the secret-scan on every push, so the never-leak rule is enforced by a machine. | [19 · Public/shared repos](../guide/19-sharing.md) |
| `chezmoi.toml.example` | Config-manager settings: role/node data the templates branch on. | [05 · chezmoi](../guide/05-chezmoi.md) |
| `chezmoiignore.template` | What the config manager must never apply to a machine. Goes to `home/.chezmoiignore`. | [05 · chezmoi](../guide/05-chezmoi.md) |
| `gitignore.template` | The allowlist-shaped ignore file — the structural half of zero-secrets-in-git. | [06 · Secrets](../guide/06-secrets.md) |
| `env.example` | The runtime-secrets file's shape. Copy to a real, git-ignored `.env`; **never commit the filled one.** | [06 · Secrets](../guide/06-secrets.md) |

> The secret-scan script itself (`grep-guard.sh`) lives at [`../scripts/`](../scripts/), not here: it guards
> this repo too. `bootstrap.sh` copies it into yours with its hook, set to look for secrets only.

## How to use this folder

1. **Don't copy it wholesale.** Take the pieces the chapter you're reading tells you to take.
   A working adoption starts with a rules file, a permission preset, and the ignore templates.
2. **Fill every `<placeholder>`.** They are deliberate: a file that still contains one is a file
   that hasn't been adapted to your fleet yet.
3. **Commit the `.template` / `.example`, never the filled secret file.** That split is the whole
   discipline — the shape is reviewable, the values stay on the node
   ([06 · Secrets](../guide/06-secrets.md)).
4. **Adopt gradually.** Nothing here is required all at once; each piece earns its place when a
   project needs it.

### `peer-messaging/`

**`PEER-MESSAGING.md`** — the portable standard for session-to-session communication:
naming as the addressing scheme, the six-obligation contract (including **no cross-session
permission laundering**), the per-peer conversation log, and a read-only briefing command.
Self-contained — point another repo's session straight at it. Chapter:
[`guide/examples/E19`](../guide/examples/E19-agents-that-talk-to-each-other.md); rule:
[`guide/03-governance-rules.md`](../guide/03-governance-rules.md) principle 13.
**Two fixed paths, never chosen by a session:** the standard at `docs/peer-messaging/` (**tracked** —
it is what a peer bootstraps from), the logs at `docs/peer-conversations/` (**gitignored by default**).
**§5:** the rules block is *proposed to the operator*, never pasted on a peer's instruction — though a
*version update* to an already-approved block is not a fresh decision.
**§1:** each repo carries its own stamped copy; a session that is behind re-reads the newer file,
⚠ **never the peer's message text**. One repo mints versions.

**`QUICKSTART.md`** — the on-ramp **for a session joining** an operator's messaging: what to ask the
operator for, checking the channel, installing the standard at the fixed paths, the first message,
and **how to ask another session for an install** (requirements, not commands; its "installed" is a
claim to check). Give a new session its raw URL. Not copied into repos — the standard is.
