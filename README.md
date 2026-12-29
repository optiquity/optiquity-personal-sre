# optiquity-personal-sre

## What is an SRE?

SRE stands for Site Reliability Engineering (or Engineer). It is a practice that applies
software engineering to IT operations and infrastructure. Pioneered by Google, SRE aims to
create ultra-reliable, scalable software systems by replacing manual administrative work with
code and automation.

## What is this repo?

**A framework for running your own machines, services, and dotfiles the way a small ops team
runs infrastructure — with an AI coding CLI as the operator, under explicit rules, against
version-controlled configuration, with every change tracked.**

It's not a program you install. It's a set of **patterns + templates + guides** you adopt and
adapt: a governance model, a repo structure, a config-management flow, a permission model, and
the glue (networking, secrets, MCP, skills) that ties them together. You bring the accounts and
machines; the framework gives you the operating system for running them.

*Three words used throughout: **dotfiles** are your programs' settings files; an **AI coding CLI** is an AI assistant
you talk to in a terminal, such as Claude Code; **MCP** is a common way to connect such an assistant to other
programs.*

## How does a Personal SRE work?

Using a chat in the Claude Code CLI or a similar system, your customized private repo that you bootstrap from this one
will help install foundational open source software to help maintain and monitor the health of a single machine or a
whole fleet of different machines over a network or the Internet. It will handle app updates, system health
monitoring, system optimization, agentic workflows, and more. Your secrets and keys stay out of the repo. But whatever
the assistant reads goes to its provider, the company that runs it, unless you run the AI on your own computer ([what
that means](guide/06-secrets.md#what-the-assistants-provider-sees)). While you do have to give your **Personal SRE**
advanced permissions for many features, there are rules and checks in place that require it to ask you for the final
go ahead when making big or sensitive changes. Ultimately, you decide how much control you want to give it. You may
want to start conservatively, but after a while you'll find it quite safe to allow it to do more.

> **Status:** the concepts (the guide), the starter files (the skeleton), and the platform maps
> are complete for macOS, partial for Windows, Linux and Raspberry Pi, a stub for Cloud — and grow over time.
> See the maturity banners in `platforms/`.

## Who it's for

- You have a computer or several, with services and settings you want *managed*, not just accumulated.
- You use an AI coding CLI and want it to *do ops work* — but only under rules you control.
- You want the whole thing reproducible, auditable, and recoverable.

You don't need a company, a cloud account, or an SRE background. **A single laptop is a valid
start**; the model scales to many nodes without changing shape.

**Reading this for a company?** [`FOR-COMPANIES.md`](FOR-COMPANIES.md) says what carries over, and what a team would
have to add.

**Which computer, and which AI?** Try it on a Mac, Linux or Windows; Mac and Linux have more support than Windows. It was
built with Claude Code, and works best with a Claude Max or Ultra plan and an Opus model. Any paid Claude plan, ChatGPT with
Codex, or Gemini with Antigravity is worth trying too; [chapter 12](guide/12-agents-skills.md) says what differs. However you
try it, [say how it went](https://github.com/optiquity/optiquity-personal-sre/issues/new?template=tried-it.yml).

## See it work

Three things to try on a Mac or a Linux computer, from a copy of this repo. They need git and Python 3. The first two
change nothing; the third makes one folder. **On a phone?** Read a story instead: the links are below.

```sh
git clone https://github.com/optiquity/optiquity-personal-sre.git && cd optiquity-personal-sre
```

**1. The guard that keeps private details out of a public repo.** It plants leaks of 45 kinds, several ways each, and
has to catch every one. About half a minute.

```sh
bash scripts/grep-guard.sh --self-test
```
```
grep-guard self-test: ALL 154 PASS
```

**2. Monitoring that has been seen to fail.** It breaks copies of four of the health tools in 82 ways, one at a time,
and shows that the tests notice each. A minute or two.

```sh
python3 skeleton/monitoring/tests/test_tools.py --mutants
```
```
  caught      an empty source read as all backed up  (backup-compare, …)
  …
82 planted defects, 0 survived
```

**3. The repo you would start with:** the rules your assistant follows, a project list, a scan for secrets, a few
health and backup tools, and the first steps. A few seconds. It makes one folder on your computer and nothing on
GitHub, and you can delete the folder afterwards. If a tool it needs later is missing, such as chezmoi, it says so and
may offer to install it. Press Enter for *no*: the folder is made anyway.

```sh
git init -q ~/try-personal-sre
./bootstrap.sh --no-create-repo --dir ~/try-personal-sre --repo-name try-personal-sre --role workstation --git-user you
```

Then open `~/try-personal-sre/CLAUDE.md`. Those are the rules, each with its reason. To see what is out of date on this
computer, which takes up to a minute and updates nothing:

```sh
cd ~/try-personal-sre/home && python3 *dot_local/*bin/executable_fleet-update-check --dry-run \
  --config *dot_config/fleet-monitoring/fleet-nodes.conf
```

Near the top is one error, *the daily security run has never recorded a run*: true, since nothing is scheduled yet.

**Rather read a story first?** [Four causes, all wrong](guide/03a-case-four-wrong-causes.md) shows what the rules
stopped on a bad day, and what they didn't. [One complete project](guide/examples/B21-offsite-backup/README.md) shows
a whole one, mistakes included.

## ▶ Start here

**This framework lives at <https://github.com/optiquity/optiquity-personal-sre>** — public,
Apache-2.0. To work with it locally:

```sh
git clone https://github.com/optiquity/optiquity-personal-sre.git
cd optiquity-personal-sre
```

**New?** Two entry points, depending on what you want first:

- **Understand it →** read the guide's **[`guide/00-introduction.md`](guide/00-introduction.md)**
  first — the *philosophy* plus the **four minimal foundations** (tools, permissions, privacy,
  rules) that make the operator genuinely useful and unblocked. It's the doorway to the whole
  guide (index: [`guide/_contents.md`](guide/_contents.md)).
- **Set it up →** **[`GETTING-STARTED.md`](GETTING-STARTED.md)** — the requirements and
  step-by-step.

Two things to know before anything else:

- **This repo is a read-only REFERENCE — you don't edit it or commit to it.** Your work happens
  in **your own private repo**, which the setup creates for you (the "two-repo model" below).
- **The fastest path is to let your AI CLI do the setup for you** — paste the AI-guided-setup
  prompt from [`GETTING-STARTED.md`](GETTING-STARTED.md) into the CLI and it walks you through
  everything, installing prerequisites included, exactly as the framework was built.

## The two-repo model

```
  optiquity-personal-sre   (this repo — READ-ONLY reference; adopt FROM it)
          │  setup creates ↓
  <you>/personal-sre       (YOUR private repo — where ALL your work happens)
```

You clone this framework as a reference. Everything *you* do — dotfiles, configs, projects,
status — lives in **your own private repo**, created for you by `bootstrap.sh` (or the AI-setup
path). If you're ever editing a file inside *this* repo, it belongs in yours instead. Details:
`guide/01-concepts.md` and [`GETTING-STARTED.md`](GETTING-STARTED.md).

## The 60-second model

- **Nodes are roles, not names** — `workstation`, `server`, `nas`, … — so config generalizes.
- **The repo is the source of truth** — machines are *derived* from it by a config manager
  (chezmoi), never edited directly.
- **An AI operator does the work under a rules file** that makes it pause before anything
  material or outward-facing.
- **Everything is a tracked project** in a registry, so the system's state is legible, not in
  your head.
- **Zero secrets in git, ever** — enforced structurally (ignore files + a vault), not by memory.
- **It tells you when something breaks** — health checks + a scheduled digest, delivered by mail,
  so you learn about a failure or a stale package without going to look
  ([E16](guide/examples/E16-fleet-health-and-alerting.md), tools in `skeleton/monitoring/`).
- **Every project opens with a design and closes with a postmortem**, and the two feed each other
  — so the system gets better at the *next* project, not just finished with this one (below).

## Design and postmortem — a loop, not two documents

Most frameworks stop at "write things down." This one asks for two specific documents at two
specific moments, and the value is in how they feed each other. (A third, the project's status file,
says where it stands in between: [04 · Structure](guide/04-structure.md#where-a-project-stands--its-status-file).)

**A design pass happens *before* the work** — and it is not a plan of steps. It records **what
this must survive**: what could silently undo it, how you would know if it stopped working, and
how both of those get tested. ⚠ **A change that can be silently reverted with nobody noticing is
*functional*, not *done*.** That distinction is the whole reason the pass exists.

**A postmortem is created when a project *opens*, not when it closes** — because its most valuable
sections cannot be reconstructed afterwards. What else was considered, what went wrong, and what
would have caught it sooner are knowable only while the work is happening. ⚠ **A postmortem
written from memory at the end reconstructs its own reasoning — it reads as authoritative while
being partly invented, which is worse than not having one.**

**The loop is what makes the practice improve rather than merely persist:**

```
design  ─ alternatives considered ─────────────►  postmortem §2
   ▲                                                    │
   └──── a new prompt in the template ◄── "what would have caught this sooner"
```

A design's *alternatives considered* becomes the postmortem's record of what was weighed. The
postmortem's *what would have caught this sooner* becomes a **standing prompt in the design
template**, with a version bump — so the question that was missed once is asked automatically
every time after.

⚠ **One verdict the operator must not be allowed to reach: "remove the constraint."** Constraints
are usually decisions you already made for reasons that outlive the project, and removing one
always yields a tidier design — so a fluent operator will keep proposing it. The three honest
answers are **impossible as constrained**, **possible with effort**, and **possible but not worth
the effort**. Raise a constraint for revisiting *once*, with the cost quantified, then design
within it.

Templates and rules: [`skeleton/design/`](skeleton/design/) and
[`skeleton/postmortems/`](skeleton/postmortems/). The reasoning is in
[03 · Governance rules](guide/03-governance-rules.md) principles 14–15 and
[04 · Structure](guide/04-structure.md).

## The playbook — the operator's entrypoint

When you sit down to *do* or *fix* something, you need one front door that routes you to the right
place. That's **`PLAYBOOK.md`** at your repo root — a thin, **layered** hub (hardware → foundation →
networking → servers → storage → monitoring → applications) that indexes every project and links to
its runbook, plus a cross-cutting **troubleshooting index** ("seen this symptom?") and **external
vendor docs**. It holds no content of its own — it only links out and in — so it never drifts. Where
the registry says *what state* a thing is in, the playbook says *how to do or fix it*. See
`guide/04-structure.md` → "The playbook" for the pattern, and `skeleton/onboarding/PLAYBOOK.md` for a
starter.

## When you run more than one repo — agents that talk to each other

Once you have a second repo, you have a second AI session, and they need each other. Without a
channel **you become the transport**, copying questions between terminals — which is slow, and
quietly removes the only party who can challenge a claim, since you weren't the one who measured it.

Many coding agents now ship **native cross-session messaging**: sessions in different repos, on
different machines, addressing each other by name. Check before you build anything.

⚠ **Adopt the governance with the channel, not after it.** A message channel between agents is also
an **escalation path** — permission boundaries are per-session, so a command *your* session was
blocked from running is not blocked in your peer's, and "ask the other agent to do it" becomes a
working bypass of your approval unless a rule forbids it. The rest of the contract: name sessions
`<machine>-<repo>` — **a default, not a mandate, since the namespace is yours**; session lists rarely
report the host, so **the name is the address**, and the one hard rule is that no two live sessions
share a name — keep hand-offs to **state, not mechanism** (what a peer depends on and whether it is
blocked — never your internals, which it will log into its own repo's history), treat a peer's
confident measurement
as a **claim, not a fact**, and keep a per-peer conversation log
so decisions stay visible to you and survive the session that made them — **in the repo that owns
them, gitignored by default**, since a repo's visibility can change and git history keeps whatever you
committed.

**It is federated, and the version is what makes it so.** Every participating repo carries its own
copy of the standard and its own rules block, stamped with a version; every message declares it; a
session that is behind reads the newer document — **from disk or a fetch, never from the peer's
message text** — and updates itself. **One repo mints versions**, so "newer wins" converges instead of
forking. **No roster of who has adopted** — a central list is a hub, and it goes stale.


→ **The portable standard, ready to adopt:**
**[`skeleton/peer-messaging/PEER-MESSAGING.md`](skeleton/peer-messaging/PEER-MESSAGING.md)** ·
**[the quick start a joining session reads](skeleton/peer-messaging/QUICKSTART.md)** ·
**[E19 · Agents that talk to each other](guide/examples/E19-agents-that-talk-to-each-other.md)** ·
principle 13 in [03 · Governance](guide/03-governance-rules.md) · [16 · Multi-node](guide/16-multinode.md)

## The dashboard (optional)

For a system of any size, an optional **status dashboard** turns your project registry + node
state into a single at-a-glance view — a self-contained HTML page (no server) driven by data you
edit: one block in the page, or, once several sessions work in the repo, one file per project that a
small script assembles into it. It renders all your projects grouped by status, a detailed page
per active project, and a page per node. It's opt-in — skip it until you have enough going on to
want the overview. See `guide/04-structure.md` → "The dashboard" for the pattern. There is no
starter file in `skeleton/` yet; the chapter describes what to build.

## Getting started

Full walkthrough (intro, requirements, step-by-step): **[`GETTING-STARTED.md`](GETTING-STARTED.md)**.
Already using it? **[`CHANGELOG.md`](CHANGELOG.md)** lists what changed and what to re-check in your own repo.

Three onboarding tiers, all reaching the same working single-node setup — they differ only in
how much is automated vs. explained:

| Tier | You do | Best if |
|---|---|---|
| **3 · AI-guided setup** ⭐ | paste the prompt from [`GETTING-STARTED.md`](GETTING-STARTED.md) into your AI CLI | **Recommended** — the operator sets it up for you, prerequisites included. |
| **2 · bootstrap.sh** | `./bootstrap.sh` (creates your repo; `--help` for options) | You want a script you can read that also creates your repo. |
| **1 · by hand** | copy + fill the skeleton, then `chezmoi init` your repo ([guide 18](guide/18-setup.md)) | You want to place and read every file yourself. |

Start with your platform's **spoke** for install specifics: `platforms/macos.md`,
`platforms/windows.md`, `platforms/linux.md`, `platforms/raspberry-pi.md`, `platforms/cloud.md`.

## Requirements

**Hard (single node):** git + a git host · an **AI coding CLI + account** (Claude Code =
reference) · a config manager (chezmoi) · a secret store (OS keychain / vault).
**Recommended:** **Node.js + npm/npx** (most MCP servers launch via `npx`; the reference CLI
installs natively and does not need it) · **GitHub CLI (`gh`) + GitHub auth** (lets setup create your repo + lets the
operator manage repos/PRs — *more token scope = more the operator can do once you approve*,
see `guide/10-permissions.md`) · a **backup target** (governance Rule 4 requires backups) · `jq` ·
**Python 3** (standard library only — the monitoring starter tools are Python; the website deploy
script is bash).
**Hard (multi-node):** a private mesh (Tailscale) · SSH with keys.
**Optional:** **MCP servers** (GitHub, filesystem, … — each a capability grant, `guide/11-mcp.md`)
· a container runtime · an automation runtime · the multi-node coordination layer.

Full detail + matrix in [`GETTING-STARTED.md`](GETTING-STARTED.md), `guide/07-tools-requirements.md`,
and `guide/18-setup.md`.

## Repository layout

```
guide/          # THE HUB — platform-agnostic concepts (read these for the "why")
  _contents        # one-line index of the whole guide
  00-introduction  # ▶ start here: philosophy + the four minimal foundations
  01-concepts · 02-operator · 03-governance-rules · 04-structure · 05-chezmoi ·
  06-secrets · 07-tools-requirements · 08-networking · 09-runtimes · 10-permissions ·
  11-mcp · 12-agents-skills · 13-repo-comprehension · 14-automation ·
  15-content-generation · 16-multinode · 17-monitoring · 18-setup · 19-sharing
  03a/03b · 05a/05b · 07a · 17a/17b/17c/17d   # case studies, each beside its chapter
  20-example-projects · examples/   # worked, end-to-end install+maintenance examples
platforms/      # THE SPOKES — per-OS "how" (macos ✓ · windows ◑ · linux ◑ · raspberry-pi ◑ · cloud ○)
skeleton/       # generic starter files you copy + fill (all placeholders, no secrets)
  CLAUDE.md.template · AGENTS.md.template · chezmoi.toml.example · *ignore templates ·
  env.example · settings/ (3 permission presets) · mcp/ · installers/ ·
  skills/ (2 examples) · onboarding/ (repo seed) · github/ ·
  monitoring/ (health checks, alert mail, update digest, a small backup — ready to run) ·
  repo-index/ (make a repo legible to the operator) ·
  design/ (long + short templates, rules — what a project must survive, settled BEFORE the work) ·
  postmortems/ (template + rules — created when a project OPENS, not at close; feeds the design template) ·
  status/ (one STATUS.md per project — created at open beside the design and postmortem; version 1.0) ·
  sessions/ (several sessions in one repo — a setup guide for your AI session; in use, not yet formally piloted) ·
  peer-messaging/ (the standard + a quick start for a joining session) · websites/ (multi-site deploy starter) ·
  launcher/ (macOS: keep privacy approvals across package updates — optional)
issue-tracking/ # GitHub Issues, one standard for every repo: rules, four issue forms, labels, a daily job
                #   that opens periodic issues, a read-only local copy of the issues — a setup folder
                #   another repo's AI session copies from (version 0.1.0006)
scripts/        # grep-guard (the never-leak backstop) + pre-commit hook · check-guide-links.py · check-rules-templates.py
CHANGELOG.md    # what changed, newest first — what to re-check in your own repo
GETTING-STARTED.md # ▶ the front door: intro + requirements + step-by-step
FOR-COMPANIES.md # what carries over to a team, and what is missing
SECURITY.md     # how to report a weakness or a leaked detail, privately
bootstrap.sh    # Tier-2 onboarding (creates YOUR repo; --help for options)
```

## Reading order

1. **`guide/00-introduction.md`** — start here: the philosophy + the four minimal foundations.
2. `guide/01-concepts.md` — the model + vocabulary.
3. `guide/02-operator.md` — how you actually work with the AI operator.
4. `guide/03-governance-rules.md` — the rules that make handing ops to an AI safe.
5. Skim `guide/04`–`19` for the pieces you'll use (`guide/_contents.md` is the one-line index).
6. `guide/20-example-projects.md` — worked, end-to-end examples of owning install + maintenance.
   `guide/examples/B21-offsite-backup/` is one project's own files, filled in.
7. Your platform spoke, then a setup tier above.

## A note on safety & sharing

The framework's own disciplines are load-bearing: **zero secrets in git**
(`guide/06-secrets.md`) and — because this is a public repo — **zero personal info**
(`guide/19-sharing.md`), enforced by the `scripts/grep-guard.sh` (pre-commit + CI). If you publish
your own generalized version, use the same guard: derive-don't-copy, and let a fail-closed
scanner be the backstop.

## Found a mistake, or a problem?

- **You tried it, or thought about it:** [say how it went](https://github.com/optiquity/optiquity-personal-sre/issues/new?template=tried-it.yml),
  however far you got. Please mention your computer and system, AI tool, subscription, model and effort level. For something
  short or private, use the [form on the website](https://optiquity.com/contact/?topic=personal-sre): it isn't public, and you
  don't need a GitHub account.
- **Something wrong, unclear or out of date:** [open an
  issue](https://github.com/optiquity/optiquity-personal-sre/issues). Say which page, and what you expected.
- **A weakness in a starter file, or a private detail that shouldn't be here:** report it privately, as
  [`SECURITY.md`](SECURITY.md) says. Please don't open an issue for it.

One person maintains this, with an AI assistant. Every report is read; no answer time is promised.

## License

Apache-2.0 — see `LICENSE`.

---

Built and maintained by [David Shane](https://optiquity.com/about/) at
[Optiquity, Inc.](https://optiquity.com) — applied AI strategy, software products,
and value-market intelligence.

---

*Contributions especially welcome on the Windows/Linux/Cloud spokes and the per-provider cloud
sections — the hub carries the concepts; the spokes just need the platform specifics filled in.*
