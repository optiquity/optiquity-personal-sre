# 07 · Tools & requirements

A node needs certain tools present to do its job. This section covers **which** tools the
framework requires (hard vs optional), and the **pattern** for ensuring they're installed —
idempotently, by role — so a fresh node converges to "correctly equipped" without manual
babysitting. Per-platform install commands live in the spokes; the model is here.

## Hard requirements (the core)

For a **single node** to run the framework at all:

| Requirement | Role in the framework | Why it's hard |
|---|---|---|
| **git + a git host account** | Source of truth; the whole model is repo-centric. | Everything derives from version control. |
| **A config manager** (chezmoi) | Renders the repo onto the node ([05](05-chezmoi.md)). | Without it, "machines are derived" isn't real. |
| **An AI coding CLI** (Claude Code = reference) | The operator ([03](03-governance-rules.md), [12](12-agents-skills.md)). | It's who does the work under the rules. |
| **A secret store** (OS keychain / vault) | Runtime credentials, zero-in-git ([06](06-secrets.md)). | The alternative is secrets in git — forbidden. |

That's the whole floor: **four things on one machine.** You can run a meaningful personal-SRE
setup with nothing more.

## Hard-for-multi-node

The moment you have **more than one node** and want them to operate together, two more become
hard:

| Requirement | Role | Notes |
|---|---|---|
| **A private network** (Tailscale) | Nodes reach each other without public exposure. | Covered fully in [08 · Networking](08-networking.md). |
| **SSH with keys** | Remote administration, config pull, inventory. | Key-only, no passwords ([08 · Networking](08-networking.md)). |

If you're single-node, these are optional; add them when you grow. This section is about the
*tooling/installer* layer; the network substrate is its sibling, [08 · Networking](08-networking.md).

## Optional / enhancing tools

Add these when a project needs them — never preemptively:

- **A container runtime** (Docker / Podman / OrbStack / Colima — see [09 · Runtimes](09-runtimes.md)
  for the field and the licence question) — for self-hosted services. In practice the second thing
  most people install, and a stateful dependency in its own right.
- **An automation runtime** (cron and systemd timers are the honest floor; n8n, Node-RED, Windmill
  and others when you need events, state or a run history — see
  [14 · Workflows & automation](14-automation.md)) — for workflows and webhooks.
- **A documentation or content pipeline** (docs-as-code, or grounded generation — see
  [15 · Documentation & content generation](15-content-generation.md)) — when the corpus outgrows
  what you can hold in your head.
- **Browser automation** (a Playwright-class CLI) — for tasks that need a real browser.
- **Doc/diagram tooling** (pandoc, graphviz, d2, …) — for generating docs and diagrams.
- **The multi-node coordination layer** — session transfer, a fleet dashboard.

The framework's stance: **don't install or update tools speculatively.** A node carries the
tools its roles' projects require, and no more. Fewer tools = less surface, less drift, less to
keep current.

## The requirements matrix

Consult this when planning an adoption:

| Capability | Single node | Multi-node | Hard/Optional |
|---|---|---|---|
| git + host | ✅ | ✅ | **Hard** |
| Config manager | ✅ | ✅ | **Hard** |
| AI CLI (operator) | ✅ | ✅ | **Hard** |
| Secret store | ✅ | ✅ | **Hard** |
| Private network | — | ✅ | Hard (multi-node) |
| SSH keys | — | ✅ | Hard (multi-node) |
| Container runtime | optional | optional | Optional |
| Automation runtime | optional | optional | Optional |
| Coordination layer | — | optional | Optional |

## The installer pattern

Tools shouldn't be installed by hand-typed one-offs you forget — they should be **declared**,
so any node converges to having them. The framework's pattern is an **idempotent, role-aware
install script**, run by the config manager on apply ([05 · chezmoi](05-chezmoi.md)):

**Properties a good installer has:**

1. **Idempotent.** Running it twice is safe: it checks whether the tool is present at the right
   version and does nothing if so. Convergence, not blind reinstall.
2. **Role-aware.** It installs what *this node's role* needs. A `server` installer might set a
   service to start at boot; the same tool on a `workstation` installs on-demand.
3. **Absolute-path safe.** When run by the config manager's background/apply context, the
   environment is minimal — a bare `PATH` may not include your package manager. Reference tools
   by absolute path so the installer works in that stripped context, not just in your
   interactive shell.
4. **Loud on failure.** If an install fails, it says so (and where it logged), rather than
   failing silently and leaving a node half-equipped.
5. **Declarative about *what*, imperative about *how*.** The script names the desired
   tools/versions; the per-platform *how* (which package manager) is the platform's business
   — factor it so the same intent works across spokes.
6. **Proves the tool works by doing its job.** After installing, run it on a small sample input
   and check what it writes. `--version` proves only that the binary starts, and some tools exit
   non-zero on `--help` without an input, so a check on that exit code fails a good install. Seen
   in the source fleet: an installer for a file converter checked `--help`, and the converter
   exits 1 for `--help` without an input, by design. The installer now converts a bundled sample,
   then checks that the output exists and begins with the format's signature bytes.

**Sketch (platform-agnostic intent):**

```sh
# for each required tool:
#   if present at acceptable version -> report + skip
#   else -> install via the platform's package manager (absolute path)
#   on failure -> log loudly, non-zero exit
# role-conditional extras (e.g. enable-at-boot) guarded by the role variable
```

The skeleton ships a **generic installer template** (`skeleton/installers/`) embodying these
properties; you fill in your tool list and the platform spoke supplies the package-manager
specifics.

### Naming a new command

A wrapper or script you write becomes a command on `PATH`, and its name can already be taken. **A
`PATH` collision does not error. It runs the wrong program**, and which one wins depends on `PATH`
order, which can differ on every machine. Before settling a name, check three places:

- **`PATH` on every node**, not just this one: `command -v <name>`.
- **The package registries you use.** A name that is free on your machine may be a published package
  that ships a binary of that name (`npm view <name>`, `brew info <name>`, and so on).
- **The wrapped tool's former name.** The obvious name for a wrapper is often the tool's old one. In
  one fleet it was a deprecated name whose package was still published and still shipped a binary
  under it, so the wrapper would have collided on any machine that had it, and every reader would
  have expected the old tool.

### A command that installs a service

Some CLIs install a background agent as a **side effect of routine commands**: not only `setup` or
`install`, but `start`, `restart`, even `pair`. If the tool's own agent is how you run the service,
that is how the service gets created. If you run your own copy under your own service definition,
each of those commands quietly installs a **second** one beside it.

- **The symptom is flakiness, not an error:** two instances answer one endpoint, and a connection
  pairs, drops and asks again.
- ⚠ **The side effect outlives the command.** Run it once and the duplicate persists across every
  reboot. Deleting it treats a recurrence as an incident: it returns the next time someone runs the
  routine command.
- **Fix the reach, not the symptom.** Start your service through a **guard** that removes the tool's
  agent first; route the command that installs it through a **wrapper** that removes the agent
  afterwards; and **check that exactly one instance runs**. Make the guard fail loudly when it cannot
  start the real service: a guard that exits 0 because its dependency vanished reports a healthy
  service with nothing behind it.
- **Before running a CLI's setup, start or pair commands on a node that runs its own copy,** read
  what they do, or list the node's services before and after (for launchd, see
  [`platforms/macos.md`](../platforms/macos.md)).

## Keeping tools current (without churn)

Updates are a project, not a reflex:

- **Don't auto-update** everything on every apply — that's how a working node breaks
  unexpectedly. Update **deliberately**, when you choose.
- Some tools **self-update** (an app with its own updater); leave the updating to them — managing
  them via the package manager as well causes conflicts. Still check their version in each update pass: an
  updater set to ask first, or switched off, leaves the app behind without telling anyone.
- Track what's installed where, and update on a **cadence you control** (e.g. a periodic pass),
  not continuously. Note anything held back and why.
- A tool the framework installed via the package manager stays on the package manager's update
  path; a tool that self-updates stays on its own. Don't mix the two for one tool.

The principle: **a node's tooling changes when you decide it does**, and every change is
visible — never a surprise from a background auto-upgrade.

**"Deliberate" is about the decision, not the discovery.** It does *not* mean the operator waits to
be asked. Under [principle 11](03-governance-rules.md), the operator is expected to bring you the
available updates, with enough detail to decide; you approve, decline, or defer. Keeping the decision
while offloading the noticing is the whole trade — the alternative makes your attention the only
thing between the fleet and years of quiet drift.

**Automate the *noticing*, not the upgrading.** The posture above only works if you actually know
what's behind — otherwise "deliberate" quietly becomes "never". The framework ships that half:
a scheduled job inventories every node by install method and **emails you a digest**, upgrading
nothing (`fleet-update-check` in [`../skeleton/monitoring/`](../skeleton/monitoring/)). Two traps
it also covers, both of which this chapter warns about but can't catch by hand:

- **"Don't mix the two for one tool"** is detectable — `fleet-install-audit` flags any command
  backed by two package managers at once (a manual shim shadowing a formula, an npm CLI vs a cask).
- **Version-pinned container images are invisible to every package manager.** Pinning is correct
  for an appliance, but nothing tells you the pin is stale — you find out from a banner inside the
  app, if ever. `fleet-container-check` asks the registry instead.

Treat those two as **examples, not the list**. Both are instances of one recurring pattern — a class
of installed thing that nothing enumerates — and it also arrives as language-version managers,
hand-placed binaries, and *entire hosts* that were marked "manual" once and never retested. Patching
it case by case never converges; the fix is to reconcile **discovery against a registry** so anything
present-but-unregistered reports itself. See
[17 · Monitoring → the enumeration blind spot](17-monitoring.md) for the mechanism and the two rules
that keep it honest.

Worked end-to-end in [E16 · Health, alerting & the update digest](examples/E16-fleet-health-and-alerting.md);
the human runbook it feeds is [E10 · A deliberate fleet-update pass](examples/E10-fleet-update-pass.md).

> **Worked example:** [07a · Case study — the fix that installed its own outage](07a-case-package-manager-config-precedence.md) — a package manager writing system-level config above your own, and a hardening that protected the wrong environment.

Next: [08 · Networking](08-networking.md) — the private-network + SSH-key substrate that lets
nodes reach each other securely.
