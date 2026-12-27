# skeleton/monitoring — fleet health, failure email, and an update digest

Reusable tools + templates that answer two questions without you going to look — *is it still
working?* and *what has fallen behind?* — and tell you by email when the answer is bad. Everything
here is **notify-only**: it surfaces work and raises alarms, it never auto-mutates a running node.

1. **App/infra health checks** — Gatus runs a battery of functional checks (API status + body +
   latency, not just up/down) and **emails you when one fails**.
2. **Local checks a remote prober can't do** — a service with no listening port, a local mount,
   the monitor itself (`fleet-local-check`).
3. **An update digest** — a weekly job inventories what's behind on every node, **by install
   method** — including **pinned container images**, which no package manager can see
   (`fleet-update-check` + `fleet-container-check`). It **upgrades nothing**; you run the
   upgrades deliberately (guide example **E10**).
4. **An install-method audit** — catches one command installed two ways, the trap that makes
   upgrades break confusingly (`fleet-install-audit`).
5. **Failure email** — a standalone SMTP path (e.g. an app password) shared by all of them, so
   alerting still fires when the rest of the stack is down (`fleet-mail`).
6. **A first backup** — the folders you name, in one dated archive that is restored and compared before it
   is kept (`fleet-backup`). The one tool here that writes something you asked for: the archive.

The worked narrative is **[`guide/examples/E16-fleet-health-and-alerting.md`](../../guide/examples/E16-fleet-health-and-alerting.md)**. This folder is the parts.

## Files

| File | What |
|---|---|
| `fleet-mail` | SMTP mailer — Python 3, standard library only; reads `mail.env`; used by the digest + any script alert |
| `fleet-update-check` | the digest; reads `fleet-nodes.conf`; notify-only; local + SSH nodes. Also **reconciles** declared install methods against what is actually installed, and reports anything present-but-undeclared — a hand-maintained list only ever contains what someone remembered to add |
| `fleet-local-check` | local-only probes Gatus can't reach; reads `local-checks.conf`; email on state change |
| `backup-compare` | a weekly comparison of a backup's source with its store, from its own listings; writes a state file the `backup-compare` check reads (§ Backups) |
| `fleet-backup` | a small backup that restores each archive it makes and compares every file; writes the status file the `backup` check reads (§ A first backup) |
| `fleet-install-audit` | generalized install-method conflict detector across nodes; email on state change |
| `fleet-container-check` | pinned container images with a newer upstream release (read-only; folded into the digest) |
| `fleet-install-audit.plist.template` | after-install WatchPaths trigger (runs the audit `--local`) |
| `fleet-binaries.conf.template` | hand-placed binaries registry (reconciled against discovery; `upstream` rows version-checked) |
| `fleet-update-decisions.conf.template` | update decisions with a reason and a revisit date |
| `fleet-composes.conf.template` | the compose stacks to check for image updates (reconciled against discovery) |
| `fleet-nodes.conf.template` | your node inventory (`role | ssh-target | os | methods [| discovery folders]`) |
| `local-checks.conf.template` | typed local checks (`service`, `mount`, `http`, `command`, `hash`, `synclag`, `prompts`, `settings`, `backup`, `backup-compare`, `updates`) and the `solo` / `away` directives |
| `fleet-backup.conf.template` | what `fleet-backup` copies, where to, and how many archives it keeps |
| `backup-compare.conf.template` | what `backup-compare` compares: the source, the store, the AWS profile it lists with, the backup's filter file |
| `managed-settings.conf.template` | the settings registry the `settings` check reads: the readers, the row format, examples |
| `fleet-local-check.plist.template` | launchd timer for the local probe (every 15 min) |
| `mail.env.template` | SMTP secret stub for `fleet-mail` (host-local, chmod 600) |
| `gatus-mail-relay` + `.service` | sends Gatus alerts through `fleet-mail` (your subject format); localhost only, hardened unit |
| `gatus-config.yaml.template` | Gatus endpoints (infra + apps), alerting through the relay (Gatus's own email provider as the documented alternative) |
| `gatus.env.template` | SMTP secret stub for Gatus (root-owned on the Gatus node) |
| `gatus-smtp.dropin.conf` | systemd drop-in so Gatus loads the SMTP env |
| `fleet-update-check.plist.template` | launchd weekly timer (macOS always-on node) |
| `fleet-security-check.plist.template` | launchd daily timer for `fleet-update-check --security` (09:30) |
| `fleet-backup.plist.template` | launchd daily timer for `fleet-backup` (12:30, or at the next wake) |
| `bootstrap-monitoring.sh` | puts the tools and their config in your repo (`--repo`), or straight onto this computer; loads the timers (`--with-timer`, `--timers-only`) |

## Quick start (the update digest + failure email)

**If `bootstrap.sh` made your repo, the tools are in it**, under `home/`, and chezmoi installs them; follow
`docs/onboarding/PLAN.md` there. To add them to a repo you already have, whose `.chezmoiroot` says `home`:

```sh
./bootstrap-monitoring.sh --repo <your repo> --role <this computer's role>    # uncommitted; keeps what is there
```

⚠ chezmoi then installs them on **every** computer that applies that repo, over any settings of the same name there. If
it serves several, keep them off the others first, with a condition in `home/.chezmoiignore`
([05 · chezmoi](../../guide/05-chezmoi.md)).

**Every example row in the config files is off.** Two things are filled in: this computer's row in
`fleet-nodes.conf`, with the update methods found on it, and one health check, whether the disk is nearly full.

**Without such a repo,** on your **always-on** node (the one that can SSH to the rest of the fleet):

```sh
./bootstrap-monitoring.sh --with-timer          # installs the tools, seeds config, loads the timers
$EDITOR ~/.config/fleet-monitoring/mail.env         # SMTP_PASSWORD + from/to (chmod 600)
$EDITOR ~/.config/fleet-monitoring/fleet-nodes.conf # your nodes
fleet-mail --kind Report --source Test --text "hello" --body "it works"   # confirm mail works
fleet-update-check --dry-run                        # preview; drop --dry-run to email
```

Remote nodes are reached over SSH (key auth, `BatchMode`); the launchd context inherits your
SSH keys, so the scheduled run reaches them the same way. Unreachable nodes are noted and
skipped, not an error: a laptop asleep is normal.

The digest answers two questions. The weak one is *"is anything I check out of date?"*. The one
that matters is *"what is installed that **nothing** checks?"*

And it opens with a third: *"what has waited too long?"*

- **How long an update may wait.** A security fix is **OVERDUE** after 7 days, a routine update after 30, a major version
  or a database after 60. `FLEET_LIMIT_SECURITY`, `FLEET_LIMIT_ROUTINE` and `FLEET_LIMIT_MAJOR` change the numbers
  (set them where the digest runs: for a timer, in its plist or unit; `--record` and `--dry-run` use the last digest's).
  The days count from when this checker **first saw** that the installed version was behind, so a newer release does
  not start them again, and every package manager is covered without looking up release dates. It cannot know how long
  an update had waited before the first digest, and the digest says since when it has been counting. The days are kept
  in `updates.state`, beside the node list; if that file is lost, they all start again from that day.
  - An update clears it, or a decision with a date: a held update leaves the lists and comes back on that date.
  - Turn on the `updates` row in `local-checks.conf` after the first weekly digest. It turns red the day something
    becomes overdue, and when the digest itself has stopped.
  - After an update pass, `fleet-update-check --record` reads everything again and saves it, without an email.
  - Not covered: container images, which have a revisit date on their pin instead, and anything checked by hand.
- **Coverage.** Declared methods are reconciled against what is actually installed:
  - **UNDECLARED:** installed, but nothing checks it.
  - **NO CHECKER:** declared, but the tool has no code for it. It is never reported as
    "current".
  - **GAP (`?name`):** a known gap.
  - **NOT AUDITED:** nobody has looked.
  - **Excluded (`!name`):** stays counted.
- **Hand-placed binaries** (`fleet-binaries.conf`): executables no package manager owns are
  discovered and reconciled against the registry, and `upstream` ones are version-checked against
  GitHub. An unregistered one is reported, and so is a registered one that's gone. A registry path
  may be absolute or `~/…` (the node's own home folder).
- **Decisions** (`fleet-update-decisions.conf`): what you decided not to take, and why. One whose
  revisit date has passed is flagged again. A hold with **no** revisit date (`-` on any decision but
  `self-updating`) is accepted but listed every run as `NO REVISIT DATE`, and it holds nothing: the update stays in
  the lists and becomes overdue like any other. A row matches the update's name; for `winget` that is the Id, and
  for macOS its name with the major version, such as `macOS 27`. What a row holds is listed under HELD. If your
  update isn't there, the name doesn't match, or the date is missing or past.
- **Nodes nobody checks** read as such: a node whose only method is `manual` shows `MANUAL (not
  checked)` in its header and `MANUAL` in the summary, and one with no method this tool can check shows
  `NOT CHECKED` (`NOT-CHECKED` in the summary) — never "current" or "ok".
- **Windows:** declare `winget`. Detection runs over SSH, from the cached index, but over SSH winget can
  answer *"Access is denied"*. In the source fleet a checker read that as "nothing to update" for several
  weekly runs before anyone noticed. This skeleton's checker treats a refusal, a non-zero exit (unless
  winget printed its "no upgrades" message, whose exit code is not verified), or an answer that is
  neither an upgrade table nor that message as a failed check (an error), never as nothing outdated. This is tested against sample output in the tests, not yet against
  a live Windows host.

**What the checker changes: only package indexes, and only with `--refresh`.** Otherwise it changes
nothing on a node. `--refresh` updates the brew and apt package *indexes* (`brew update`,
`sudo -n apt-get update -qq`), never a package, and does
it **first**, so the security scan and the update lists read the same index. A refresh that fails is an
error in that node's block, and the digest header names where it failed instead of claiming the indexes
were refreshed. Every brew call runs with `HOMEBREW_NO_AUTO_UPDATE=1`, so a run without `--refresh`
never updates Homebrew's index behind your back. A lookup that could not answer (PyPI, GitHub, a
registry) is an error, never an update and never "current". An index refresh changes a cache, not what
is installed; if your rules count even that as a change for an unattended job, drop `--refresh` from
the job (the shipped plist passes it).

⚠ **On a Linux node, `--refresh` needs `sudo` without a password for that one command** (`sudo -n` never
prompts). Without it, every weekly digest shows the refresh as failed on that node, which is now true
rather than hidden. Either allow exactly the command the tool runs for the checking user in `sudoers` (a
line such as `<user> ALL=(root) NOPASSWD: /usr/bin/apt-get update -qq`, edited with `visudo`; sudoers
matches the arguments exactly, so the `-qq` must be there), or run that node's checks
without `--refresh` and accept a slightly older index.

A malformed row in any of these files is reported, never skipped.

## Security updates — the same day, not in Monday's digest

`fleet-update-check --security` (daily, from `fleet-security-check.plist.template`; `bootstrap-monitoring.sh
--with-timer` loads it) runs only the security classifiers and sends **one** Alert listing the **new** items;
nothing new, no mail. The weekly digest has a **Security-relevant** section near the top. Sources with a signal:
`apt` (the distribution's `-security` suite, matched for any release) · `uvtool` and `pipx` (PyPI's known
vulnerabilities **of the installed version**, withdrawn advisories ignored) · `npm` globals (OSV). Every
other declared method is **named** as unflaggable in every digest and alert, so "no flag" never reads as
"safe". Each source has a **canary**, checked every run: for PyPI and npm a package version known to be
vulnerable; for `apt`, the security suite's index must be in apt's cache (`apt-cache policy`) and every line
of `apt list --upgradable` must parse. A canary that fails marks that source *flagging broken*, never
"nothing found". Alert state lives in
`$FLEET_SECURITY_STATE`, is saved only after the mail went out, and forgets a fixed item only when its source
answered; the weekly digest flags a daily run that has stopped (more than two days old). Guide § 17,
*"Security updates: raised the same day, and honest about what cannot be flagged"*.

## Gatus (health checks + alerts)

Gatus usually runs on a small always-reachable node (a **gateway/Pi**) so it can see the fleet
independently. Native install (a single Go binary + `config.yaml`).

**Its alerts go through `gatus-mail-relay`**, so they carry your subject format like every other
fleet email. Gatus hard-codes its own subject (v5.36: `<group>/<name>: Alert triggered`), so its
`custom` provider POSTs each alert to the relay on the same host (127.0.0.1 only). The relay builds
the subject with `fleet-mail` and sends it:
`[Fleet/Alert/Apps/api] api: triggered`. The endpoint name is repeated after the bracket because a
mail client may group conversations while ignoring a leading `[tag]`.

```sh
# 0. directories
sudo install -d -m 755 /etc/gatus /usr/local/lib/fleet-monitoring

# 1. the relay + the fleet-mail it imports (the same file your other nodes run)
sudo install -m 755 gatus-mail-relay fleet-mail /usr/local/lib/fleet-monitoring/

# 2. SMTP secret (root:600; systemd hands it to the relay read-only — no copy, no user access)
sudo install -m 600 gatus.env.template /etc/gatus/gatus.env             # then fill every line

# 3. prove the relay, then start it BEFORE Gatus points at it (the reverse is a window of lost alerts)
RELAY_FLEET_MAIL=/usr/local/lib/fleet-monitoring/fleet-mail \
  python3 /usr/local/lib/fleet-monitoring/gatus-mail-relay --self-test    # must be ALL PASS; sends nothing
sudo install -m 644 gatus-mail-relay.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now gatus-mail-relay
curl -s http://127.0.0.1:8099/health                                      # "ok 0 sent, 0 failed, 0 rejected"

# 4. config (fill every <placeholder>; conditions verify function, not just reachability)
sudo install -m 644 gatus-config.yaml.template /etc/gatus/config.yaml   # then edit
sudo systemctl restart gatus
```

Prefer Gatus's own email provider (its fixed subject; add a second mail filter)? Use the commented
`email:` block in the template instead, and give *Gatus* the credential with the drop-in:
`sudo install -m 644 gatus-smtp.dropin.conf /etc/systemd/system/gatus.service.d/10-smtp-env.conf`.

**Watch the relay from another node.** It is now a single point for every health-check email, and a
dead relay cannot report its own death. From your always-on node, through *its* mail path, add to
`local-checks.conf` (a `command` exiting 3 is UNKNOWN, so an unreadable journal never passes as clean,
and `ssh` exits 255 only when it cannot connect, so each line turns that into 3: a node you cannot
reach is unknown, not failing):

```
command | gatus relay up     | ssh <gatus-host> 'systemctl is-active --quiet gatus-mail-relay && curl -sf http://127.0.0.1:8099/health >/dev/null'; rc=$?; [ $rc -eq 255 ] && exit 3; exit $rc
command | gatus alerts sent  | ssh <gatus-host> 'J=$(sudo -n journalctl -u gatus --since -20min --no-pager) || exit 3; ! printf %s "$J" | grep -q "Failed to send an alert"'; rc=$?; [ $rc -eq 255 ] && exit 3; exit $rc
```

And because the relay's two files were installed **by hand**, compare them with your repo copies
after every change to `fleet-mail`. A fix that reaches every other node through the config manager
never reaches this one on its own.

Gatus needs a `gatus.service` unit, which a bare binary does not bring with it. If you have none,
this minimal one (hardened; as written it suits the template's in-memory storage) goes at
`/etc/systemd/system/gatus.service`, run as a dedicated system user
(`sudo useradd --system --no-create-home --shell /usr/sbin/nologin gatus`):

```ini
[Unit]
Description=Gatus health checks
After=network-online.target
Wants=network-online.target

[Service]
User=gatus
Group=gatus
Environment=GATUS_CONFIG_PATH=/etc/gatus/config.yaml
ExecStart=/usr/local/bin/gatus
Restart=on-failure
RestartSec=10
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true

[Install]
WantedBy=multi-user.target
```

Then `sudo systemctl daemon-reload && sudo systemctl enable --now gatus`.

⚠ **In-memory storage re-sends every open alert each time Gatus restarts** — after every config edit,
for instance — because it forgets which alerts it already sent. If those duplicates matter, use sqlite
(`type: sqlite`, `path: /var/lib/gatus/data.db`) and add `StateDirectory=gatus` to the unit:
`ProtectSystem=strict` makes everything else read-only, and without it Gatus cannot open the file. The
cost is many small writes a day, which matters on an SD card.

**Test the alert path** before trusting it: add a throwaway endpoint that fails immediately
(`url: "tcp://127.0.0.1:1"`, `conditions: ["[CONNECTED] == true"]`, `failure-threshold: 1`),
confirm the email lands, then remove it. Pointing the config at a service that's up is not proof
the *alert* works — only an induced failure is.

## Local checks (what Gatus can't reach)

Gatus checks anything reachable over the network. Some things aren't: a **service with no
listening port** (an outbound bridge/agent), a **local network mount**, the **monitor itself**
(if Gatus is down it can't alert on its own outage), or a check that needs **local DB/CLI
access**. `fleet-local-check` runs on the node that *can* see them, driven by
`local-checks.conf` — typed checks (`service`, `mount`, `http`, `command`, `hash`, `synclag`, and the
ones below). It
emails when a check **transitions** or fails on its first run (a state file dedups), so a 15-minute
cadence never spams. The combined email opens with what needs reading: a count line, then the failing
checks (new ones first, marked), then what recovered this run and what could not be checked, and only then
every check in config order.

Two directives change how a check *alerts*: **`solo | <name>`** gives it its own email (it stays in the
combined digest's body but no longer triggers it — one event, one mail), and **`away | <name>`** marks a
target that may simply be away, such as a laptop, whose unknowns never escalate. If an email fails to
send, only the checks it covered keep their previous state, so the next run sends that one again. A
`synclag` directory may be `host:path`, read over SSH by that node's own clock.

**`prompts | <name> | local | <ssh-host>`** (macOS) alerts on a privacy prompt left waiting on a Mac's
screen for five minutes — the failure in [guide 17c](../../guide/17c-case-the-check-that-stopped-the-server.md),
where a scheduled job's read of a share waited on a prompt nobody could see. Not every unanswered request
is on a screen: a few never show a dialog and are never answered, so nothing can ever close them. One with
no dialog and no answer counts for its first day (an iCloud Drive request logs no dialog either, yet is
real), then is listed on the row as *not counted*; one that showed a dialog fails until it is answered. It
reads macOS's privacy log (only the per-user service's requests; a log with no traffic is UNKNOWN, not
clean), keeps its scan position in `$FLEET_PROMPT_STATE`, and neither a dry run nor a failed read of the
log advances it — that window is read again next run. Make it `solo` so it mails on its own, and mark a
laptop's row `away`. Its tests use a recorded log; prove the live path once with a real prompt. To stop the
prompts at their source, see [`../launcher/`](../launcher/).

**`settings | <name> | <registry file>`** reads every setting you **decided** to keep, live, on its node — one
result row per registry line, so each revert alerts on its own ([guide § 17](../../guide/17-monitoring.md),
*"Settings the platform owns"*). Rows name a **reader** from a fixed set (JSON or INI keys, kernel settings,
unit state, macOS preferences, file modes, Tailscale preferences; Windows service start types and registry
values over SSH) and **never carry a command**; every argument is checked against its reader's pattern before
it reaches a shell. One round trip per node; a value that is not there is **drift** (for the readers whose
names the platform defines — kernel settings, units, Windows services — a missing name is unknown: the
reader no longer matches); a node that does not answer is unknown. Template and reader list: `managed-settings.conf.template`. The `mount` probe stats the
mount point in a child process with a time limit, so a dead server cannot freeze the checker.

**`updates | <name> | <state file> | <max days>`** reads what `fleet-update-check` saved: red from the first day an
update is overdue, naming it, and red when the last digest is older than `<max days>` (8 for a weekly one).

Every check has **three outcomes**: OK, FAIL, or **UNKNOWN**, when the probe itself could not
answer (a timeout, an unreadable mount table, a `command` exiting 3). An unknown keeps the previous
state and sends no mail. Four in a row become a failure that says *"could not determine state for 4
consecutive runs"*, because an hour of blindness is itself an outage. A config line that doesn't
parse is reported as a failing check, never skipped.

```sh
$EDITOR ~/.config/fleet-monitoring/local-checks.conf   # seeded by bootstrap
fleet-local-check --dry-run                             # preview; drop --dry-run to arm it
```

Two gotchas worth internalizing (both cost real debugging):

- **Enumerate services, not containers.** It's easy to build a monitoring list from
  `docker ps` (or your container UI) and silently miss **native** services — a launchd/systemd
  agent, a gateway daemon. List what's *running*, by role, not what's *containerized*.
- **`mount` checks avoid reading the share, but they are not free of I/O.** On macOS, a scheduled
  job's first read *inside* a share can raise a privacy prompt that waits until someone answers it: on an
  unattended Mac, a hang on a schedule ([macOS platform notes](../../platforms/macos.md)).
  `fleet-local-check`'s `mount` type therefore checks the mount point and the mount table instead.
  ⚠ Both still touch the network. `os.path.ismount()` stats the mount point, and an unreachable
  server reads as "not a mount point". Reading the mount table can block on an unresponsive server.
  So the probe retries, and a table it cannot read is **UNKNOWN**, not "unmounted" (guide § 17,
  "A probe that could not answer has not told you anything"). For genuine hung-detection, use a
  `command` check that reads inside the share (it has a 30-second limit, and a timeout is UNKNOWN),
  run by a program macOS has approved.
- **Watch what your config manager doesn't deploy.** A script installed by hand on a node it
  doesn't manage, or staged by it but installed by hand because the live path needs root, falls
  behind the repo silently. `hash` compares the file that runs with the repo copy. For the first
  kind, write the installed side as `host:/path`: it is read over SSH, and an unreachable node is
  UNKNOWN. And
  `synclag` checks that sync is actually happening, since a status command that never fetches reports
  "clean" while days behind. Name the sync job and it also checks that the job's last run
  succeeded, because a fresh fetch followed by a failed apply passes every fetch-based check.

## A first backup: `fleet-backup`

For a computer's documents and settings, on the day you set it up. Name the folders, and a disk or a share to copy them
to, in `fleet-backup.conf`:

```
to      | /Volumes/Backup/archives
include | ~/Documents
exclude | node_modules
exclude | ~/Documents/Old videos
keep    | 14
```

```sh
fleet-backup --dry-run      # how many files, how much, where to, what is left out; writes nothing
fleet-backup
```
```
copied:       1204 file(s), 310.4 MB, to /Volumes/Backup/archives/fleet-backup-laptop-7f3a9c-20300115-123000.tar.gz (120.9 MB)
restore test: all 1204 came back identical
kept:         3 archive(s) of this computer, of at most 14
```

**It proves each archive before keeping it.** It restores the whole archive into a scratch folder, with the `tar`
command you would type yourself, and compares every file and link with what it read. If one is missing, extra or
different, or a file changed or a disk went away while it was being copied, the run fails, the new archive is deleted
and the older ones stay. Only after a success does it delete its own oldest archives beyond the number you keep.

**It says what it could not copy.** A file or folder it can't read fails the run before anything is copied, and all of
them are listed at once. A share mounted inside a folder is left out, and named: give it a row of its own if you want it.
An `exclude` row with a path that matches nothing is named too, since it is usually a typing mistake.

**It refuses a folder on the same disk** as what it copies, because one dead disk would take both. It also refuses one on
the disk that holds your home folder or the system: that is what the empty folder of a backup disk looks like when the
disk isn't connected. `same-disk | yes` allows both. ⚠ Two partitions of one disk look like two disks.

**Several computers can share one config and one folder.** Each archive is named after the config, the computer and
six characters made from its hardware's or system's own number, and each computer deletes only its own. When you
replace a computer, the old one's archives stay until you delete them. A second config, such as
`before-a-change.conf`, has its own archives and its own status file (`--config`).

**To get something back,** always into a new folder. In there, each file is under its full path:

```sh
mkdir ~/restored && tar -xzf <archive> -C ~/restored
```

**To be told when it fails or stops running,** turn on this row in `local-checks.conf`, with the hours that fit how often
it runs. It only works if the health check itself runs on a schedule:

```
backup | my backup | ~/.config/fleet-monitoring/fleet-backup.status | 36
```

What it is not:

- **Encrypted.** Keep the archives where only you can read them, and never in a repo.
- **For a media library, or a program's live files.** Each archive is a full copy, and a file that a program keeps
  changing (a database, a browser's profile) fails the run: exclude it, use that program's own export, and copy that.
- **Off-site.** The next section and [B21](../../guide/examples/B21-offsite-backup-to-cold-storage.md) are about the
  copy that survives a fire.
- **A test of the disk itself.** The restore runs right after the copy, and the computer may still have the archive in
  memory. Now and then, open a file from an **old** archive.
- **A copy of a Mac's extra notes on a file,** such as Finder tags. Contents, names, dates, permissions and links are
  kept.

*New here: written for this starter, not taken from the source fleet, so it has no history of real nights yet. Tested
on macOS and Linux with real files, with 23 of the planted defects. Tried only by renaming a folder halfway, not with a
real disk or share: one that disappears during the copy. Not tested: files that iCloud keeps only online.*

## Backups: read the backup's own verdict, and check it from outside

When a backup stops, nothing anyone looks at changes, and a sync tool's *complete* means complete for the
files it attempted ([B21](../../guide/examples/B21-offsite-backup-to-cold-storage.md)). Two checks watch a
backup. Run both on a machine that is neither the source nor the store, so neither is the only witness to
its own state.

**`backup | <name> | <[host:]status file> | <max hours> [| <stall hours>]`** reads the backup's own status
file on every run. `fleet-backup` writes one. For any other backup, this is the contract to meet: `KEY=value`
lines, written to a temporary file and renamed into place, so a reader never sees half a file.

| Key | Value |
|---|---|
| `state` | `running` while it works; `done` when it stops, for any reason |
| `started`, `progress_updated`, `finished` | ISO 8601 times with a UTC offset (`2030-01-15T03:00:00+00:00`; `+0000` and a trailing `Z` are read too), whole seconds; a time without an offset is read as the reading node's local time |
| `result` | `ok`, or anything else (`failed`, `refused`, `dry-run` …), which fails |
| `why` | optional: the first problem, on one line, shown in the alert |
| `listings_match` | `yes` when, after the copy, both sides' listings were compared and no difference was left unresolved |
| `uploaded`, `verified` | the files sent this run, and how many files were read back from the store and matched (by the store's checksum, in B21) |

A finished run passes only if its result is `ok`, the three proof keys are all there, `listings_match` is
`yes`, `verified` is at least `uploaded` (more is fine: files carried over from a stopped run), and it
finished within `<max hours>`. A run still going passes while `progress_updated` has moved within
`<stall hours>` (default 6): a first upload that takes days is fine, a hung one is not. So the backup has to
update `progress_updated` in every long phase, the read-back included. A time more than a few minutes in the
future fails as unreadable, since it would pass every freshness test for ever (a UTC time written without
its offset, read west of UTC, is one). A missing status file fails; one on a node SSH cannot reach is
unknown. Pair the row with a `hash` row for each script the backup runs, so a fix is not taken as live
until it is installed.

**`backup-compare`** is a separate tool, run weekly, that compares the two sides from its **own** listings:
the source folder (walked locally, or listed over SSH with GNU find at the lowest CPU priority) and the
store (`aws s3api list-objects-v2`, through the AWS profile you name). Give that profile a key that can
only read, since nothing in the tool checks it: `s3:ListBucket` on the bucket, and, for the Standard-tier
check below, `cloudwatch:GetMetricStatistics`, which takes no resource narrower than `"*"`.

- It applies the backup's own rclone filter file to both sides. It reads `- /dir/**`, `- dir/**` and
  `- name` lines (with `#` or `;` comments) and refuses any other line, including the rclone forms it would
  read differently (`[^…]`, `**` in a name). Filter **flags** on the backup's command line (`--exclude`,
  `--max-size` …) are not read: put every exclusion in the file, or the files they leave out show as missing.
- It compares names after Unicode normalisation (the same name can be stored composed on one side and
  decomposed on the other) and sizes as stored, so a crypt or compressing remote cannot be checked this way.
- Each new file gets a grace period from its **change** time, because a file moved into the folder keeps its
  old modified time. If more than half the source, stored or not, changed inside the grace period, the
  comparison fails: a scheduled job that renews every change time (`chmod -R`, `chown -R`) would otherwise
  keep every unstored file *not yet due* for ever. So a library mostly added, copied or restored within the
  grace period fails until it is older; expect that after a migration. A source with nothing left to compare
  after the filters is an error, never *all backed up*: an unmounted share's folder can still hold an
  excluded `.DS_Store`.
- Optionally it reads the bucket's size in S3's Standard tier against a ceiling: in an archive-tier bucket
  that size should stay near zero, and growth means old versions are piling up.

It writes one state file, replaced by a rename, and sends no mail. Exit 0 ok; 1 a problem or a failed
comparison (a bad filter file included, recorded in the state); 2 the config file is missing or wrong, and
nothing is written.

**`backup-compare | <name> | <state file> | <max days>`** reads that state. It fails on any file, past its
grace period, that is missing from the store or a different size; on a comparison of no files; and on a
state older than `<max days>`, which means the comparison stopped running. An unreadable Standard-tier size
is unknown. The row is read on every run of the check, so four unknowns in a row (an hour, at a 15-minute
cadence) turn it into a failure, worded as such, and it stays failed until the next weekly comparison reads
the size. On a row marked `away`, unknowns never escalate.

```sh
cp backup-compare.conf.template ~/.config/fleet-monitoring/backup-compare.conf
$EDITOR ~/.config/fleet-monitoring/backup-compare.conf
backup-compare --dry-run            # prints the result and writes nothing
```

Then schedule it weekly (launchd's `StartCalendarInterval`, a systemd timer or cron) and add both rows. A
scheduled job's `PATH` often lacks the directory `aws` is in (Homebrew's, on a Mac), and its SSH has no
agent, so give it a full `PATH` and a key that loads without one; run it once from the scheduler before you
rely on it.

*Tested by the suite, and a test's assertion catches every planted defect in the two checks (`tests/test_tools.py --mutants`);
the remote listing's test needs GNU find, so it runs in CI and is skipped on macOS. The backup tests also
pass under macOS's built-in Python 3.9, whose date parser reads neither `Z` nor `+0000` by itself (the tool
rewrites both; a test makes CI's newer parser refuse them the same way).
Derived from the tools that watch the source fleet's backup
([B21](../../guide/examples/B21-offsite-backup-to-cold-storage.md)). New here, not in those tools: the
proof keys (there, the backup checks its own proof before it writes `ok`, and the reader trusts it), the
empty-source error, the grace-period share, and the local walk. These generalised versions have not yet
watched a live backup.*

## Install-method audit (catch "installed two ways")

The trap that bites over time: one command ends up provided by two package managers — a manual
shim shadowing a brew formula, an npm CLI vs a cask, a `pip` in `/usr/local` over the system one.
Whichever wins the `$PATH` race decides what runs, and upgrades silently break. `fleet-install-audit`
scans every executable in each node's `$PATH` (it reads your `fleet-nodes.conf`, so it grows on its
own) and flags any command backed by **2+ distinct real binaries via user methods** — the real
conflict signal. It runs on each node in a **login shell** (zsh on macOS, bash elsewhere), so it sees the
`$PATH` your login files set (a folder added only in `.zshrc` is not seen): a plain SSH session's `$PATH`
can be just the system folders, where nothing is ever installed two ways, and then every
node reads clean. A node that does not answer keeps the conflicts it had at the last full run, so a laptop
asleep is never "all clear". Windows is not supported (the audit reads a POSIX `$PATH`) and says so.

It is deliberately **low-noise**: it excludes intentional coexistences — **version managers**
(nvm/pyenv/rbenv/asdf/…), **app-bundled CLIs** (a container tool's own bin dir), and package-manager
keg `libexec` — and dedups multiple symlinks that point at one binary. Benign system-vs-brew
overrides (`python3` in `/usr/bin` and `/opt/homebrew/bin`) are **not** flagged. It also reports
duplicate `$PATH` entries and self-updating (`auto_updates`) casks.

```sh
fleet-install-audit --dry-run     # print; --local audits just this host; drop --dry-run to email
```

Two intended triggers (on macOS both are wired by `bootstrap-monitoring.sh --with-timer`; on Linux
it prints what to set up, since no systemd units ship): **after any install** — the
`fleet-install-audit.plist.template` WatchPaths agent runs it `--local` whenever an install dir
changes (throttled, state-deduped); and **weekly** — `fleet-update-check` folds the audit into its
digest email. On Linux, use a systemd `.path` unit watching your install dirs instead of WatchPaths.

## Container images — the blind spot package managers can't see

`fleet-update-check` covers brew / npm / softwareupdate / apt. Your **self-hosted stack is
containers**, and an image pinned to a version tag (correct for an appliance — you don't want it
moving under you) **never moves on its own and no package manager sees it**. In practice it rots
until somebody happens to notice a "new version available" banner inside the app's own UI. That is
a terrible detection mechanism.

`fleet-container-check` closes it. It reads every stack registered in `fleet-composes.conf`, finds
the version-pinned images, asks the registry for newer tags, and reports. **Read-only: it never
pulls and never recreates.** It's folded into the weekly digest.

- **Every stack is seen.** Discovery (`~/*/compose.yaml`, `~/*/docker-compose.yml`) reports any stack
  that exists but isn't registered. Forgetting to register a stack is a finding, not silence.
- **Variant-aware.** `5.13-apache`, `2.10-alpine`, `mysql-v2.19.0` and `3.12.7-slim-bookworm` are
  compared only with tags of the same variant: `-fpm` is a different image, not a newer one.
- **Nothing is silently skipped.** `latest`, an untagged image, a digest-only pin (`@sha256:…`), a tag set
  from a variable and any other non-version tag are listed as *not compared* and counted in the summary
  and in `--json`. A version tag that also carries a digest is compared by its tag.
- **A floating tag isn't behind its own series.** `3.14-alpine` is not reported as behind
  `3.14.7-alpine`. A real bump (`2.10 → 2.11`) still is. ⚠ But a floating tag is today's 3.14.x only
  when it is **pulled**: a container created from an image pulled months ago keeps running that 3.14.x,
  security fixes missing, while the tag reads current. Compare what is **running** (its image digest,
  or the app's own reported version) with what the tag gives today. A restart keeps the old image; a
  pull and a recreate (`docker compose pull <svc> && docker compose up -d <svc>`) clears it.
  This tool compares tags only, so check running containers yourself after a pass.
- **Intentional pins.** A `# pin: <reason>, revisit YYYY-MM-DD` comment directly above an `image:` line
  (other comments may sit between; any other line ends it) keeps the image listed (with the newest
  version) but not counted as an update. A digest that nags about a version you declined gets filtered
  to trash. A hold carries a revisit date: a pin whose date has passed is listed *revisit due*, and a pin
  with no `revisit YYYY-MM-DD` in it is still accepted but listed as having no revisit date. Either is a
  finding (exit 1), not an error.
  **One pin per image.** The check reads each image once, from the first service that uses it, so a pin
  copied above a second service with the same image is ignored while the two match. Once they diverge, the
  copy silently holds the service left behind, and its update is never counted. Keep the pin on one service,
  and give the others a plain comment pointing at it (only a comment that starts `# pin:` is a pin).
- **Any registry.** Docker Hub, plus any OCI registry through the standard anonymous-token flow:
  ghcr.io, quay.io, lscr.io, or your own.
- **A failed check is an error, not "current".** It exits 2, and the digest reports it. That includes a
  registry whose tag list holds no tag of the pinned variant: nothing was compared.
- **No containers is not an error.** An empty `fleet-composes.conf` (and no stack discovered) prints
  "no container images to check" and exits 0; every exit 2 prints its reason.

```sh
fleet-container-check                      # every registered stack
fleet-container-check --compose ./compose.yaml   # just one file
```

**Updating a pinned image** — for a service that holds data, take a fresh backup first, whatever the size
of the bump ([rule 16](../../guide/03-governance-rules.md)). Then bump the tag, and:

```sh
docker compose pull <svc> && docker compose up -d <svc>
docker compose up -d ts-<svc>     # if a mesh sidecar shares its netns — see below
```

Verify afterwards: the service's own health endpoint, its published URL, **and anything that
consumes it** (an exporter, a dashboard). A **major** bump deserves a look at the image's
entrypoint/env first — a rewrite can silently change the contract; check that dependent dashboard
queries still return data before you call it done.

## Gotcha: a sidecar shares the app's network namespace

If you publish services through a mesh sidecar (`network_mode: service:<app>`), **touching the app
container breaks the sidecar's networking** — the app stays healthy but its published URL goes dark:

| What you did | Fix |
|---|---|
| `docker restart <app>`, or a stop and then a start (id unchanged) | `docker restart ts-<app>`. ⚠ A start command for both is not enough: it starts what is stopped, and the sidecar is still running. |
| `docker compose up -d <app>` / recreate (**new** id) | `docker compose up -d ts-<app>` — a plain restart fails; it still points at the dead container id |
| **Nothing — the app restarted by itself** (a crash and its restart policy, or a boot where the sidecar joined first) | `docker restart ts-<app>`: the id is unchanged, as in the first row. ⚠ This is the dangerous row: no human action to remember, and the sidecar keeps "running" in an empty namespace. In one fleet it stayed dark for four days; only an endpoint check noticed. **Monitor the published URL, not the container state.** |

**Put the sidecar's restart in the alert text too**, if an alert tells its reader how to start the app. In
the source fleet several alerts gave a command that only starts the app and its sidecar. In a test, an
app stopped and started again stayed unreachable, its sidecar still "running", until the sidecar was
restarted. Go by how a sidecar is attached, not by its name:
`docker inspect -f '{{.HostConfig.NetworkMode}}' ts-<app>` prints `container:<id>` for one that shares
another container's network; anything else needs none of this.

Sweep your published URLs after any such change; anything returning no response needs its sidecar
restarted or recreated. Better still, **avoid the restart**: dashboard provisioners and config
reload endpoints (e.g. a `POST /-/reload`) usually apply changes without touching the container.

## Subject taxonomy — make the inbox filterable

Alerts are only useful if you can triage them at a glance. Give every sender you control **one
subject shape**:

```
[<YourTag>/<Kind>/<Source>] descriptive text
```

- **Kind** is the *triage* axis — what do I do with this?
  `Alert` (broken, act now) · `Digest` (scheduled summary) · `Report` (a job finished, FYI)
- **Source** is the subsystem — `Health`, `Installs`, `Updates`, or an app name.

**Keep Kind and Source in separate slots.** "What kind of message" and "what it's about" are
different axes; collapsing them into one (`Alert` next to `Plex` in the same position) makes every
filter ambiguous. As a bonus, alphabetical sort puts `Alert` above `Digest`/`Report` — the order you
want to read them in.

Set your tag once: `SUBJECT_TAG=MyFleet` in `mail.env`, or `FLEET_SUBJECT_TAG=MyFleet` in the timer's
environment. The default is `Fleet`. The older documented `FLEET_SUBJECT_PREFIX='[MyFleet'` form is
accepted too.

**Only `fleet-mail` builds subjects.** The tools pass the parts, and `fleet-mail` assembles them:

```sh
fleet-mail --dry-run --kind Alert --source Health --text "2 failing — backup, mount"
# [Fleet/Alert/Health] 2 failing — backup, mount
```

A pre-built `--subject` that is not in the shape is **refused** (exit 2), never sent. Your own scripts
should call `fleet-mail` the same way, so every message you send lands under your filters.

**Tests.** `python3 tests/test_tools.py` runs every tool for real in a throwaway `$HOME`, with a fake
mailer that records what would have been sent. That exercises the **send path**, which `--dry-run`
never reaches. See guide § 17, "Syntax-checked is not correct".

**Expect your health-check tool to ignore all this.** Gatus, for example (checked on v5.36),
**hardcodes its subject** as `<group>/<name>: Alert triggered` / `…: Alert resolved`: no brackets and
no setting to change it. Either route its alerts through a small localhost relay (its `custom`
provider POSTs each alert to a URL) that builds the subject with `fleet-mail`, or accept its phrasing
and add a second filter rule. **Confirm with real test emails in the client you read.** A client may
group different alerts into one conversation if they differ only inside the leading `[tag]`, so make
the text after the tag name the source. See guide E16 §7.

## Coverage probes — for batch work, count the artifact

The probes above answer *"is it working right now?"*. Long-running batch work needs a different
question: *"how much of it is actually done?"* — and the naive version of that check is the most
dangerous probe you can write. See guide **§ 17 (Liveness is not completion)** for the full case.

The failure: a watcher that tests whether the job's process is running, and reports success when it
exits. A process exits on success, on failure, on being killed, and when it had nothing queued —
the exit distinguishes none of them. Worse, it may not even be the process doing the work. One such
probe reported "generation complete" for weeks at **0.15%** actual coverage.

Write these instead as **coverage probes**:

- **Count the artifact**, not the process — the rows, files, or records the work actually produces.
  If you can't name the artifact, you can't write the probe.
- **Report `done / total` as a percentage.** A percentage cannot silently mean zero the way a
  boolean can. `complete: true` is a claim; `12,400 of 20,000 (62%)` is a measurement.
- **Two phases, so it stays useful after the backlog clears.** While below target, report milestones
  and treat *no progress for N hours* as the terminal signal (a multi-week sweep has no clean end
  event, and this one alert covers both "finished" and "died early" — the percentage says which).
  At or above target, go silent: a plateau is correct. The lasting signal is then **regression** —
  coverage falling and staying down past a grace window, meaning newly added work has stopped being
  processed. The grace window is what keeps normal add-then-catch-up quiet.
- **Give it a no-side-effect mode** (`--print`) that computes and prints without mailing or writing
  state, so you can check on demand without perturbing the alerting.
- **Never assert what you don't measure.** If the probe reports on two artifacts, count both. A
  half-true alert is worse than a false one: the verifiable half makes the fabricated half credible.

## If you automate around a maintenance window, make the job retire itself

Platform background work (reindex, analysis, compaction) usually runs inside a **maintenance
window**, which caps its runtime — a backlog needing 240 hours finishes in ten days if run
continuously and **two months** in a four-hour nightly window. See guide **§ 17 (Background work
has a window)** for how to spot it; a manual trigger often bypasses the window's *start* but not
its *end*, which is what makes one daily nudge effective.

That nudge is **scaffolding for a one-off backlog, not a permanent fixture.** Once the backlog
clears, the platform's own schedule handles new work and the extra timer is residue nobody
remembers the reason for. Build the exit in:

- **Two completion tests** — target reached, *or* a full cycle produced nothing new (backlogs have
  unreachable floors; without this it loops against one forever).
- **Never retire on error** — if it can't measure, stay installed and exit loudly. "Can't tell" is
  not "finished."
- **Say goodbye** — email which condition fired and what covers the work now, or its disappearance
  looks like a failure.
- **Keep it out of your monitoring.** The probe that *detects* the stall should not be the thing
  that *fixes* it — that turns a notify-only layer into one that mutates. Measuring and acting are
  different jobs; keep them in different files.

## Secrets & privacy

Both `.env` files are **host-local secrets** — `chmod 600`, never committed (guide § 06). Version
the *config* (`config.yaml`, `fleet-nodes.conf`) in your private repo if you like; keep the
credentials out. The from/to addresses are not secret (they sit beside the password in `gatus.env` and `mail.env`,
or in `config.yaml` if you use Gatus's own email provider instead of the relay); only the password
is.

## Why notify-only

Auto-updating a running node trades a little convenience for the risk of a surprise breakage
mid-task on your always-on host. So the digest *surfaces* the work and you apply it deliberately,
per node, with verification — see **E10** and guide **§ 07 (Tools & requirements)**. Self-updating
apps (ones with their own updaters) are not upgraded by this tool or by a package manager, but they are
still **listed**: record each as `self-updating` in `fleet-update-decisions.conf`, so it is counted, not
silent. In each update pass, read its running version: an app set to ask before it updates, or with its updater
switched off, sits on an old release while it reads as "updates itself". In the source fleet, one such
app was set to ask, so a security update waited unseen until someone found it by hand.
