# C6 · A self-hosted automation runtime

**Section C — self-hosted apps over the private mesh.** Back to the [catalog](../20-example-projects.md).

**What this shows:** standing up a real self-hosted service — a **workflow/automation runtime**
(n8n-style) — in a container, reachable **privately over the mesh by default** and **publicly only
when a specific webhook needs it**. The full "own a service end-to-end" example, applying the
[08 · Networking](../08-networking.md) *publish-a-service* discipline.

> Generic pattern, no personal config. `<placeholders>` are yours to fill.

---

## The scenario

You want a **self-hosted automation runtime** on your always-on `server` — a service that runs
workflows, reacts to webhooks, and glues your tools together (n8n, Node-RED, Huginn, and similar
are all this shape). It should:

- run **24/7** on the `server`,
- be reachable **privately** (just your own devices) for the admin UI,
- expose **only specific webhooks publicly** when an external service must call in — not the whole
  app,
- keep its **secrets out of git** and its data persistent.

## Why do it "the framework way"

Self-hosting is where "the operator owns a service" gets real — install, expose, secure, persist,
and maintain, all as one tracked project. The framework's opinion is strong here:
**private-by-default, public-only-deliberately** — you expose the *one* surface that genuinely
needs it, document what's exposed, and everything else stays on the mesh.

## The shape

### 1. Prereqs (added per this project, not preemptively)

- A **container runtime** on the `server` (see [C7 · Container runtime + stack](C7-container-runtime-stack.md)
  for standing that up).
- The **private mesh** (Tailscale) already in place ([08 · Networking](../08-networking.md)).
- A place for **persistent data** (a named volume / bind mount) and **secrets from the vault**
  ([06 · Secrets](../06-secrets.md)), never inline.

### 2. Run the service in a container, config tracked

```
# Compose-style intent (tracked in your repo; secrets as read-only files, never literals):
#   service: <automation-runtime> image, restart: always
#   volumes: a persistent data volume (workflows, credentials store)
#   env:     non-secret settings (${WEBHOOK_URL}, ...)
#   secrets: the encryption key etc. as read-only files (/run/secrets; the image's *_FILE
#            variables), not environment values — see 06 · Secrets
#   bind:    loopback, or the mesh interface — never every interface (0.0.0.0 / *): that
#            puts the admin sign-in on every network the host is on, with no public route
#            needed, and a host firewall may not stop it (on Linux, ports Docker publishes
#            bypass ufw's rules)
```

The compose file / unit is **tracked** ([05 · chezmoi](../05-chezmoi.md)); the **secrets are
references** resolved on the node.

### 3. Expose it — private first

- **Admin UI + normal use → private over the mesh.** Front the service with the mesh's private
  "serve" mechanism (e.g. Tailscale Serve) so it's reachable at a **MagicDNS name, tailnet-only**,
  with no public port. Your devices reach it; nothing else can.
- Bringing the service up + fronting it is a **service bootstrap → gated**
  ([Rule 1](../03-governance-rules.md)).

### 4. Expose a webhook publicly — only when required, only that surface

When an external service (a payment provider, a SaaS callback) *must* reach one webhook:

- publish **only that path/port** via the mesh's public mechanism (e.g. Tailscale Funnel) — a
  dedicated hostname for the webhook, **not** the admin UI,
- keep the rest private,
- **document** in the project doc exactly what's public, why, and how to unpublish (see
  [E11 · Publishing a service safely](E11-publish-a-service.md)).

Mind any platform limits (e.g. a cap on the number of public ports) — front multiple services
with per-service sidecars rather than piling onto one public port.

### 5. Track it

Registry row + `docs/<automation>/PLAN.md` ([04 · Structure](../04-structure.md)): the image +
version, data volume, what's private vs public (and why), the secrets it needs (by name), and how
to back up its data (its DB/credentials store is exactly the kind of thing
[B4 · Backup daemon](B4-nightly-backup-daemon.md) protects).

## Changing a workflow: what's in your repo is not what runs

You will export your workflows to JSON and commit them. That is right — it is the only way a
workflow is reviewable, diffable, and recoverable. But it creates a gap that looks exactly like
success:

> **An export is a copy. Committing one changes nothing about the running system.**

Worse, most automation runtimes now separate the workflow you *edit* from the workflow that *runs* —
a draft and a published version, with a pointer between them. Under that model a direct database
edit or a restart changes the draft and leaves the pointer alone. The editor shows your change. The
scheduler keeps running the old one. Nothing errors.

⚠ **And the rules differ by route, so measure rather than assume.** In the runtime this documents, a
*public-API* `PUT` on an **active** workflow turned out to save **and publish** in one call. It moved
the pointer by itself, the opposite of the database edit it resembles (an earlier version of this
page said otherwise). After any change, by any route, check the edited version against the
published pointer.

⚠ **Find out whether your runtime has a draft/published split before you deploy anything.** If it
does, publishing is a **separate step** and skipping it is silent.

### The import trap

Whatever CLI imports a workflow, read its flags before the first real use. In the runtime this
documents, `import` **deactivates every workflow it imports** by default — it says so in a log line
that reads like progress:

```
Importing 1 workflows...
Deactivating workflow "<name>".
Successfully imported 1 workflow.
```

Stop there and the automation is dead. Not broken — *deactivated*, which is a legitimate state, so
no probe fires and no error appears. The publish step is what turns it back on.

⚠ **The obvious escape usually isn't one.** The flag that would preserve the active state was
rejected outright: it only works in a clustered deployment mode. Assuming a flag exists because it
is documented, without running it, is the same class of error as assuming the import worked.

### Verify from the record of what ran

The draft can be correct, the published version stale, and every file on disk right. So do not
verify against any of them. Most runtimes store, with each execution, **a snapshot of the workflow
as it actually ran**. That is the only artifact that answers the question.

Look for a **boundary**: the last execution before your deploy lacks the change, the first one after
carries it. A boundary is evidence. "The file looks right" is not.

⚠ **The marker you measure with must be unique to the new version.** This is subtle and it cost a
correction here. The natural marker was a string the fix introduced — but a *superseded* version of
the same fix contained it too. Measured that way, the already-patched workflow reported as
current and its second deploy vanished from the record entirely. **A marker both versions share
cannot date a change.** Pick a string that exists only in the version you are deploying, and
sanity-check it against the old one before you trust the result.

Then check the whole set, not the one you touched: **reconcile every committed export against the
running definitions.** Drift is silent, and it accumulates in the workflows you are not currently
thinking about.

Two traps in that reconciliation, both found by getting a wrong answer:

- **Not everything is versioned.** In the runtime this documents, a workflow's *settings* (its
  timeout, for one) live on the workflow row, not in the version history that holds the nodes and
  wiring. A check that compares nodes and connections **cannot see a settings change**. Compare the
  settings directly, and confirm them from the execution snapshot, which records what the run
  actually used.
- **Know the stored timestamp format before you filter on it.** The execution table stored times
  as `2026-01-05 18:03:30`, with a space. A query comparing against an ISO string with a `T`
  sorts after every stored time that day, and answered "no runs since the deploy" while every
  workflow had run a dozen times. A result that is impossible given the poll interval is a bug in
  the query.

## Traps in the workflows themselves

Workflow steps are shell one-liners wearing a GUI. They inherit every shell trap, without the review
a script would get.

⚠ **A bare `mv` into a destination that already holds that name fails two different ways, and
errors neither.**

| moving a… | onto an existing same name | result |
|---|---|---|
| **directory** | `mv "<name>" "<dst>/<name>"` | moved **inside** it → `<name>/<name>/` |
| **file** | `mv "<f>" "<dst>/<f>"` | **overwrites it** — silent data loss |

Both exit `0`. The runtime records `success`, because the step ran. The directory case surfaces days
later as a missing result; the file case never surfaces at all.

Pick the next free name instead, and say so in the output:

```sh
D="$(dirname "$DST")"; B="$(basename "$DST")"
if [ -d "$SRC" ]; then N="$B"; E=""
else case "$B" in *.*) N="${B%.*}"; E=".${B##*.}";; *) N="$B"; E="";; esac; fi
T="$DST"; i=1
while [ -e "$T" ]; do T="$D/$N ($i)$E"; i=$((i+1)); done
[ "$T" != "$DST" ] && echo "NAME COLLISION: $B exists - using $(basename "$T")"
mv "$SRC" "$T"
```

⚠ **The counter goes before the extension, and only for files.** `video.mkv (1)` will not play and
no media server will match it. The `[ -d "$SRC" ]` test is what makes the split safe — without it a
directory named `Show.S01` becomes `Show (1).S01`. Splitting an extension off a name that has none
is the trap, not the splitting.

⚠ **Announce the rename.** An `echo` in the step output makes a collision visible in the execution;
without it you discover a stray `<name> (1)` months later and cannot tell what produced it.

### The general lesson, which is the expensive one

The collision was reported as a *folder* nesting. The fix was written, tested against a folder,
deployed, and verified — correctly — against a folder. One node away, in the same workflow, a step
moved **files**, where the same fix would have produced `video.mkv (1)`, and the underlying bug was
not nesting but **overwriting**.

**A fix verified against the case that prompted it is not verified.** The reported symptom is a
sample, not the population. Before deploying, ask what *else* runs this code path — and test the
case nobody complained about, because that is the one with no witness.

## Time limits: measure what a timeout does

A runtime's time limit is a safety net you will rely on exactly once, on the night a job runs away.
Find out what it does **before** then, because the documentation may be wrong.

**Measure it with a throwaway workflow:** a short limit (say 10 s), a step that runs a remote command
which sleeps past the limit and then writes a marker file, and one more step after it. Then read
three things: the run's recorded status, whether the last step ran, and whether the marker appeared.

⚠ **One runtime, measured (n8n 2.21.7, regular mode, September 2026).** Its documentation says the
timeout is *soft*: the current step finishes, then the rest is cancelled. Measured, it was not:

- the run was marked **canceled at exactly the limit**, and the running step's output was never
  recorded;
- the step after it never ran;
- **but the remote command kept running:** its marker appeared ten seconds after the cancellation.

So a timeout stops the **bookkeeping, not the work**. A long conversion finishes and hands its result
on, while the step that would have filed the original never runs, and the pipeline is left half-filed
for a human. *(That consequence follows from the measurement; it has not been seen on a real job.)*

What follows from it:

- **Alert on the runner's stopped statuses:** canceled, error, crashed. A check that reads a marker
  the workflow writes at its end cannot see a run that never reached its end. The execution status
  is the only record.
- **A per-workflow limit is capped by a global maximum**, read at startup, so changing it means a
  restart while idle. Assert the maximum's value in a check too, so a replaced env file shows up.
- **Re-measure after every runtime upgrade.** The behaviour belongs to a version, not a promise.

The pipeline this protected is [C20 · A queue pipeline](C20-queue-pipeline.md).

## Moving an existing install into a container

A runtime first installed natively may later have to move into a container: some publish their
newest releases only as images. Treat the move as its own change, never folded into an upgrade.

- **Move on exactly the version you run.** A newer image puts an upgrade inside the move: two
  possible causes for any failure, and once the new version's database migrations have run, the old
  install may not open the data again. On the same version nothing migrates; check that the first
  start's log says so (no version change, no migrations). The way back is then to stop the container
  and start the old install on its data. Upgrade later, as its own step, after a fresh backup.
- **Keep the database where only the container's kernel touches it.** A desktop container runtime
  runs containers inside a VM. A SQLite database in a host folder mounted into the container is then
  written from inside the VM while your backup and health checks read it from outside, and SQLite's
  own documentation says its WAL mode needs every process using the database on the same host. Keep
  it in a container volume instead, and let the backup and the checks read it through a small
  companion container that mounts the same volume and has no network. Back it up there with SQLite's
  own backup (`sqlite3 <db> ".backup <file>"`), never a copy of the live file, which can catch it
  mid-write.
- **Rehearse on a restored copy, sealed before it starts.** Restore the newest backup and the
  encryption key into a scratch volume, on a network you have **proven** closed: from a throwaway
  container on it, the host's SSH, your other machines and a DNS lookup of an outside name must all
  fail. If any succeeds, give the copy no network at all. A copy that can reach out runs its
  schedules as if it were the real one: polling, sending messages, writing to shared folders. Then
  prove the key: export every credential decrypted to a file inside the copy, check that the command
  succeeded, and delete the file unread. A copy that starts and lists its credentials has not shown
  that it can decrypt them. Done this way, the rehearsal is also the restore test of the new backup
  path ([17 · Monitoring](../17-monitoring.md#a-backup-you-have-not-restored-is-a-hypothesis)).
- **Publish the port on loopback only** (`127.0.0.1:<port>:<port>`), and check what the old install
  listened on first. In the source fleet the native install turned out to listen on every interface,
  so its login page answered the whole local network; the move closed that.
- **Make the old install's return loud.** Stop it in the same step that starts the container, and
  move its data folder aside so a stray start finds nothing (a rollback moves it back first). Then
  add two checks: red if the old install's process runs again (two copies would run every schedule
  twice), and red if the container's port is published beyond loopback.

*Done this way once in the source fleet: the sealed rehearsal (every credential decrypted) and the
cutover on the same version were verified. The two new checks have gone red only on planted defects
in tests, and the upgrade after the move has not run yet.*

## Maintenance — the ownership half

- **Update deliberately, in a window.** Pin the image version; update on your cadence with a quick
  post-update smoke test (a workflow runs, a webhook responds). A workflow runtime is *stateful* —
  take a fresh backup before **every** version bump, patch releases included
  ([rule 16](../03-governance-rules.md)): a database migration is not reserved for major releases,
  and once one has run, the old version may not open the data again.
- **Back up its data** ([B4](B4-nightly-backup-daemon.md)) — the workflows + credential store are
  irreplaceable; a container is not "backed up" by virtue of being reproducible.
- **Re-check exposure periodically** — confirm the admin UI is still **private** and only the
  intended webhook is public. Exposure creep is the risk with self-hosted services.
- **Rotate secrets** in the vault, not the compose file.
- **Re-export after every UI edit, and reconcile periodically.** A workflow edited in the browser and
  never exported exists in exactly one place — the thing you are backing up, not the thing you can
  review. Reconciling every committed export against the running definitions is how you find the
  ones that drifted.

## What you learn from this example

- **Private-by-default, public-only-deliberately** — expose the one surface that needs it, keep
  the rest on the mesh, and write down what's exposed.
- A self-hosted service is **install + expose + persist + secure + maintain**, all one tracked
  project — the container is the easy part.
- **Stateful services need real backups** and **windowed, version-pinned updates** — reproducible
  ≠ backed up.
- **Move first, upgrade second.** A move on the same version can be undone; a move with an upgrade
  inside it may not be.
- **A committed export is not a deployment.** Know whether your runtime has a draft/published split,
  treat publishing as its own step, and verify from the record of what actually ran — not from the
  file you edited.
- **A fix verified against the case that prompted it is not verified.** Test the path nobody
  complained about; it is the one with no witness.

## Adapt it

In **your** repo: pick the runtime, write the tracked compose/unit with vault-referenced secrets,
bring it up private over the mesh (gated), publish only the webhook you need (documented), track
it, and wire its data into your backup routine.

**Related:** [08 · Networking](../08-networking.md) · [C7 · Container runtime + stack](C7-container-runtime-stack.md)
· [E11 · Publishing a service safely](E11-publish-a-service.md) ·
[B4 · Nightly backup daemon](B4-nightly-backup-daemon.md) · [catalog](../20-example-projects.md).
