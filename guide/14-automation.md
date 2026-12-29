# 14 · Workflows & automation — the fleet's glue

A fleet accumulates jobs: fetch this nightly, react to that webhook, reconcile two systems that do
not know about each other, tell me when something changed. This section is about where those jobs
live, and about the operator's second role here — not just **keeping an automation platform
running**, but **writing the automations**.

Both halves matter, and the second is the one people skip.

## Start at the floor: you may not need a platform

**Cron and systemd timers are the honest baseline.** A scheduled script in your repo, run by the
node's own scheduler, has properties a platform cannot beat: no service to keep alive, no database
to back up, no upgrade that breaks your jobs, and the whole thing is `git log`-able.

Reach for a platform when you need something the floor genuinely cannot give you:

- **Reacting to events** — webhooks, file drops, inbound mail — rather than to a clock
- **Multi-step flows with state** — retries, branching, "wait for approval", resumable runs
- **Many integrations you would otherwise hand-write** — dozens of APIs with auth already solved
- **A view of what ran** — a run history you can inspect after the fact

If none of those apply, a timer and a tracked script is the better engineering. ⚠ **A platform you
adopted for one webhook is a stateful service you now own forever.**

## The field

**Visual / low-code, self-hosted**

- **n8n** — large integration library, visual editor, webhook-native. Source-available under a
  restrictive licence; check it if you are commercial.
- **Node-RED** — flow-based, strong in the IoT and event-wiring space, genuinely open source.
- **Activepieces** — newer, MIT-licensed, similar shape to n8n.
- **Huginn** — long-lived Ruby agent system; pull-and-transform rather than integration-first.
- **Windmill** — scripts-first with a generated UI; sits between "visual tool" and "code".

**Code-first orchestrators**

- **Temporal** — durable execution; the right answer when a workflow must survive crashes and run
  for days. Heavier than a personal fleet usually needs.
- **Prefect / Dagster / Airflow** — data-pipeline orchestrators. Excellent at DAGs of work with
  dependencies; overkill as general glue.

**The floor**

- **cron**, **systemd timers**, **launchd** on macOS, **Task Scheduler** on Windows — plus a script
  in your repo.

**The axes that decide it:**

1. **Licence**, again. Several tools in this category are source-available rather than open source.
2. **Where credentials live.** A platform that stores API keys in its own database has become part
   of your secrets surface ([06 · Secrets](06-secrets.md)). Prefer references to a vault or
   environment over secrets pasted into the tool.
3. **What it holds that you cannot rebuild.** Workflows, credentials, run history, queue state. This
   is the question that decides your backup obligation, not the feature list.
4. **Visual or code.** Visual tools are faster to start and harder to review — a diff of a workflow
   export is not readable the way a script is. Code-first is the opposite trade.
5. **Blast radius when it is down.** If a broken platform means the backups stop, you have coupled
   two things that should be independent.

**Adapt, don't adopt.** The examples in this guide describe the *shape* of owning an automation
runtime. Any tool in the list above fits that shape.

## Owning the platform

An automation runtime is a stateful service, and usually the one people are laxest about because it
feels like a tool rather than a database.

**It holds things you cannot reproduce from the repo** — the workflows themselves, the credentials
they use, the history of what ran. Back it up on a schedule, and **restore-test it at least once**.
A backup you have not restored is a hypothesis ([Rule 16](03-governance-rules.md)).

⚠ **A committed export is not a deployment.** This is the single most expensive trap in the
category. You export a workflow, commit it, see it in `git log`, and believe the running system
matches. It does not. The export is a *record*; the platform runs from its own database. **What is
in your repo is not what runs** unless something imported it, and nothing did.

⚠ **Importing can deactivate.** Many platforms import workflows in a disabled state, or overwrite
the active version with the exported one. An import intended as a restore can silently stop
production work. Know which your tool does — before you need the restore, not during it.

⚠ **Draft and published are different objects.** Editing a workflow in the UI often changes a draft
that is not what is executing. The thing you are looking at and the thing that runs at 3am can
disagree indefinitely, and nothing tells you.

**Verify from the record of what ran, not from what is on screen.** The execution history is the
only honest source. A workflow that looks correct and has not executed in three weeks is broken in a
way the editor will never show you — which is the same *liveness is not completion* problem the
monitoring chapter deals with.

## The other half: the operator as author

This is where a personal SRE setup stops looking like dotfiles with extra steps.

Your fleet has APIs everywhere — the config manager, the mesh, the container runtime, the metrics
stack, your repo host, the services themselves. Most useful automation is **glue between two of them
that no vendor will ever write**, because it only makes sense for your fleet. That is exactly the
kind of work an operator is good at: small, well-specified, testable, and boring to write by hand.

**What makes a good candidate:**

- It **reconciles two sources of truth** and reports the difference — declared versus installed,
  exported versus running, expected services versus answering services.
- It **notices**, rather than acts. Noticing is cheap to get right and safe to get wrong.
- Its output is **a record you can check later**, not a side effect you have to trust.
- It is **idempotent** — running it twice is the same as running it once.

**What to keep away from it:**

- ⚠ **Anything that acts on production without a human gate.** Automate the noticing, not the
  upgrading. The operator proposes; you decide ([Rule 11](03-governance-rules.md)).
- ⚠ **Anything holding a credential the workflow platform can read but you cannot audit.**
- ⚠ **Anything whose failure is silent.** If the automation stops running, something must say so.
  An automation nobody notices has stopped is worse than no automation, because you are now relying
  on it.

**Write automations the way you write everything else here:** the definition in the repo, the
secrets by reference, the schedule declared, and a check that the thing actually ran. An automation
without a liveness check is an assumption with a cron entry.

### Serialising a pipeline without lock files

A pipeline that must run one job at a time needs a **busy** test. The obvious one, a lock file,
fails in exactly the ways that matter: a person can move or delete it, and a crash leaves it behind,
stale. Once, moving an item out of the fence by hand mid-job opened it and started a second job
beside the first. Test something a person can't move instead:

- **Busy while the fence holds anything visible, *or* while any running process's command line
  names the pipeline's in-progress path.** A running process can't be dragged away in a file
  manager, and a finished or crashed one releases the guard by itself. A process is poor evidence
  that work *finished* ([17 · Monitoring](17-monitoring.md)), but good evidence that work is *still
  running*, and that is the only direction a busy guard needs.
- ⚠ **Pick that path so the guard can't match itself.** The guard's own command line names the
  pipeline folder; the needle is the in-progress path *inside* it, which only the workers mention.
  Excluding the guard's own process and its parent isn't enough, because the launching shell can be
  further up the tree.
- **Fail closed.** If the guard can't tell, it reports busy.
- **An item stranded in the fence keeps it shut.** That is correct, and it needs a human, so say
  so in the alert.
- ⚠ **Two runs that check at the same instant both see *free*.** The guard looks, and a later step moves the item into the
  fence, so two runs that start together both pass. A scheduler can start two by itself: with a timer every 30 seconds, n8n
  started two late runs, at once or seconds apart, after each stop of about 40 seconds. The guard can't close this gap:
  - **Where one script both checks and moves,** let it hold a kernel lock (`flock`) from the check until the move is done.
    In a test of the program below, two runs started together both passed every time without the lock, and never with it.
    Keep the lock's file on a local disk: on a network share a lock may not hold.
  - **Where a workflow tool keeps the two steps apart,** let its scheduler drop late runs, with a limit shorter than the
    timer's interval. In n8n that is `N8N_SCHEDULER_MISFIRE_GRACE`: 60 seconds by default, and 20 worked for a 30-second
    timer. This removes one cause, not the gap. It also applies to every workflow there, and a run later than the limit is
    skipped: harmless for a poll, but a daily job can lose its day.
- **Detect a failed guard afterwards:** flag two runs of one workflow whose **guarded steps**
  overlapped in time. Judge it on the worker step's own start and end, not the whole run: a run's
  bookkeeping after the worker (moving files, logging) can overlap the next run's start without the
  guard having failed, and that raised a false alarm. Fall back to whole runs only when the step
  can't be found — that can over-report, never hide.
- **Test the self-match from a shell inside a shell.** A test run from the direct parent passed
  against a guard that *did* match itself ([17 · Monitoring](17-monitoring.md), "Prove each test").

The whole test, for a pipeline whose item in progress sits in a folder called `fence`:

```python
#!/usr/bin/env python3
"""busy.py <pipeline-folder> - prints how many reasons there are to wait. Only 0 means free."""
import os, subprocess, sys

def busy(pipeline):
    fence = os.path.join(os.path.abspath(pipeline), "fence")
    items = [name for name in os.listdir(fence) if not name.startswith(".")]
    listing = subprocess.run(["ps", "-axww", "-o", "pid=", "-o", "command="], capture_output=True, text=True, check=True)
    mine = {str(os.getpid()), str(os.getppid())}
    workers = []
    for line in listing.stdout.splitlines():
        pid, _, command = line.strip().partition(" ")
        if pid not in mine and fence in command:
            workers.append(command)
    return len(items) + len(workers)

try:
    print(busy(sys.argv[1]))
except Exception as error:                       # can't tell: say busy, and never start a job blind
    print(1)
    print(f"busy.py: {error}", file=sys.stderr)
```

Start every worker with the full path of its item, or this can't see it. And treat an empty answer as busy: it means
the check itself didn't run.

Two limits. Inside a container it sees only that container's processes, so run it where the workers run. And a folder
that a NAS adds by itself, such as `@eaDir`, keeps the fence shut; leave such names out if yours does that.

Seven cases to test it with: nothing going on; a hidden file in the fence; an item in the fence; the item moved away
while its worker still runs; another pipeline's worker; a fence folder that is missing; and an idle pipeline checked
from a shell inside a shell. Then one for the whole pipeline: two runs started at the same instant with one item waiting,
which must be taken once.

⚠ *The source fleet's version has been in place for three months, in front of five workflows. The case it was built
for, a person moving an item away in the middle of a real job, has been tested only with stand-ins. The double start was
found in a rehearsal, where every workflow that was run took its item twice. It has not been seen in real use, but the run
history kept there covers less than a day. In empty test containers, all three stops gave a double start with the
default limit, and none of three did with the limit at 20 seconds.* The pipeline around it is
[C20 · A queue pipeline](examples/C20-queue-pipeline.md).

### A one-way mirror into another service

**Check first whether the service you write to allows automation.** Its terms, and its developer pages if it
has any, should say. Some services don't want outside tools acting on an account, and one that finds yours can
close it.

An automation that keeps one service an exact copy of another creates, changes and **deletes** in a
place you don't control, with no person approving each run. That makes it an exception to the warning
above about acting without a human gate, and it is acceptable only with the safeguards below: a
person approves the first writing run, every write is guarded and re-checked, and a suspicious read
stops all deletes. The source fleet runs one, a script on a schedule; the note at the end
says what is proven:

- **The first run only reports.** Run it check-only: it matches what the target already holds to
  the source and lists what it would create, change and delete, and a person reads that report before
  the first run that writes. In the source fleet that step is a procedure, not code. What the code
  does enforce: an ambiguous match is listed, never guessed, and a writing run refuses until a person
  resolves it.
- **Guard each write, then re-read the target: zero differences, or an alert.** Before a replace,
  compare the target's own copy with what the replace will send. If the target holds a field the
  replace would not send back, refuse that write, because the replace would wipe it. In the source
  fleet this guard caught a field the target adds by itself to one kind of item, missing from the
  schema documentation for it. After the writes, re-read the target and compare it with the source
  as read at the start of the run: a write call's success reply may mean only that the request was
  accepted. In the source fleet the target answered a new item with *success*, and then did not have it; the next run sent
  it again, with the same result. What still differs raises a "did not stick" alert, and is skipped until the two sides
  agree or the source's value changes.
- **Skip the one difference that did not stick, never the whole item.** Skipping the item also holds back
  every later edit to it. Remember the item, the field and the value that was sent, so that a new value in
  the source is tried again. End a skip once a fresh read shows that the two sides agree, and count the
  skips in the run's summary line: `ok, 1 write` was read as clean when an item had just been frozen.
- **An implausible read holds every delete.** If the source suddenly returns nothing, or a record
  that held items suddenly holds none, while the mirror's own record of what it copied says they
  exist, delete nothing, whatever any no-wait option says, and send mail.
- **Compare content, never timestamps.** A target may move its own last-modified stamp with no
  change of content. This one did, and a check built on the stamp raised a false alarm in a test,
  until the test compared content.
- **Compare what the target works out for itself, not only what you sent**, such as a map position from an
  address. In the source fleet the target held exactly the text it was sent and placed it in the wrong city,
  and the mirror reported "in sync". If both services return the derived value, compare it, with a tolerance,
  and look twice: it may arrive some seconds after the write. A run that could compare nothing must say so,
  not "0 wrong". Where a fuller text would put it right, send that and re-read. If it helped, count it as
  equal while it begins with the source's text and the derived value is right, or the next run undoes it. If
  not, put the original back and alert.
- **If the target overrules a value, look for a way to say that a person set it.** A service that works a value out, a
  time zone from an address for instance, may put its own back at every save. Its published definition of the item may
  have a field that marks the value as set by hand. The source fleet's target had one. Before accepting the difference,
  that was tried with one write, approved by the owner, on an item that no longer mattered: the value stayed, and
  nothing else had moved. (A second setting went with the mark; which of the two was needed is not known.) Send the mark
  with the first write too, so that a new item isn't wrong until the second one.
- **Remember an item that was dropped, too.** A new item that was accepted and then isn't there is no difference in a
  field, so a list of those doesn't hold it, and every run sends it again. Remember a fingerprint of the whole item, as the
  source has it. Alert once, and try again only when the source changes it.
- **Leave live values to each side.** A service that tracks an item live (a delivery, say) writes its
  estimates into the same fields a person fills in. Sent on to a target that tracks the item too, they don't
  stick. Where the source keeps the planned value beside the live one, send the planned one. And:
  - Once the target tracks the item, leave its times alone while they are close to the planned ones. Further
    off is a real move, and is sent. The source fleet's limit is half a day; choose yours by what counts as a
    real move.
  - Once either service tracks it, don't count the other details that tracking fills in as differences, and
    in a replace send the target's own values back, or the guard above refuses the write.
- **Prove each kind of item with a create, a replace and a delete.** A replace is a different
  request from a create: it sends back an item the target has already stored, along with whatever
  the target added to it. So a kind only ever created is not proven. Include test data with the
  optional fields left empty, not only filled in: what the target fills in by itself shows only
  there. Do that **for each kind.** The item that was dropped had no time. Another kind of item had been in the target
  without a time for days, and that said nothing about this one. If a kind can't be proven in that form, send the item as
  a kind that can. It then shows up as that other kind, so say in its notes what it really is.
- **Check for undocumented fields again after the first write of each kind.** If you list the fields
  the target holds that its documentation does not mention, that list covers only items the target
  already holds: run before the first write of a new kind, it finds nothing of that kind. Run it again
  on a fresh read of the target after the first write. In the source fleet, the end time the guard
  above later caught, which the target adds by itself, had been on those items since their first
  write; the second run would have found it hours earlier, at no cost.
- **Read the actual data a step is planned around when it is first counted.** A count says how many,
  not what they are. In the source fleet a later build phase was planned as copying attached files.
  The only document in scope (the source's word for an attached file or a saved web link), read only
  when that phase began, was a link on a whole record, which the target cannot hold as a file, and the
  phase changed shape. The listing that first counted it had said so in the same reply. The design
  templates ask the same before any design, in their
  [constraints](../skeleton/design/TEMPLATE-SHORT.md#2-constraints-and-the-feasibility-verdict) section.
- **A file's temporary download address is a credential; a saved link is content.** If the source
  serves its files from temporary addresses, never copy one into the target: it would give the file to
  anyone who can read the target. A file goes across only as a file, through the target's own
  attachment feature, or not at all. A web link the owner saved in the source is different: copy it as
  text, as saved (if it carries its own access token, that is shared with it, as the owner chose). In
  the source fleet, a link goes into the matching item's notes, or into the whole record's description
  when it belongs to the record or to an undated item, and only an `http(s)` address is copied. Files
  are listed, never copied, and their temporary addresses never read: copying them waits for the first
  real file, which sends the owner one mail (later files are only listed). If the source cannot list
  its documents (a lapsed subscription, a withdrawn permission), that is unknown, not empty: the target
  keeps the links it already holds, and one mail goes out.
- **A lock guards the resource, not the command.** If renewing an access token also replaces the
  refresh token, two renewals at once can break the chain, and a plain check that only reads may
  still renew. Put every command that may renew under the lock, not just the run that writes. Use a
  lock the kernel releases when the process dies (`flock`), not a file whose presence means busy
  ([above](#serialising-a-pipeline-without-lock-files)).
- **Put every time limit of the job side by side before you change one:** the random wait at the start, one request, the
  sign-in token, the whole run, the next start. The shortest wins, and lengthening it uncovers the next. In the source
  fleet the run's limit was counted from before the random wait, which could last as long as the limit, so now and then
  a run was stopped with little or nothing done. With that put right, the first long run outlived its sign-in token.
  Now the limit starts with the work, and each request first makes sure that the token has some minutes left. Each time
  that work was left over, the next run did it, because every run compares the two sides afresh. **Say in the log which
  limit ended a run.** Here each request's own limit was cut to the time the run had left, so several of the stopped
  runs looked as if the other service had failed to answer.
- **Write down what the pilot did not cover.** This one ran clean for three days without meeting
  the one case in which both services change the same item by themselves. The first time it did, it raised a
  "did not stick" alert. Next to "ran clean", name the kinds of item and the periods it never met.
- **Count missed runs in scheduled runs, not hours.** A mirror that runs only inside a daily window
  has a long gap every night, so a fixed "no success for N hours" alarm either misfires overnight or
  is slow by day. Alarm when a set number of scheduled runs (three, in the source fleet) pass
  without a success, and raise it from a different program than the mirror ([17 ·
  Monitoring](17-monitoring.md)).

*Running in the source fleet; a three-day pilot ran clean, without meeting a live-tracked item. Proven
against the real target: a create, a replace and a delete of every kind of item, on a made-up test
record; the delete hold itself, on that test record; the "did not stick" alert, which fired for real;
and the copying of saved web links, first on that test record (added, changed, moved, removed and
re-added, each step re-read with nothing left), then in their first real run, whose one write its own
re-read and a separate check-only run both found complete. The rules for skips, derived values and
live values came later. With them, ordinary runs have put a wrongly placed address right and left a
live-tracked item alone, with no alert, and values marked as set by hand have stayed on items that were there already. The token
has been renewed during a real run once. A run longer than the token's whole life, the mark on a new item, remembering a
dropped item, an item without a time sent as another kind, skipping a single difference, putting the original text back,
and a change of plan while an item is tracked are proven by tests only. The failure, recovery and
stale-run alerts were each proven by an induced failure (the stale-run one under an hours threshold,
before it moved to counting scheduled runs; the pilot then showed the count raises no false alarm
across the nightly gaps). The delete hold's mail, and the mails for the first file, for unreadable
documents and for a run that needs its owner, have each been delivered once through the real mail path
as a marked test copy; what sends them on a real event, the scheduled-run alarm firing, and the mail
for a run that could compare nothing are proven by tests only. File copying is not built: the mirrored
records hold no file yet.*

## Long-running agent services

A variant worth naming: an agent that runs **continuously** on a node rather than being invoked, and
reacts to events on its own. It is an automation platform of a different shape, and it inherits all
of this section's obligations plus one more — **it can act, and it does not have you in the loop by
default.**

Treat it as the highest-privilege service on the fleet. Bound it with the same three layers
everything else gets: the rules it reads ([03 · Governance](03-governance-rules.md)), the
permissions of the account it runs as ([10 · Permissions](10-permissions.md)), and the capability
grants you gave it ([11 · MCP](11-mcp.md)). Give it the narrowest credentials that let it do its
job, and make its actions land somewhere you can read afterwards.

## What to write down

- which runtime, and **why that one** — licence, credential handling, or "the floor was enough"
- what it holds that is not reproducible, and where the backup goes
- the restore test, with a date
- the schedule or trigger for each automation, and **what tells you it stopped**
- which automations are allowed to act, and which only notice

Next: [15 · Documentation & content generation](15-content-generation.md) — the other thing a fleet
produces continuously, and the one that rots fastest.
