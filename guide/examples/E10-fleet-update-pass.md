# E10 · A deliberate fleet-update pass

**Section E — fleet operations.** Back to the [catalog](../20-example-projects.md).

**What this shows:** the *maintenance* half made explicit — the **"don't auto-update; inventory
what's behind, update per machine, verify, note what's held and why"** runbook. Updates as a
governed **project**, not a reflex.

> Generic pattern, no personal config. `<placeholders>` are yours to fill.

---

## The scenario

Across your nodes, installed tools, packages, and services drift out of date. You want them
current — but **not** by letting everything auto-update (that's how a working node breaks
unexpectedly, mid-task). You want a **deliberate, reviewable pass**: see what's behind, decide
what to update, do it per machine, verify, and record what you're deliberately holding back.

## Why do it "the framework way"

The framework's stance on updates is explicit ([07 · Tools & requirements](../07-tools-requirements.md)):
**a node's tooling changes when *you* decide it does.** Auto-updating everything trades a small
convenience for the risk of a surprise breakage on an always-on node. So updates are a *project*
with a runbook — the operator inventories, proposes, and (with approval) applies, one node at a
time, and writes down the result.

## The shape

### 1. Inventory (read-only, free)

The operator surveys each node — reads are always free ([Rule 10](../03-governance-rules.md)):

```sh
# per node, per package source:
#   <pkgmgr> outdated            # system packages behind
#   npm outdated -g              # global CLIs behind
#   <language/tool> version checks
# note the "index staleness": some managers need a refresh before "outdated" is accurate
```

Produce a **backlog snapshot** — what's behind, on which node — and note it's a *floor* if any
index is stale.

### 2. Classify before touching anything

Not everything should be updated the same way:

- **Security updates first.** Where the checker can flag them ([§ 17, security updates](../17-monitoring.md)),
  they arrive the same day rather than in the weekly digest — still proposed, never applied without
  approval. For the methods that cannot be flagged, the digest says so by name.
- **Leaf tools** (CLIs, doc tooling) — low-risk; safe to bump.
- **Service runtimes** (a language runtime an app depends on, a container image) — update only in
  a **window**, with a restart + smoke test; never mid-use.
- **Self-updaters** (apps with their own updater) — **leave the updating to them**; don't also manage
  them via a package manager ([A3](A3-npm-global-cli.md)). But read their version in each pass: one
  set to ask before updating, or with its updater turned off, falls behind with nothing to say so
  ([four wrong labels](#updates-itself-is-a-claim)).
- **Platform/OS + anything that reboots** (a NAS, a Windows box) — schedule for a quiet window; a
  reboot may drop mounts/services other nodes depend on.
- **Turning off an always-on node's automatic OS updates can turn off its malware definitions too.**
  On macOS these are separate settings in `/Library/Preferences/com.apple.SoftwareUpdate`: system data
  files — malware definitions and the like — (`ConfigDataInstall`) install **without a restart**, while
  security responses (`CriticalUpdateInstall`) and OS updates (`AutomaticallyInstallMacOSUpdates`) can
  restart the machine. A server can keep the restarting two off, recorded with the reason, and still turn
  the data files on; then check they arrive (`xprotect version`). In the source fleet all three had been
  off on the always-on node with no reason recorded, and its definitions were months out of date.
- **Vendor channels that stall** — a tool can be installed *through* a package manager whose
  channel **lags or freezes**: a third-party app-store repo that quietly stopped publishing, a
  distro repo far behind upstream. **"Auto-update is on" does not mean "current"** — an automatic
  channel that's stalled is doing no good. For these, know where the vendor's *own* latest lives,
  and **track them manually** (a periodic check against upstream) if the built-in channel doesn't
  advance them. A security-sensitive tool stuck years behind on a "self-maintaining" box is exactly
  the drift a deliberate pass is meant to catch.

⚠ **Before calling an update a security fix, read the full version on both sides.** A program's own
`--version` can leave out part of it. In the source fleet a database server printed three numbers of a
four-number version. Compared with the vendor's release notes it looked one security release behind, and
the update was approved; the fix had been installed weeks before. Reading the package version just before
applying the update saved a needless restart. Ask for the package by name on both sides, or for the
image's own version variable if it has one (`printenv <NAME>`: that one only, since a full list prints
secrets too). An image that compiled the program itself has no package to ask.

```sh
docker exec <container> rpm -q <package>                    # what runs now (dpkg -s on Debian images)
docker run --rm --entrypoint rpm <new-image> -q <package>   # what the update would bring
```

### *Updates itself* is a claim

When the source fleet checked the programs it had recorded as *updates itself*, the label was wrong for four of them,
on at least one computer:

- **Three only ask.** They look for an update and wait for somebody to say yes. One of them looks only while it is
  open, and sat behind for weeks on a computer where nobody had opened it.
- **For the fourth, no updater of its own was found.** It came from a package manager, and moved only with that.

It also went the other way: one program's settings said that automatic updates were off, and it updated itself all the same.
**So believe the version, not the label or the setting.** Read what is installed, twice, some weeks apart, with nobody
having updated it: only then is *updates itself* something you have seen.

Then keep it on the list. If it is behind for longer than an ordinary update may wait (step 5), the question is no longer
*shall we update it?* but *does its updater work?* The starter checker asks that under HELD, for programs that a package
manager also knows. For the others, read the version in each pass.

### 3. Update per machine, verify, record

- One node at a time; **refresh the index first**, then update the classified-safe set.
- **Back up before anything material** ([Rule 4](../03-governance-rules.md)); the apply/update on a
  node is **gated** ([Rule 1](../03-governance-rules.md)).
- **Verify** after: services still up, tools resolve, a quick smoke test. For a container, check the
  app's own version, not the image tag: some images install the app into a volume once and never
  upgrade it ([C7](C7-container-runtime-stack.md)).
- **After an automatic repair or migration, compare access settings with the backup.** A tool's own
  repair command can widen access to make things work. In the source fleet, a chat bot's repair step
  added a wildcard to its allowed-senders list, because a new release required one for the mode it
  was in, so by its settings the bot would accept messages from anyone. The checks after each update
  looked at health, not access, so nothing noticed until a later pass compared the settings with the
  design and the backups taken before each pass. The fix was a different mode: an allow-list naming
  the one permitted sender. After every repair or migration command, compare who may reach the tool,
  and what it may run without asking, with the copy you took before. *Found by that comparison; the
  allow-list is in place, but that a stranger's message is now refused has not been tested.*
- **Before a major upgrade of a CMS that has a theme validator,** run it against your theme and tag the
  running image as a rollback before pulling the new one (done this way for one CMS in the source
  fleet). The fresh backup comes first, as before every upgrade ([rule 16](../03-governance-rules.md)).
- **Keep same-role nodes symmetric** ([Rule 7](../03-governance-rules.md)) — update a `workstation`
  as a canary, then mirror to the other same-role nodes.
- **An install upgrades what it depends on.** `brew install X` also upgrades X's outdated
  dependencies that are already installed. List them first (a dry run) and include them in the
  approval, or the approval covered less than what happened.
- **Bump the pin in the same change.** A tool upgraded by hand leaves your provisioning script's
  pinned version behind, and a rebuilt node quietly reinstalls the old one — in one fleet, a version
  with a published vulnerability.
- **Upgrade through the provisioning line, not a bare reinstall.** A tool installed with optional
  features (extras) loses them when it is reinstalled without them.
- **On an unattended Mac, look at the screen afterwards** — an upgraded program can be waiting on a
  privacy prompt nobody sees ([17c](../17c-case-the-check-that-stopped-the-server.md)).

### 4. Track it — including what you held back

Registry row + a `PLAN.md` ([04 · Structure](../04-structure.md)) with the **backlog snapshot**,
what you updated, and — importantly — **what you deliberately held back and why** (a pinned
version, a runtime you're not ready to bump). Held-back items are a *managed* backlog, not
forgotten work ([Rule: no undocumented deferral](../03-governance-rules.md)).

### 5. Put a limit on waiting

> ⛏ *In use in the source fleet for about two weeks. The starter checker in `skeleton/monitoring/` has a simpler
> version, tested but not yet lived with.*

**Why a plain list wasn't enough.** At first the digest gave every update it found the same line, every week. The same few
pinned programs stood in it for weeks, and nothing moved. When no line is more urgent than the next, people stop reading,
and then the one that matters goes unread too. What else was turned down:

| Turned down | Why |
|---|---|
| Update automatically | nothing is updated without the owner's yes, least of all a service that holds data |
| One limit for everything | a fix for a security hole can't wait as long as a new icon |
| Count versions, not days | one program releases every week and another once a year |
| An email for each overdue item | too many emails. One health row turns red, once, and the digest has the details |

An update nobody decides on waits forever. A limit turns that into a question with a date:

| Kind of update | May wait |
|---|---|
| Security | 7 days |
| Routine | 30 days |
| A service that holds data, or any major version | 60 days, and it comes as a proposal with a backup |

- **Count from the first newer release, not from the latest.** Otherwise every new release starts the clock again.
- **Two ways to count.** The source fleet looks up release dates, one lookup for each kind of package, and an update
  without a date is *age unknown*: never *current*, and it never turns the row red. The starter counts from the day it
  first saw the update. That works for every package manager without a lookup, but it can't tell how long an update
  had waited before the first run, and it starts again if its record is lost.
- **Past the limit, one health row turns red and one email goes out.** Nothing is installed.
- **Two things clear it:** the update, or a recorded decision to hold it, with a reason and a date to look again. When
  that date passes, the item is overdue again. A frozen version must have a date, or a condition the checker can test
  itself, such as *a newer release than this one exists*.

A trial run listed a couple of dozen overdue items. The owner answered them together, and most became holds with a date.
Later a hold ran out, the row turned red, and the tools were updated the next day. A second row, for **sources that could
not be read**, led to a fault: two new container checks had never worked in the scheduled job, because the program they
needed wasn't on its `PATH`.

**The numbers are a choice, not a measurement.** Three months after they were set, they are to be looked at again, against
what turned red and what was done about it. If, after the first clear-out, most
red rows still end as *hold it a bit longer*, a limit is too short.

### A proposal, filled in

[Principle 11](../03-governance-rules.md) says what a proposal carries. This one is reconstructed from the record of
an update that was made, with the names left out. Three answers were never written down, and it says so: that is the
use of a form.

| | |
|---|---|
| **What, and where** | A tool that indexes code, on both workstations |
| **Current → available** | `1.4.0` → `1.4.3` *(made-up numbers; a real one names both)*. Read from the package index, and with the installer's own list of outdated tools |
| **Why it matters** | Security: the new releases take secrets out of the text before the tool sends it anywhere, and close three ways to misuse it |
| **What could break** | The format of its cache changes, so the first run reads some files again |
| **Backup** | The files it installs for the assistant, and the assistant's own rules file, copied first. *Restore tried: not recorded* |
| **Rollback** | Put the old pin back and run the installer again. *Tried: not recorded* |
| **Recommendation** | *Not recorded. Add yours:* for example, update both, one after the other |

⚠ **A proposal can look complete and miss the fact that matters.** One runtime update was approved and installed, and
changed nothing: the service it was meant for had the old version's path written into its start script. *What uses
this, and how does it find it?* belongs under *what and where*.

### What a digest looks like

The source fleet's format, with made-up tools and numbers. The starter's opens much the same way, and then lists
everything by computer. **Never publish a real one:** it lists what you run and what isn't patched yet.

```
Update state — 1 OVERDUE · 1 behind within the limit · 1 held by decision · 1 source UNKNOWN
== Overdue (1) ==
  OVERDUE    server   npm        <app> 2.4.1 → 2.6.0   behind 64 d · stateful or major (limit 60 d) · propose with a fresh backup
== Behind, within limit (1) ==
  behind     laptop   brew       <tool> 1.2 → 1.3      behind 9 d · routine (limit 30 d)
== Held by decision (1) ==
  frozen     server   container  <database> 8.4 → 9.0  look again <date>
== UNKNOWN (1) ==
  UNKNOWN    laptop   unreachable since <date>
```

The last section matters most. *Couldn't read it* is its own answer, and never *up to date*.

## Maintenance — the ownership half (this example *is* maintenance)

- **Cadence, not continuous.** A periodic pass (e.g. monthly for leaf tools; every two months for services,
  and at once on an advisory, which keeps you inside the limits above) you *drive*, rather than background auto-upgrades.
- **The held-back list is living** — revisit it each pass; a pin you added for a reason may be
  ready to lift.
- **Watch for the platform gotchas** — some updates can't be driven headless (e.g. an OS package
  manager that needs an elevated interactive session; a NAS that updates via its own UI) — note
  those as "do at the machine," don't pretend they're automatable.
- **But separate "can't be automated" from "we never checked."** Write down *which half* is
  blocked: **installing** frequently needs an elevated session while **detecting** does not, and
  conflating them silently drops a whole node out of your inventory. Label an unassessed node
  `not-audited`, never `manual` — "manual" reads as a decision someone made, so nobody retests it,
  and the node accrues updates for years while the digest reports the fleet as fine. Re-test the
  premise each pass; a CLI you believed absent may simply not be on the non-interactive `PATH`.
- **Detection commands must be genuinely read-only.** Check the help text before scheduling one:
  some "check for updates" subcommands will also *apply* them according to a stored preference,
  which turns an unattended inventory into an unattended upgrade.

## What you learn from this example

- **Updates are a governed project, not a reflex** — inventory → classify → update-per-machine →
  verify → record.
- **Classification matters** — leaf tools, service runtimes, self-updaters, and OS/reboots each get
  different handling.
- **Write down what you held back** — a visible backlog is a managed backlog; silent staleness is
  the failure mode.

## Adapt it

In **your** repo: run the inventory across your nodes, classify the backlog, update the safe set
per machine (canary → mirror), verify, and record the pass — including the held-back list — as a
recurring project.

**Related:** [07 · Tools & requirements](../07-tools-requirements.md) ·
[A3 · one install method](A3-npm-global-cli.md) · [Rule 4 + Rule 7](../03-governance-rules.md) ·
[16 · Multi-node](../16-multinode.md) ·
[E16 · Health + alerting](E16-fleet-health-and-alerting.md) (automates this inventory into a weekly digest) ·
[catalog](../20-example-projects.md).
