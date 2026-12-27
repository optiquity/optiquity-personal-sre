# 17 · Monitoring — knowing it works, and hearing when it doesn't

Everything so far makes your system **legible**: config in one place, projects tracked, rules the
operator obeys. None of it tells you that the thing is *still working right now* — or wakes you
when it isn't.

That gap is where self-hosted setups quietly rot. A service dies and you find out days later
because you happened to open it. A package sits three versions behind because nothing ever said
so. A mount drops and the automation that depends on it fails silently until you notice the
output stopped. The system was legible the whole time; nobody was looking.

This chapter is the **looking**, and it has exactly two jobs:

1. **Is it working?** — health checks that assert *function*, and alert a human when they fail.
2. **What's fallen behind?** — a scheduled inventory of what's out of date, delivered as a digest.

Both are **notify-only**: they surface work and raise alarms, they never change a node. That is
what makes it safe to run them unattended (see [Rule 10](03-governance-rules.md) — reads are free,
and [Rule 1](03-governance-rules.md) — anything that *changes* a node still comes back to you).

**In this chapter**

- **What to check:** [Check function, not reachability](#check-function-not-reachability) · [Liveness is not
  completion](#liveness-is-not-completion) · [A probe that could not answer has not told you
  anything](#a-probe-that-could-not-answer-has-not-told-you-anything) · [Some things a central checker cannot
  see](#some-things-a-central-checker-cannot-see) · [The services that survive are the ones that mislead
  you](#the-services-that-survive-are-the-ones-that-mislead-you)
- **The alarm:** [Alert out-of-band from what you're watching](#alert-out-of-band-from-what-youre-watching) · [Alerts
  a human will actually read](#alerts-a-human-will-actually-read) · [Prove the alert
  path](#prove-the-alert-path--an-induced-failure-not-a-green-page) · [Syntax-checked is not
  correct](#syntax-checked-is-not-correct--test-the-branch-that-sends)
- **Updates and settings:** [Updates: automate the noticing, not the
  upgrading](#updates-automate-the-noticing-not-the-upgrading) · [Settings the platform
  owns](#settings-the-platform-owns)
- **Around it:** [A dashboard is not a monitor](#a-dashboard-is-not-a-monitor) · [Background work has a window, and
  the window is not the schedule](#background-work-has-a-window-and-the-window-is-not-the-schedule) · [Scaffolding
  should retire itself](#scaffolding-should-retire-itself) · [A backup you have not restored is a
  hypothesis](#a-backup-you-have-not-restored-is-a-hypothesis) · [What to run](#what-to-run)

## Check function, not reachability

A ping proves a box answers. It does not prove the app behind it works. The failure that actually
costs you is **up but broken** — the service is listening, the port is open, and every request
returns a 500 or an empty page.

So assert what a *working* response looks like:

```
status is 200
AND the body contains the thing only a healthy instance returns
AND it answered within a sane time
```

That last clause matters more than it looks: a service degrading toward death usually gets slow
before it stops. A latency ceiling catches it while you can still act.

### Measure what you deliver, the way its reader will read it

The same goes for a tool that produces files for another program to import: a converter, an
exporter, a report builder. It can pass its own checks and still deliver the wrong thing. From one
converter in the source fleet, built on an upstream tool, whose files a separate app imports:

- **Measure the delivered file with a separate reader, never the producer's own report.** The
  converter's reported figures came from its own measurement during processing, not from the written
  file, and two tie-breaking rules, one used during processing and one at export, made them badly
  wrong. A separate reader that opens only the output file now measures every file before delivery,
  and the converter's self-test reads each output back.
- **Test what the consuming app reads, not only what the file holds.** A file can follow its
  format's rules exactly and still import wrong. The importing app truncated values instead of
  rounding them, and sampled images at a different point than the format defines, so some values
  came out wrong. Neither showed in the file. An emulation of the app's import arithmetic, in the
  tests, now flags it before a person has to try the file.
- **Test with the upstream tool's own sample files, not only the one file you built for.** The first
  design assumed every input was a single piece, because the file it was built for was; most of the
  upstream tool's own samples were not. The [design templates](../skeleton/design/RULES.md) ask this
  now (1.6).
- **Check a documented capability in the source before designing around it.** The upstream
  documentation was wrong in three places: an install package that isn't on the package registry,
  help text describing a file the tool doesn't write, and a format the README lists that the tool
  produces on only one platform. The first design answer for that format rested on the README alone.

*The first two checks were added after their defect reached the person using the converter; both
now run in its tests. The single-piece assumption was caught before release, and each documentation
error was confirmed against the upstream source or the package registry.*

### Slower than its neighbours: a sign that comes before the errors

A drive can answer more and more slowly for weeks before its first error, and no check that asks *is it up?* or
*are there errors?* will notice ([17a](17a-case-monitoring-the-proxy.md), part 5). After such a failure, the source
fleet added a daily check. It reads the history of response times that the NAS keeps anyway, takes the slowest 1% of
each drive's requests, and compares that figure with the other drives in the same enclosure. A drive more than twice
as slow as they are, three days running, turns the check red.

Three choices make it usable:

- **Neighbours, not a fixed limit.** On a busy day every drive's figure doubles. And only neighbours with the same
  work: compared with drives in another enclosure, healthy ones turned red ten times in the old records.
- **The slowest requests, not the typical one.** In the weeks before the failure the drive's typical request took
  only about a fifth longer than its neighbours', which is easy to miss. Its slowest 1% took more than twice as long.
- **Days, not seconds.** An earlier check judged the load of the moment, and was retired after about twenty false
  alarms in a month.

**Replay a new alarm on old records before you trust it.** Would it have fired for the failure it was built for? How
early? And for anything healthy? On eleven months of records, this one first turned red more than seven months before
the failure was found, and never for a healthy drive. It also went green again between bad spells, once for a week
shortly before the end, so a green result still names any drive that was slow in the last 60 days. *That is still one failed drive. One that dies without slowing
down first gives no warning here.*

## Liveness is not completion

The rule above has a batch-job twin, and it is the one that will fool you. For a *service*, "up but
broken" is the trap. For a *job*, the trap is **"the process exited, therefore the work is done."**

It isn't. A process exits when it is finished, when it fails, when it is killed, when it never had
anything queued, and when it was the wrong process entirely. Only one of those is success, and the
exit tells you nothing about which.

A real case. A long analysis pass was believed complete because a watcher checked whether the
relevant tool was running and emailed "generation complete" when it stopped. The work was **0.15%
done**. The tool being watched never performed that work at all — the analysis came from a
different subsystem entirely, on a different trigger. The probe was measuring an unrelated process
with a plausible name, and it had been reporting success for weeks. It surfaced only when a human
used the system and hit the missing result.

**A second instance, with a different mechanism — worth recognising because the first fix does not
catch it.** An automation platform ran a media-conversion job every 30 seconds and recorded
**more than two thousand consecutive successful executions** while converting nothing at all. Its status was not
lying about a *process*: the workflow genuinely ran, genuinely completed, and genuinely took the
correct branch — its own failure branch, which filed each item in a `failed/` directory exactly as
designed. Detection was never broken. **The runner's status means "the workflow ran", never "the
work succeeded"**, and nothing watched the directory where the failures piled up.

It had gone on for at least 19 hours; older run records had already been deleted. Two things kept it
invisible that long:

- **The tool failed soft.** The encoder printed "preset import failed", *continued anyway*, then
  exited non-zero for what looked like an unrelated reason. A tool that degrades instead of stopping
  converts a small mistake into an undiagnosable one.
- **The reason was only ever in memory.** The error existed solely in the execution record, which
  the platform prunes after about a day. By the time anyone looked, the first failures had aged out.
  **Write the failure reason to disk** — next to the artifact that failed — or you will be
  diagnosing from absence.

*(The trigger, for the record: a directory renamed `Presets` → `PRESETS`. The share was
case-sensitive; the automation was not updated. A case-only rename is invisible in every listing you
would naturally reach for, and is worth grepping your automation for before you make one.)*

So for anything batch, long-running, or queue-driven:

**Count the artifact the work produces.** Not the process, not the trigger, not the log line saying
it started. If the job writes rows, count rows. If it writes files, count files. Then express it as
**coverage** — `done / total`, a percentage — because a percentage cannot silently mean zero the way
a boolean can. `complete: true` is a claim; `12,400 of 20,000 (62%)` is a measurement.

**A percentage also gives you the completion signal a long job otherwise lacks.** A multi-week sweep
has no clean end event, so the honest terminal signal is *absence of progress*: coverage stopped
advancing for N hours. Report the number alongside it and let the reader distinguish "finished" from
"died at 12%" — the same alert covers both, and neither can masquerade as the other.

**Never let a probe assert something it doesn't measure.** That same false alert claimed *two*
things — and the other one was true. The verifiable half made the fabricated half credible; nobody
questioned a message that was half right. If a probe reports on two artifacts, it must count both,
or claim only the one it counts.

**Watch for this shape in your own probes:** any check whose evidence is a process, a PID, a lock
file, a "started" log line, or a job's exit code, standing in for output that was never inspected.
Ask what would happen if the work silently produced nothing — if the probe still reports success,
it is measuring the wrong thing.

The same question applies to a **deployment**, not just a job: if your change never reached the
running system, would anything say so? A committed file, a green build, and an editor showing the
new version are all evidence about copies. **Verify from the record of what ran** — and make sure
the marker you verify with exists only in the new version, or a superseded version carrying the same
string will report the change as already live. See
[C6 · Automation runtime](examples/C6-automation-runtime.md) for the worked case.

## A probe that could not answer has not told you anything

The update-checker rule below — [three outcomes, never two](#three-outcomes-never-two) — is not
a quirk of update checkers. **It applies to every check you write**, and health checks are where
it gets violated, because the failure is so easy to write by accident:

```python
rc, out, _ = sh(["mount"], timeout=8)          # on timeout: rc=124, out=""
ok = any(MOUNT in l and "nfs" in l for l in out.splitlines())
```

`rc` is captured and never read. `any()` over an empty list is `False`. So a probe that **timed
out** is scored identically to a probe that **looked and found the mount gone** — and the alert
says the share is not mounted, which is a specific, false, and alarming claim.

⚠ **The direction of this error is what makes it expensive.** It fires when the system is
*busy* — exactly when you are least able to afford a distraction, and exactly when a human is
most likely to go looking for an outage that never happened. A few of those and the alert
channel is trained into noise.

**Three rules that fix it:**

1. **Return three states, not two** — good, bad, and *could not determine*. An unknown carries
   the previous state forward: no transition, no mail.
2. **Retry before concluding.** Transient slowness is not an outage. Confirm a negative two or
   three times, seconds apart, before you call it one.
3. ⚠ **Count the unknowns, and escalate a persistent one.** This is the half people skip, and
   skipping it replaces a noisy monitor with a blind one. A probe that has been unable to answer
   for an hour *is* an outage — of the monitoring. Alert on the streak, with wording that says
   so: *"could not determine state for 4 consecutive runs"*, never *"failing"*.

**Be suspicious of any check whose "local" probe crosses a network.** The trap is that the
disguise is good. `os.path.ismount()` looks like pure local state; it opens with `os.lstat()`,
which on a network mount is a server round-trip — and it **catches the error and returns
`False`**, so an unreachable server reads as "not a mount point." Reading the kernel mount table
looks local too; the call behind it can block on an unresponsive server. Neither is wrong to
use — but treat their failure as *no answer*, never as *bad answer*.

**A check whose source has gone is not unknown. It is blind, and blind is a failure.** If the thing
a check reads no longer exists, it can never go red again. That covers a workflow that was deleted,
or whose live version stopped writing the marker the check reads. That is not a probe that couldn't
answer this time; it is a probe with nothing left to ask. Report it as a failure, worded as
blindness ([C20 · A queue pipeline](examples/C20-queue-pipeline.md)).

**A value can change format in the middle of the operation you are watching.** Linux software
RAID's `/sys/block/<md>/md/raid_disks` holds a plain number, except while a reshape changes the
number of disks: then it reads `NEW (OLD)`, such as `6 (5)`. A reshape watcher whose parser required
a plain number scored every reading unparseable from the moment the reshape began, and for hours
stopped reading the per-drive SMART counters it existed for, early on, when a failing drive mattered
most. Its alert said only
*"unparseable (ssh exit 0)"*: the one thing it knew was that SSH worked. Three things would have
caught it sooner:

- **A test input for a state you have never seen is a belief.** Capture a fixture from the live
  system *in* that state as soon as you can (here, the reshape's first minutes) and test the parser
  on it.
- **Parse strictly, accepting only what you can prove.** The fix takes the `NEW` value and nothing
  looser, and the old parser was shown to fail on the captured reading.
- **An alert names the field that failed, with its raw value.** `DISKS=6 (5)` in the mail would have
  explained it at a glance. (Not built for that watcher, a temporary one; recorded for the next.)

## Some things a central checker cannot see

A remote prober reaches anything on the network. Three important things aren't on the network:

- **A service with no listening port** — an outbound bridge, an agent, a queue worker. Nothing to
  probe; the right check is "is the process actually running?" — but that answers whether a service
  is **up**, never whether a **job finished**. See *Liveness is not completion* above before reusing
  it on batch work.
- **Local state** — a mount, a disk filling up, a batch job's last exit code.
- **The monitor itself.** If your health checker dies, it does not alert you that it died. Some
  *other* node has to cross-ping it.

So expect **two tiers**: a central checker for everything reachable, and a small local probe on
each node that matters, covering what the central one structurally can't.

### Who watches the watcher

**Let two machines watch each other.** In the source fleet, a small gateway runs the central checker and the
always-on server runs the local probe.

- **The server watches the checker.** Its probe asks for the checker's page. A wrong answer is a failure at once. No
  answer is *unknown*, which becomes an alert after four in a row, about an hour.
- **The checker watches the server.** Every probe run that finishes reports to it, and it alerts when the reports
  stop. This is called a **heartbeat**.

The heartbeat was added after one stuck run. A scheduler doesn't start a second copy of a job while the first is still
running, so that one run silenced all of the probe's checks and emails for over half a day, and nothing said so. What it
hung on was never found. Three things came of it:

- **Give each check, and the whole run, a deadline.** When it passes, the run writes what it has, marks the rest
  *could not determine*, and ends.
- **Measure how late the alarm really is.** The window was 45 minutes, and in the test the email took 90: the checker
  looks on a timer of its own, not 45 minutes after the last report. The worst case is twice the window.
- **A heartbeat proves that runs finish, not that the checks are right.**

*The heartbeat's alarm was proven by stopping the reports. No test of the other direction is recorded. If both
machines are down, nobody is told: a known limit, accepted in the source fleet. The starter in
[`skeleton/monitoring/`](../skeleton/monitoring/README.md) has no heartbeat yet.*

## The services that survive are the ones that mislead you

Worth stating plainly, because it decides *what* to check. When a node half-fails, the components most
likely to still be running are the **infrastructure** ones — the SSH daemon, the mesh VPN client, the
remote-access agent. They are services proper: they start at boot, they need no session, they have
nothing to do with the work.

So they stay green. The machine answers, resolves, and accepts connections while the thing it exists
to do is not running at all. Every "is the host up?" check agrees that everything is fine, and the
better your access tooling, the more convincing the illusion.

Check the **work**, and prefer a signal that a merely-running process cannot produce:

- Not "the service listens" but "it returns the expected content".
- Not "the queue manager is up" but "the queue is non-empty" — an application that restarted without
  its state will happily serve an empty one, and a process check passes every time.
- Not "the tunnel is connected" but "traffic is actually flowing through it on the port we expect".

The rule of thumb: if a check would pass on a freshly-installed copy of the application with none of
your data, it is testing the wrapper rather than the work.

## Alert out-of-band from what you're watching

Your alerting must not depend on the stack it monitors. If notifications route through the
automation platform, then the outage that takes down automation also takes down the notification
about it — you learn nothing precisely when it matters most.

Give alerting **its own path**: a standalone mailer with its own credential (an SMTP app password
is enough), independent of your services. The credential is a secret a *daemon* reads, not your
shell — see [06 · Secrets](06-secrets.md) for that recipe.

## Alerts a human will actually read

An alert nobody reads is worse than no alert: it trains you to ignore the channel.

- **Dampen flapping.** Fire after N consecutive failures, not the first blip, and say when it
  recovers. A network hiccup should not page you.
- **Deduplicate by state, not by run.** A check that runs every 15 minutes must notify on the
  *transition* (ok→fail, fail→ok), never on every run. This one decision is the difference
  between a useful channel and a filtered-to-trash one.
- **Say what broke in the subject.** `2 failing — media mount, bridge daemon` beats `alert`.
- **Say what to do in the body.** An alert can fire on time, reach the inbox you read, and still leave
  its reader stuck. Give each check a short description: what is down, whether anyone is affected, the
  most likely cause, a command that looks before one that acts, and whom to ask if that is not it. Prove
  it by inducing that check's own failure (stop the service, say) and reading the mail as the person who
  will get it. Write in the commands you actually ran then, since a dry run can fail where the real
  command works. That proves the command undoes the failure you caused; only a real outage shows whether
  the cause you named is the usual one.
- **Give every sender one subject shape** so you can filter and triage:
  `[<YourTag>/<Kind>/<Source>] text`, where **Kind** is the triage axis (`Alert` = act now,
  `Digest` = scheduled summary, `Report` = finished, FYI) and **Source** is the subsystem. Keep
  Kind and Source as separate slots — "what kind of message" and "what it's about" are different
  axes, and merging them makes every filter ambiguous.
- **Build every subject in one place.** Scripts pass the parts (`--kind Alert --source Backup
  --text "…"`), and only the mailer assembles the subject. It **refuses** a malformed one, with
  a non-zero exit, rather than sending it. Otherwise each script hand-builds its own, and one typo
  quietly moves a whole class of alerts outside your filters.
- **Expect one tool to refuse — and route it through your builder rather than around it.** Health
  checkers often hardcode their subject line (Gatus v5.36 sends `<group>/<name>: Alert triggered`,
  with no setting to change it). If the tool can call a URL on alert, a small localhost relay can
  format and send those alerts with the same builder as everything else. Otherwise accept its
  phrasing and add a second filter rule. Then test in the client you actually read: see
  [E16 §7](examples/E16-fleet-health-and-alerting.md).

### A planned restart is not an outage

One planned restart of the source fleet's server sent about 50 emails, an alert and an all-clear for each check. The
owner took them for something still failing. And a real fault was among them: the container engine had crashed on the way
up, and its emails looked like all the others.

What was built holds the alerts back for a limited time:

- **Only for the machine you restart.** Everything else mails at once, as always.
- **One alert of that machine stays on:** the one that says it has stopped reporting. If it is silent for much longer than a
  restart takes, that is the moment to hear about it.
- **It ends by itself.** You give it a length when you start it, and there is a longest length it accepts. Nobody has to
  remember to switch it off.
- **Anything unclear mails:** no file that says *quiet*, one that can't be read, an end time too far ahead, a check that is
  in none of that machine's groups.
- **What has not come back when it ends is mailed then.** Your health checker may do this part for you. If the program that
  sends the emails *refuses* an alert, Gatus offers it again at every failed check, and forgets it when the service
  recovers. So the sender only has to say no, and store nothing.
- **What you give up:** something that fails and recovers inside the quiet time is never mailed. Look for that yourself
  before you call the restart done.

| Turned down | Why |
|---|---|
| Collect the alerts and send one summary | the sender would have to keep them safe through its own restart. If it lost them, nobody would know that anything had failed |
| The checker's own maintenance window | a fixed time in its settings: two edits and two restarts of the checker for each restart of the server |
| Stop the sender during the restart | then nothing at all can reach you, and you have to remember to start it again |
| Always group emails that come close together | put off, not refused: fewer emails, not none, and in a real outage every alert after the first waits |

⛏ *Tested on the real checker by stopping one service three times. Not yet used in a real planned restart, and the starter
relay doesn't have it.*

## Prove the alert path — an induced failure, not a green page

**A dashboard full of green endpoints proves your checks run. It proves nothing about alerting.**
The credential, the sender, the recipient, the spam folder — none of that is exercised until a
check actually fails.

So exercise it deliberately: add a throwaway check guaranteed to fail (point it at a closed port,
threshold 1), confirm the mail lands in the inbox you actually read, then remove it. Do this when
you set it up, and again whenever you change the credential or the recipient. Until you have seen
a real failure email arrive, you have an untested alarm.

⚠ **Proving one alert can set off another.** A throwaway check, or any test setting, changes the monitor's own
configuration, so a check that compares that configuration with the copy in git can raise its own alarm. It
happened here with a change that lasted under a minute. The change had been timed to miss that check, by waiting
for the count of its runs to go up, but the count goes up when a run *starts*. So:

- **Know what else reads the thing you are about to change.** Wait until that check's run has *ended*, by its log
  or the file where it writes its result, and put the original back before its next run is due.
- **Afterwards, look in the inbox,** not only at the log of the alert you were proving. The false alarm sat there
  for hours while the notes said there had been none.

## Syntax-checked is not correct — test the branch that sends

A monitoring script is mostly a path you run constantly, plus one you almost never run: the one
that fires the alert. The rare path is where the bugs live, because nothing exercises it until
the night it matters.

This framework's own tools carried exactly that bug for four weeks. An undefined name sat on
the line that sends the email.
- Every documented check passed. The quick start ran `--dry-run`, which prints the would-be email
  and never reaches the send.
- Meanwhile every real alert crashed.
- Worse, two of the tools saved their "already seen" state *before* that line, so the alert that
  crashed was recorded as delivered and never retried.

Three habits close this:

- **Test the send path with a fake at the boundary.** Point the tool at a fake mailer that records
  what it was asked to send, and can be told to fail, then run the tool for real. `--dry-run`
  tests the report, not the alarm.
- **Run a static undefined-name check in CI** (for Python, `pyflakes`). A parse (`ast.parse`,
  `bash -n`) proves the file is well-formed, not that its rarely taken branch can run. ⚠ Not
  `python3 -m py_compile`: it is not a read-only parse. It writes `__pycache__` next to the file, even
  with `PYTHONDONTWRITEBYTECODE=1` set, which only stops imports from writing.
- **Record "seen" only after the notification succeeded.** A failed send should leave state
  untouched so the next run retries. Otherwise one bad night of SMTP silently swallows the alert
  it was carrying.

The skeleton now does all three: see [`skeleton/monitoring/tests/`](../skeleton/monitoring/tests/)
and the `tools` CI workflow. Each test was proven by deliberately breaking the code it guards and
watching the test fail. A test nobody has seen fail is the same untested alarm as above.

### Prove each test: one planted defect per rule

A passing test proves only that it passed. Whether it would *fail* if the code broke is a separate
question, and the only way to answer it is to break the code and watch. This is mutation testing,
done by hand, and it needs no tool:

1. **List the rules the code enforces:** each branch, each boundary, each "unknown, not a pass".
2. **For one rule, plant the smallest faithful defect** (a *mutant*): a bug someone could plausibly write (turn
   UNKNOWN into FAIL, drop a quote, compare the wrong value). A syntax error proves nothing.
3. **Run the tests. That rule's test must fail, at the assertion that guards it.** A different
   test failing for a different reason doesn't count.
4. **Restore the file, check it is byte-identical,** then the next rule.

A defect that survives is a finding about the **test**, not noise: fix the test, or record why the
mutant is equivalent (it changes nothing observable).

Six traps, each met in practice:

- **A cache ran the previous mutant's code.** Python reuses compiled bytecode while a file's size
  and timestamp look unchanged. Two same-size mutants written within the same second shared one
  cached copy, so "caught" meant the *previous* mutant was caught. Disable the cache for every run
  (`PYTHONDONTWRITEBYTECODE=1`, and delete `__pycache__`).
- **Discarded stderr made a crash look like a pass.** A test script crashed on its last line under
  `2>/dev/null`, and printed exactly what a success prints: nothing. Never discard stderr from a
  test run.
- **A pass that ran the wrong branch.** A test for "never match yourself" passed against a mutant
  that did match itself, because another rule excluded the test's own launching process and hid the
  fault. Check which branch a passing test exercised, and where a caught mutant actually failed.
- **Tests that could not fail.** One stripped away the very padding it existed to detect. Another
  replaced a function that the code had already bound as a default argument, so the replacement
  never took effect. Both passed while proving nothing, and only planting defects exposed them.
- **A planted defect caught on some runs only.** A suite of planted defects that passed on one run
  failed two runs out of three, each time at a different defect's check. One cause was in the test:
  its check that a restart changes a value relied on a value made from an object's memory address
  (`id()`), which Python can give to a new object once the old one is freed, and compared the two
  runs at a single moment, when they could agree by chance. It now numbers each object and compares
  many moments. The other failure, a program the test started that stopped answering, has no known
  cause, but the test had stopped waiting for it after a few seconds without saying so; it now waits
  longer and says what the program last printed. It has passed every run since, which for the
  failure with no known cause is not yet proof. Whether a defect is caught must be the same on every
  run, and only repeated runs show that: run a suite of planted defects several times before
  trusting it. Here, three runs were enough.
- **A planted defect that went empty later.** To prove the alarm for a test message that gets out to a real
  form, a test switched that alarm off, took away the safety net that kept such messages in, and expected its
  check to fail. A second net, added the same day, then stopped the message as well. The check still failed, but
  only because no message got out: it would have failed with the alarm working too, so it proved nothing.
  Whenever you add a safety net, look again at which check catches each planted defect, and why. Here the new
  defects take away both nets, and the test counts the messages that arrive, so a defect that does nothing shows.

Planting defects in this framework's own tools found four gaps, all of which review had missed.
The design templates ask for this up front: *for each rule, the planted defect that proves its test
fails.*

**You can watch it happen.** In this framework's folder:

```sh
python3 skeleton/monitoring/tests/test_tools.py            # first: the tests on the tools as they are
python3 skeleton/monitoring/tests/test_tools.py --mutants  # then: 82 defects, one at a time, in copies of the tools
```

The second takes a minute or two and prints a line per defect, such as:

```
  caught      a stale ok accepted  (fleet-local-check, BackupReadBack)
82 planted defects, 0 survived
```

Know what that proves. The defects are in four of the starter tools, `fleet-local-check`, `fleet-update-check`,
`backup-compare` and `fleet-backup`; the other monitoring tools have none. *Caught* means that some check in the named
group failed, not that the one you would expect did. And run the plain tests first: a suite that already fails would catch everything.

### Run every test every night

A test that runs only when its own project changes can't see what other projects do to it. In the source fleet, a
one-line change in one project broke another project's test, and nobody noticed for almost two days. (The rule being
tested still held; the test was too strict.) Now a nightly job runs them all:

- **From a fresh copy of main,** so no session's own files can break a test or hide a failure.
- **It finds the tests itself,** so a new one joins without anybody adding it to a list.
- **One at a time, each with a time limit.**
- **The health check reads the result:** red if a test failed, *or if the result is more than 26 hours old*. A job that
  has stopped looks like a failure, not like silence.
- **It names the tests it doesn't run, every day, with the reason.**

Its first runs caught two faults. On a Mac a scheduled job may open only 256 files at a time, which the shell the
tests had been run from had hidden. And one browser test had a time limit too short for a busy machine. *New, with
only days of use. It has not yet caught what it was built for, a break between two projects. The framework has no
starter for it yet.*

**Where else they could have run, and why not:**

| Turned down | Why |
|---|---|
| A hosted service, such as GitHub's | many of the tests need programs and images that only the server has. It would have taken a runner on the server, with a token for the repo: more moving parts than the problem was worth |
| Before every push | slows each change by minutes, and every working copy has to be set up for it |
| Each time a change arrives on the server | finds a break within minutes, but runs many times on a busy day, while people work there. This is the next step if a day's delay ever hurts |
| Inside the health checker | turns a check of two minutes, every fifteen, into one of ten |

This framework's own repo does test on GitHub, on every push: nothing in it is private, and its tests need nothing from
anybody's server. That is the easier place whenever both are true.

### Empty output is not a clean result

Many checks pass by printing nothing: a search for leaked strings, a grep for errors, a `find` for
oversized files. **A check that never ran prints the same nothing.** So a check whose success is
silence has to prove it ran: count what it examined, or print a sentinel line at the end, and treat a
missing count or sentinel as unknown ([above](#a-probe-that-could-not-answer-has-not-told-you-anything)),
not as clean.

Ways a shell turns a failed check into clean-looking silence — or a good one into a failure — each met
in practice:

- **`xargs` cannot run a shell function or alias.** A leak scan piped a file list to `xargs rg`. In
  that shell `rg` was a function, so `xargs` never ran it, and the empty output was recorded as "no
  leaks".
- **zsh aborts on a glob that matches nothing, before the command runs.** Under zsh's default
  `nomatch`, `grep pattern dir/*` over an empty directory fails at the glob. The error is the shell's,
  so `2>/dev/null` on `grep` does not catch it, and a caller reading only the output sees clean.
  Collect the files first (`files=(dir/*(N))` in zsh, `shopt -s nullglob; files=(dir/*)` in bash)
  and report a count of zero as its own result, never as clean. ⚠ `nullglob` alone is not a fix: the
  empty glob becomes no arguments at all, so `grep` reads its standard input instead and prints
  nothing (exit 1) or waits forever.
- **BSD `find -size` units are case-specific.** On macOS `c` and `k` are lowercase and `M`, `G`, `T`
  and `P` uppercase: `-size +2G` means gigabytes, while `+2g` (or `+2K`) is an error (`illegal
  trailing character`, exit 1) that prints nothing to standard output. A check that hides stderr and
  ignores the exit code reads that as "no large files".
- **zsh does not word-split a variable.** `cmd="ls -l"; $cmd` looks for a program literally named
  `ls -l` in zsh (`command not found`), where bash runs `ls` with `-l`. A watcher that kept its
  command in a variable failed this way. Use an array or a function.
- **A pipe reports its last stage's status.** `validate | tail -1 && commit` commits when the
  validator fails, because `&&` sees `tail`'s exit status. One config gate shipped like that: the config
  happened to be sound, but the gate had not worked. **A check whose exit status is discarded is not a
  gate** — validate into a file, test its exit code, then act.
- **…and under `set -o pipefail`, a reader that quits early breaks a good check.** `cmd | grep -q x`
  stops reading at the first match; if `cmd` is still writing, it is cut off, and `pipefail` fails the
  whole pipeline. It is a race: one installer's check refused a **correct** code signature in 17 runs
  out of 30. Capture first (`out=$(cmd)`), then match the variable.
- **In zsh, `log` is a built-in, not macOS's `/usr/bin/log`.** Searches of the unified log through a bare
  `log show` return nothing in zsh, and "nothing in the log" gets written down. Call system tools by full
  path in anything that may run under zsh ([17c](17c-case-the-check-that-stopped-the-server.md)).
- **zsh copies output where you did not send it.** In zsh, `cmd 2>&1 >/dev/null | filter` sends stderr
  into the pipe **and stdout too**: two output redirections of one stream become a copy to both
  (`MULTIOS`, on by default). Wrap it in a subshell — `(cmd 2>&1 >/dev/null) | filter` — and the filter
  sees only stderr.

⚠ **Test a script whole, as its user runs it** — under its own shell options (`set -euo pipefail`), not
line by line in your interactive shell. The `pipefail` trap above passed every time its line was tried
alone, and failed inside the script — `pipefail` was the difference.

⚠ **An in-place edit can destroy evidence.** `sed -i` writes a new file, which resets its creation
time. One investigation lost the only record of when a file had appeared, because the file had been
edited in place before anyone asked. Copy a file before editing it when it may be evidence.

The same failure across a machine boundary, where quoting mangles a remote command into empty
output, is in [16 · Multi-node operations](16-multinode.md#quoting-across-an-os-boundary-will-bite-you).

## Updates: automate the noticing, not the upgrading

[07 · Tools & requirements](07-tools-requirements.md) argues you should update deliberately rather
than auto-upgrade. That posture only holds if you actually *know* what's behind — otherwise
"deliberate" quietly becomes "never".

So schedule the **inventory**, not the upgrade: a job that walks every node, asks each package
manager what's outdated, and emails you a digest. It changes nothing. You act on it when you
choose, following [E10](examples/E10-fleet-update-pass.md).

Two blind spots are worth building in from the start, because neither shows up in any package
manager:

- **Version-pinned container images.** Pinning is correct for an appliance, but nothing tells you
  the pin went stale — you find out from a banner inside the app, if ever. Ask the registry.
- **One tool installed two ways.** A manual shim shadowing a package-managed binary, an npm CLI
  next to a cask. Whichever wins the `$PATH` race decides what runs, and upgrades break
  confusingly. This is detectable: flag any command backed by two *different* real binaries.

### The enumeration blind spot, and why patching it one case at a time fails

Those two are not a list. They are the first two instances of a pattern that will keep recurring:
**a class of installed thing that nothing enumerates.** Expect it in at least four shapes:

| Shape | Example |
|---|---|
| A whole **install method** unchecked | containers · language-version tools · binaries dropped into `/usr/local/bin` |
| An **instance** of a checked method unregistered | a second compose stack the image checker was never pointed at |
| **Unreadable input** to a working checker | tags with a variant (`5.13-apache`, `mysql-v2.19.0`) that the parser silently skips |
| A whole **host** unchecked | a machine marked "manual" years ago and never revisited |

The last one is the expensive one, and the easiest to acquire. A host gets labelled *manual* because
some early attempt failed; the label then reads as a decision rather than an absence, and nobody
retests it. Retest the premise — the reason is often narrower than the label. "Needs an elevated
session" is usually true of **installing** and false of **detecting**, and those get conflated. A CLI
believed absent may just not be on the non-interactive `PATH`.

Each of these is tempting to fix with one more special case. Don't: the next one is already waiting,
and a special case can be added *to the very tool built to close the previous three*.

**The general fix is reconciliation.** Invert the question — instead of "check the things on my
list", ask *"what is installed here that nothing is watching?"*

```
   DISCOVERY  (probe each host: which install methods actually hold packages?)
        │
        ├── present + registered as checked    → fine
        ├── present + registered as excluded   → COUNTED in the digest, never silent
        └── present + NOT REGISTERED           → reported as a finding   ← the point
```

Both halves are load-bearing. **A registry alone has the identical blind spot** — it only ever
contains what someone remembered to add. **Discovery alone is noise** — it can't know that a
system-vendored Ruby is deliberately untracked. Skip methods with **zero** installs, or the report
cries wolf about every tool you have but don't use.

**The same holds for files your config manager never deploys.** A script copied by hand to a node it
doesn't manage, or staged by it and installed by hand because the live path needs root, is invisible
to both the config manager and the package managers. Compare each one with its repo copy (the
skeleton's `hash` check), and register each program in `fleet-binaries.conf`, so that the next one
is reported rather than forgotten.
[16 · Multi-node](16-multinode.md) has the two cases.

Two rules keep this honest as it grows:

- **Never mark something "checked" before its check exists.** A registry that claims coverage it
  doesn't have manufactures precisely the false confidence it was built to remove. Verify **both**
  directions: that the check finds a real update, *and* that deregistering the thing makes it report
  as unregistered. One direction proves nothing.
- **Exclusions must stay visible.** An exclude list whose entries vanish from the report becomes the
  next blind spot. Give every exclusion a reason that stands on its own, print an
  `excluded (N)` count, and support a revisit date so "not now" can't silently become "never".

### Three outcomes, never two

Every check must distinguish **clean**, **could-not-run**, and **unregistered**. Collapsing the first
two is the most common bug in this kind of tooling: a command that errors produces no output, and no
output renders exactly like "nothing to report".

Concretely: say *"index not refreshed"* rather than implying an exact count; report an unreadable
version as `UNREADABLE`, never as "current"; and if a discovery pass finds items that are all
registered, say *"3 found, all registered"* — not *"nothing found"*, which is a different and false
claim.

### Don't let the report train you to ignore it

A row that can never be cleared is worse than no row. Two ways to create one:

- **Comparing a floating tag against a pinned resolution.** `3.14-alpine` *resolves to* `3.14.7`;
  reporting an "update" to that tag produces a permanent, unfixable line.
- **Re-proposing something already declined.** A decline is a durable answer. Record it, and
  re-surface it only when the facts change or a revisit date arrives.

Either one teaches the reader to skim the one report where real updates appear.

⚠ **The opposite mistake reports nothing.** A floating tag resolves **at pull time**, so a container created
from an image pulled months ago can run an older 3.14.x than the tag gives today, and a check that compares
tags reads it as current. Compare what is running (its image digest, or the app's own version) with what the
tag resolves to now. That row *can* be cleared: a pull and a recreate (a restart keeps the old image).

### Security updates: raised the same day, and honest about what cannot be flagged

A weekly digest gives a security fix the same single row as any other update. Principle 11 says
security updates are raised promptly ([03](03-governance-rules.md)), and that needs the checker to tell
them apart — which depends on the install method, because each has a different signal or none:

| Install method | Security signal | The question it answers |
|---|---|---|
| Debian/Ubuntu `apt` | the update comes from the distribution's **security suite** (`…-security`) | is this update a security release? |
| Node, through a version manager | Node's release index marks **security releases** | is this update a security release? |
| Python tools (`uv`, `pipx`, `pip --user`) | PyPI lists known vulnerabilities **of the installed version** | is what I run vulnerable? |
| npm globals, Go-built binaries | **OSV** (the open vulnerability database), by name and version | is what I run vulnerable? |
| Homebrew, macOS software update, container images, winget | **none** in what the tool returns | — |

**The shape that works:**

- **A daily, security-only run that alerts on *new* items**, once each. Nothing new, no mail; state is
  saved only after the mail goes out, so a failed send is retried. The weekly digest has a
  security section near the top.
- **Every digest names the methods with no security signal.** By package count the unflagged side is
  often the larger one — a Mac's Homebrew alone — so "no security flag" must never read as "no security
  problem". This is principle 11's *exclusions are visible*, applied to a blind spot you cannot close.
- **A canary per source, on every run:** a query known to return a hit (an old version of a popular
  package with published vulnerabilities; a release index with at least one security release). A
  canary that comes back empty marks that method **unknown — security flagging broken**, never "none".
  Otherwise an API that changes shape looks exactly like a quiet week.
- **Match the security suite generically** (any `-security` suite), not by release name, or the next
  distribution release silently switches flagging off.
- **When the latest version is vulnerable too, say "no fixed release yet"** rather than propose an
  update that fixes nothing.
- **The daily job has a last-run stamp**, and the weekly digest flags it when it is more than two days
  old — a stopped job is otherwise indistinguishable from nothing new.

The starter's `fleet-update-check --security` does this for `apt`, Python tools and npm globals
([`skeleton/monitoring/`](../skeleton/monitoring/README.md#security-updates--the-same-day-not-in-mondays-digest)).

**Two tempting shortcuts that don't work:** grepping changelogs for `CVE-` over-flags (a whitespace-only
fix can name a CVE), and a hand-curated list of "security-critical" packages is a guess dressed as a
signal — the list, not any advisory, decides what counts.

## Settings the platform owns

Some settings are correct when you set them and then quietly stop being true. The platform rewrites
them, with no event, no error and no symptom. Every instance in the fleet this came from was found by
a human noticing something else.

- **Ask whether a file is written by hand or generated.** A NAS rewrote its crontab from its own task
  database when a storage operation finished, wiping a hand-made "disable". It rewrote it again the
  moment someone edited a task in its scheduler. Change what the file is generated *from* (the
  scheduler, the settings screen), never the generated file. Hand-editing it also creates two truths:
  the UI shows the old schedule while a different one runs.
- **Change the setting, not the task that delivers it.** Automatic OS updates were a *setting* whose
  scheduled task only carried it out. Setting it to "notify only" stopped unattended installs
  without fighting the platform, where disabling the task would have been reverted.
- **Some settings live only in the platform's own database,** outside anything you track, such as a
  scheduled task's time limit and battery rules. Define those from an idempotent, tracked script that
  reads its registration back ([platforms/windows](../platforms/windows.md)).
- **Keep a registry of what you set, and read the live value.** Each row is a node, a setting, the
  expected value, and how to read it now; check them on every run. Read the **live** value, never a
  derived file that the same regeneration could rewrite. *Built and running in the fleet this came
  from, where it flags Windows Update services whose start setting no longer matches what was chosen.*
  The starter ships it as the `settings` check type, with a registry template
  ([`skeleton/monitoring/`](../skeleton/monitoring/README.md)): rows name a reader from a fixed set and
  never carry a command, one round trip per node, and a value that is not there is drift (unless
  the platform names it, like a kernel setting or a service: then the reader no longer matches).
- **A script that changes a setting reads the result back.** One "disable" script received *Access
  is denied*, discarded it in an empty `catch`, and reported the setting as off. A control that
  reports success it did not check is worse than none, because it stops you looking.

## A dashboard is not a monitor

If you keep a status dashboard ([04 · Structure](04-structure.md)), be clear about the division:

| | Answers | Freshness |
|---|---|---|
| **Registry dashboard** | "What did we decide is true?" | Refreshed when you commit |
| **Health checker** | "Is it broken right now, and who was told?" | Live, and it calls you |

Both are worth having. Neither substitutes for the other. A dated snapshot that *looks* like
health is worse than no dashboard, because it invites you to trust it.

## Background work has a window, and the window is not the schedule

Most platforms run their heavy background jobs — reindexing, analysis, thumbnailing, compaction —
inside a **maintenance window**, so they don't compete with real use. That window is a *cap on
runtime*, and it's easy to miss because nothing reports it: the job simply stops, and the next day
it starts again.

The failure mode is arithmetic. A backlog that needs 240 hours of processing finishes in ten days
if the job runs continuously — and in **two months** if it only runs a four-hour nightly window.
Same throughput, same hardware, a 6× difference in delivery, and nothing anywhere states which one
you're getting. A real case: a sweep believed to be running continuously was being killed at the
window's end hour every night, discovered only because a human noticed it had gone quiet.

Two things to establish before trusting any ETA for a long backlog:

- **Confirm the actual runtime, don't assume it.** Look at *when* work stops, not just that it
  progresses. Completion timestamps clustered at a wall-clock hour are the tell — a job whose last
  output lands at the same time every night is window-bound, not finished.
- **Check whether a manual trigger has the same bounds.** Often it doesn't: a hand-started job may
  run immediately regardless of the window's *start*, yet still be killed at its *end*. That
  asymmetry is what makes a single daily nudge worthwhile, and it's worth testing directly rather
  than reasoning about — trigger one outside the window and watch whether work begins.

**Settings that sound relevant frequently aren't.** In that case a "process new items as soon as
they arrive" option was read as "run continuously"; it actually governed only how *newly added*
items were handled and had no bearing on whether a backlog sweep respected the window. Adjacent
naming is not documentation — verify what a setting gates by observing behaviour.

## Scaffolding should retire itself

If you automate around a limit like that, the automation is usually for a **one-off backlog**, not
a permanent condition. Once the backlog clears, the platform's normal schedule handles ongoing work
and the extra job is pure residue — a timer firing forever for a reason nobody remembers, which is
how a fleet accumulates cron jobs no one dares delete.

So build the exit condition in from the start. A self-retiring job needs three things:

- **Two ways to be done**, because "done" has two shapes: the target is reached, *or* a full cycle
  produced **nothing new**. The second matters — a backlog often has an unreachable floor (items
  that can't be processed at all), and without that test the job loops against it forever.
- **A refusal to retire on error.** If it can't measure, it must stay installed and exit loudly.
  *Can't tell* is not *finished*, and a job that removes itself on a transient failure is worse
  than one that never retires.
- **A parting message** saying which condition fired and what now covers the work — otherwise its
  disappearance is indistinguishable from it having broken.

Keep it **separate from your monitoring**. It's tempting to let the probe that detects the stall
also fix it, but that turns a notify-only layer into one that mutates, and you lose the guarantee
that your monitoring is safe to run anywhere. Measuring and acting are different jobs; keep them in
different files.

## A backup you have not restored is a hypothesis

Backups are monitoring's blind spot: the job reports success, the file appears, the size looks
plausible — and none of that is evidence you can get your data back. *"It runs in a container" is not
a backup. "The backup file exists" is not a restore test.*

**Prove it, once, deliberately:**

1. **Fetch the archive from the remote target**, not a local copy. A test that reads a file the origin
   machine still has proves nothing about the offsite one — which is the copy that matters.
2. **Verify the archive before trusting it** — integrity check, and a structural count (tables,
   entries) compared against production *before* restoring anything.
3. **Restore into a scratch target**, never over production.
4. **Compare counts and content.** A restore can produce the right number of empty rows. Check that
   real values came back, not just that the schema did.
5. **Clean up**, and confirm production is still serving.

⚠ **A verification step that cannot distinguish "bad file" from "no file" is worse than none.** If the
fetch fails and the integrity check then runs against a path that does not exist, it reports
corruption — an alarming failure for a boring cause. Check existence first, then integrity.

⚠ **Transfer tooling is not uniform.** Appliance-class targets (NAS units, embedded devices) often
accept `ssh` but not `scp`/`sftp`. Use whatever the backup job itself uses; if the job can write
there, that path works.

**For a computer's own documents and settings, the starter does steps 2 to 4 every time it runs.**
[`fleet-backup`](../skeleton/monitoring/README.md#a-first-backup-fleet-backup) restores each archive it makes
into a scratch folder, with the same `tar` you would use, and compares every file before it keeps the archive.
What it can't do for you is step 1: once in a while, take an **old** archive from the backup disk and open a file
from it.

**Record the result with a date.** "Restore-tested" with no date decays into a claim nobody can
check — and the next person has to redo it anyway to find out.

## What to run

The framework ships this as a working module — a mailer, a health-check config with email
alerting, a local probe, an update digest, plus the two blind-spot checks above:
[`../skeleton/monitoring/`](../skeleton/monitoring/). The end-to-end narrative, including the
platform traps that cost real debugging, is
[E16 · Fleet health, alerting, and the update digest](examples/E16-fleet-health-and-alerting.md).

Start with one health check and a working alert email. That single loop — something breaks, you
find out without looking — is most of the value; everything else is refinement.

Next: [17a · Case study — six green checks over one broken system](17a-case-monitoring-the-proxy.md),
[17b · Case study — it failed loudly, into a file nobody reads](17b-case-loud-into-the-void.md),
[17c · Case study — the health check that stopped the media server](17c-case-the-check-that-stopped-the-server.md) and
[17d · Case study — six test rounds before go-live](17d-case-six-test-rounds.md),
then [18 · Setup](18-setup.md) — the onboarding journey that ties everything together into a first
working adoption.
