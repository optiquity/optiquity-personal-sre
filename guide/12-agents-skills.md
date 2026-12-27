# 12 · Agents & skills

Beyond running commands, the operator can take on **packaged, repeatable capabilities** and
**delegate work to subagents**. This section covers two patterns: **skills** (documented
capabilities the operator loads on demand) and **subagents** (parallel or specialized helpers).
Both are how you turn "the operator can figure it out each time" into "the operator has a
reliable, reviewed way to do this."

## Skills — packaged capabilities

A **skill** is a small, self-contained instruction set that teaches the operator *how* to do a
specific task — with the exact tools, steps, and guardrails — so it does the task the same
reliable way every time instead of improvising.

The reference format is a **`SKILL.md`**: a markdown file with a metadata header (name,
description, required tools) and a body of instructions. The operator loads it when the task
matches, follows it, and — crucially — obeys the guardrails written into it.

### What makes a good skill

- **Composes existing capabilities.** The best skills wire together tools you already trust
  rather than introducing new dependencies. A "log into service X and do Y" skill composes a
  browser-automation capability + a vault-read capability ([06 · Secrets](06-secrets.md)) —
  not a bespoke scraper.
- **Declares its requirements.** The header lists the binaries/tools it needs, so it fails
  clearly ("tool not installed") rather than mysteriously.
- **Encodes guardrails, not just steps.** The valuable part is often the *don'ts*: "confirm
  before deleting," "never echo the secret," "stay on this site," "one session at a time."
  Skills are where task-specific safety lives.
- **Is credential-safe.** A skill that logs into something reads the credential from the vault
  just-in-time, fills it directly, never logs it — the [06 · Secrets](06-secrets.md) pattern,
  restated in the skill so it can't be skipped.
- **Is scrubbable.** A shared/public skill contains *no* personal specifics — no real
  usernames, no account-specific values. It references a vault *entry title* and a *pattern*,
  not your actual login. (Personal skills — ones tied to your specific accounts — stay in your
  private repo and are never published.)

### Two example skills the framework ships (generic)

The skeleton (`skeleton/skills/`) includes two **generic** examples that demonstrate the
pattern without any personal detail:

1. **A vault-read skill** — read a credential/token from the secret store, read-only,
   non-interactive, never-logged. The building block for anything that needs a login.
2. **A browser-automation skill** — drive a real browser for tasks with no API, logging in via
   the vault-read skill. Demonstrates composition + the "confirm before destructive actions"
   guardrail.

These are teaching examples. Your own skills — especially ones bound to specific services or
accounts — live in *your* repo and follow the same rules, but are yours, not the framework's.

### A note on anti-automation

Real-world skills that drive web UIs will meet sites that resist automation (bot-detection,
WAFs). When you find the specific approach that works for a site (a particular browser mode,
human-like interaction, pacing), **bake it into the skill** with a note on *why* — so the
operator doesn't rediscover the block every run. And keep such skills honest about their
fragility: an approach that works today may need revisiting if the site tightens. Document that.

### Someone else's skill: first ask who publishes it

The source fleet needed its assistant to drive a web browser. A public skill hub had a ready-made skill for that, beside
several others with almost the same name. The source fleet could not confirm that it was official, or that anybody had
looked it over. And names that close together are how a false copy gets installed by mistake. It was turned down.

**What was done instead: split what you need in two.**

| Part | Where it came from | Why |
|---|---|---|
| The program that drives the browser | its publisher's own package, from a company that can be checked | real software, too large to write or to read through |
| The instructions for the assistant | written here | a page or two of text: quick to write yourself, slow to check when a stranger wrote it |

*We can't tell* was reason enough. Don't wait for proof that something is bad. If you can check the publisher, and the skill
is good, copy it as below.

### Someone else's skill: copy it with where it came from

Vendors and other developers publish good skills. Copying one in is fine, but keep it legible:

- **Copy it unmodified, with a note of its origin** beside it: the source repository and folder, the
  exact commit, a hash of each file, and its license file. `git hash-object <file>` reproduces the source's
  own blob id, so anyone can check the copy is untouched.
- **Deploy it like your own:** tracked, through config management, the same version on every node.
- **Nothing tells you upstream changed.** A package manager reports a tool's new version; nothing reports
  a new version of a copied folder. So give it a dated entry in your update decisions
  ([03 · Governance](03-governance-rules.md), principle 11's registered exclusions). On that date, compare it with
  upstream, re-copy it if it changed, and move the date.
- **If it documents a tool you also install** (a skill describing an MCP server's tools, say), re-copy it
  from the matching release whenever you upgrade that tool. The tool's update, which your checker does
  report, is the reminder.

⚠ **If a skill starts a program, ask what the folder you use it in can change.** The program starts in the project you
have open, which may be someone else's, and it can obey files it finds there. One copied skill in the source fleet
could be made to run a stranger's program in three ways: through a `.env` of its own, through the `.env` that its
runtime loads by itself, and through the runtime's settings file, which can name a program to run first. Each was
tried, then closed, and the first fix closed only one of them. The skill also calls an AI tool, which would have read
the project's instructions file; that was closed too. So:

- **Read what it runs,** not only its instructions.
- **Start the inner program in a new, empty folder,** with the right to write only there, and copy the result out.
- **Turn off what it reads from the project,** its own settings and its runtime's.
- **Test it in a hostile folder:** plant a harmless program for each way in, and see that none runs.

The copy is then no longer unmodified. Note each change beside its origin, and have the script that installs it stop
when the text it changes isn't there exactly once: a newer version may have moved it.

## Subagents — delegation and parallelism

A **subagent** is a fresh operator instance the main operator spawns to handle a scoped piece
of work. Two reasons to use them:

1. **Parallelism / fan-out.** Independent tasks (searching several subsystems, reviewing many
   files, checking multiple sources) run concurrently as subagents, and the main operator
   synthesizes their results. Faster, and it keeps the main context focused on the conclusion
   rather than the raw material.
2. **Specialization.** A subagent can be a focused role (a code reviewer, a researcher, a
   search agent) with its own tools and instructions, better at its narrow job than a
   general pass.

### Guidance for subagents

- **Delegate reads and research freely** — a subagent sweeping files or the web is low-risk and
  keeps the main thread clean. This pairs with [Rule 10](03-governance-rules.md) (reads are
  free).
- **Keep material actions in the main thread, under the rules.** A subagent that *proposes*
  changes is fine; the actual gated action (commit, apply, deploy) happens in the main
  operator where you approve it. Don't scatter approval-requiring actions across subagents
  where they're harder to supervise.
- **A subagent's result is a report, not a side effect.** Use subagents to *learn* and
  *decide*; use the main operator to *act*. The same instinct is worth applying to unattended
  automation: a scheduled job that only *reports* is safe to run without a human, while one that
  acts needs a session — that's the **notify-only** posture in
  [E16](examples/E16-fleet-health-and-alerting.md).
- **A skill is not a cron job.** If a task is deterministic, runs on a schedule, and needs no
  judgement — an inventory, a health probe — write it as a plain script under a timer, not a
  skill. Skills are for when the operator must *decide* something; give it the script's output to
  triage, not the polling loop.
- **Scope them.** A subagent gets the tools and context its task needs — not blanket access.
  The permission model ([10](10-permissions.md)) still applies.

## The operator's config across CLIs

The operator's rules, skills, and subagent setup live in CLI-specific config, but the framework
keeps the *pattern* portable:

| CLI | Rules file | Model/global config | MCP config | Permissions |
|---|---|---|---|---|
| **Claude Code** (reference) | `CLAUDE.md` | `settings.json` | `.mcp.json` in the project, or `claude mcp add` (stored in `~/.claude.json`) — **not** `settings.json` | `settings.json` → `permissions` (3 presets, [10](10-permissions.md)) |
| **Codex** | `AGENTS.md` | `~/.codex/config.toml` | `config.toml` → `[mcp_servers]` | Codex's approval settings |
| **Gemini / agy** | its own rules doc | its own config | its own MCP section | its own approval settings |
| **Others** | their equivalent | varies | varies | varies |

The framework is **Claude-first**: it ships the Claude reference complete, with the Codex
equivalents alongside it — `skeleton/CLAUDE.md.template` **and** `skeleton/AGENTS.md.template`
(identical rules, different filename), and `skeleton/mcp/claude.mcp.json` **and**
`skeleton/mcp/codex.mcp.toml`. Everything in `guide/` is CLI-agnostic (it's the *why*); only
the config *locations* differ, mapped in the table above.

Where an equivalent isn't obvious (a Gemini/agy specific), it's marked "adapt here" rather than
blocking — a personal-SRE setup with **one** CLI is completely valid; multi-CLI is an
enhancement, not a requirement. If you run **more than one** CLI, keep the rule *content*
synchronized between the rules files (or generate both from one source via the config manager)
so the operator behaves the same whichever CLI you invoke — [Rule 7](03-governance-rules.md)
(symmetry) applied to your own tooling.

## Updates that switch on new autonomous behaviour

An agent platform's update can add features that act on their own, and **ship them switched on**. In the
source fleet, one update brought two:
- an agent that writes and edits its own skills;
- a nightly job that reads recent chats and notes, and writes the facts that recur into a long-term memory
  file every later session loads.

Treat each as a decision, not a default to inherit:

- **Read the release's new defaults** when you update, and set each one explicitly. Until it is decided,
  *off* is the safer state for anything that writes memory or skills by itself.
- **Weigh what it can make permanent.** A memory job can promote a wrong fact, or a secret pasted into a
  chat, into memory every later session reads. Check whether there is an undo. In the source fleet's
  case there was none.
- **Put the decision where a rebuild finds it.** A config written once from a template and edited live
  afterwards keeps your decision only on that machine. In the source fleet the template never gained the
  new settings, so a rebuilt machine would come up with both features on (inferred from the template;
  no rebuild has tested it). Record what you decided in the seed itself, or in a settings registry read
  live ([`skeleton/monitoring/`](../skeleton/monitoring/README.md), `settings` rows), which reports a
  revert.

## Keeping skills and agents legible

Same discipline as everywhere else:

- Skills are **tracked** (in your repo, under config-management) so they're versioned and
  applied consistently across nodes — a skill is only reliable if every node has the same
  version.
- Each skill's **guardrails are reviewed** — especially destructive-action confirmations and
  credential handling.
- **Personal skills stay private; generic skills can be shared** — the same scrub discipline
  that governs the whole public/private split ([19 · Sharing](19-sharing.md)).

Next: [13 · Repo comprehension](13-repo-comprehension.md) — giving the operator a queryable
model of your codebase instead of making it grep.