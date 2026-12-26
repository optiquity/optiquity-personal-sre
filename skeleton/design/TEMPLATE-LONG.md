# Design — <project or thread>

```
status:           draft | agreed | superseded
design-version:   1          # THIS document's version — bump on a MAJOR change only (D9)
template-version: 1.11       # which template version it was written against
form:             long
opened:           <YYYY-MM-DD>
agreed:           <YYYY-MM-DD or em-dash>
```

> **When this is created, which form to use, and how it is named are governed by
> [`RULES.md`](../design/RULES.md).** This file owns only *what to think about*.
>
> **Pairs with** `docs/<project>/POSTMORTEM.md`. Sections 2–4 here become the postmortem's
> §2 and §3 directly — **written once, at the point they are actually known.**

---

## How to use this

**Every section gets an answer. `N/A` is allowed and must carry a reason.**

A section left blank means nobody thought about it. A section saying `N/A — <reason>` means
somebody did, and decided it did not apply. Those are different, and only the second is due
diligence.

⚠ **The failure mode to design against is reflexive `N/A`.** A template long enough to be
thorough is long enough to be skipped, or filled in defensively. If the reasons start reading
like *"not relevant here"* across the board, the form is being performed rather than used —
drop to the short form and be honest about it.

---

## 1. The requirement

What this must do, in terms of outcome rather than implementation. One paragraph.

**What does "done" mean?** State it now, because §5–§8 exist to test whether that definition
is complete. *"It works"* is almost never a sufficient definition of done — the rest of this
document is the argument for why.

**Then the end state, as the owner will check it:** a tree of what will exist, a table, a sample
of the output. The result, not the steps. A wrong layout shows in one diagram and hides in a
paragraph describing the plan.

## 2. Constraints, and an honest feasibility verdict

**List the constraints you are actually working under** — platform edition, hardware, budget,
downtime tolerance, a decision already made and not up for revisiting. **For each, say what it
protects:** a constraint whose purpose nobody can name is the one most likely to be worked around.

**If the work is planned around data that already exists, have you read the actual records it will handle,
not just a count or a summary?** What is really there is a constraint too.

**Which claims here predict what a vendor's product will do, and what is each based on** — its documentation, or a
test you ran? A prediction is not an observation.
**And was each fact observed where the work will run:** on that machine, with the program, launcher and settings
the job really uses? Output from your own terminal is not evidence of what a scheduled job sees.

**For every value this work writes into another system:** what does that system, or the source, change or work out
by itself, and when? How would we see it go wrong? Matching text does not prove a correct result.

**If it calls an outside service, what do that service's terms say about this use, and when did they last
change?** Terms change; a client library's README is not the service's terms.

Then, for the requirement **as constrained**, give one of three verdicts and defend it:

| Verdict | Meaning |
|---|---|
| **Impossible as constrained** | It genuinely cannot be done. Say what would have to change, then stop — do not design around a wish |
| **Possible with effort** | Achievable, at a stated cost. Say what the effort is |
| **Possible but not worth it** | Achievable and not justified. Say what the cheaper alternative gives up |

⚠ **"Remove the constraint" is not a verdict, and proposing it repeatedly is a failure of
this section.** The constraint is usually a decision someone already made for reasons that
outlive this project — a platform edition they chose, hardware they own, a risk they accept.
Treating it as the problem is the shortest path to a clean design and the fastest way to be
useless.

**If you believe a constraint should be revisited, say so ONCE, with the cost of keeping it
quantified — then design within it.** Raising it again is not diligence; it is avoidance of
the real work, which is determining which of the three verdicts is true.

## 3. Alternatives considered

Every approach seriously weighed, with why each was rejected.

**This section becomes the postmortem's §2** — so writing it properly here means the
postmortem inherits it rather than reconstructing it months later, when the reasoning is
gone. It is the single highest-leverage section in this document.

Include options rejected quickly; the fast rejections are often the ones nobody remembers
were considered at all.

## 4. Chosen approach

What will be built, and why this over the alternatives.

**How do the existing things of this kind start, what reaches them, which inventory lists them, and what
monitors them?** Where this one differs from its neighbours, say why.

Where the choice is a **trade rather than a right answer**, say so and name both sides. A
future reader finding this decision surprising deserves to know it was surprising at the time
too.

## 5. Durability — what can silently undo this?

⭐ **The section whose absence most often turns a working change into an incomplete one.**

Ask specifically:

- Can an **OS or vendor update** revert it? (Service configurations, registry policy, power
  settings, firewall rules — all of these are routinely "repaired" by the platform)
- Can **another tool** overwrite it? A config manager, an installer, a vendor agent?
- **Is the file you are changing generated?** If the platform writes it from something else (a
  scheduler's database, a settings screen), change what generates it. The generated file will be
  rewritten, and the UI will go on showing the old value. **Does a vendor ship it?** Then record what the
  vendor's copy sets, and how an upgrade's new copy reaches you.
- **Where else is this setting written** — a runbook, a generator, a second config — that could put the old
  value back?
- Does it survive a **reboot**? A **rebuild**? A **restore from backup**?
- Does it survive the **machine being replaced**?
- Is it recorded anywhere that a future operator would look, or only in the live system?
- **A choice written down is not yet a mechanism.** If this work rests on a decision — a setting, an order,
  a default, a rule in a document — what, in normal use, would fail or complain if that decision were quietly
  reversed? If nothing would, add something that does, or make §6 watch it.
- **Walk the design through every way it can be started** — by hand, at login, at boot, on a schedule, by
  another program. **When it first runs, what must already be true** (the network is up, someone is logged
  in to the screen, the keychain is unlocked), **and what else starts at that moment and could take the same
  thing first** — a folder, a port, a lock, a device?
- **Before a long operation,** list every scheduled job on that machine, or reaching into it, that runs during it.

**If the answer to any of these is "it would be silently undone", the design is incomplete
until either that is prevented or §6 detects it.**

A change that can be reverted with nobody noticing is *functional*, not *done*.

## 6. Detection — how would we know it stopped working?

⭐ **Answer this before building, not after something breaks.**

- What **signal** says it is still working? Does that signal exist yet, or must it be built?
- What signal says it has been **undone** (per §5)?
- Who or what **looks** at that signal, and how often?
- What does the failure look like from **outside** — would anything user-visible change, or
  would it fail silently?
- **Has the person who must act seen a real alert from it** — its subject line or title included, as it
  actually arrives (email, phone notification, chat)? An alert that arrives looking like noise is not a signal.
  **Does it say what failed, and show the value it saw?**
- **When does it turn green again — and is that the moment the thing is actually fine?**

⚠ **"We'd notice" is not an answer.** Name the mechanism.

⚠ **A monitor that watches the wrong layer is worse than none**, because it produces
confidence. Reachability is not function: a host that answers pings while doing no work is
the classic shape of this mistake.

*(Whatever this section misses, the postmortem's §6 will eventually find — and that finding
should come back here as a standing prompt.)*

## 7. Testing — how do we verify it, including the alarm?

Two distinct questions, both required, and a third before any one-way step:

**(a) How is the work verified?** What proves it does what §1 says — by function, not by readback. A setting
accepted is not a setting working. **Prove a permission by using it,** as the account that needs it — a
listing does not show what the account can actually do (parent folders, ACLs, share or privacy controls).
**And prove each test can fail:** for each rule the work enforces, name the planted defect that makes its test
fail. A test nobody has seen fail is as unproven as an untested alarm. **And if a defect is planted by editing
the code's text, show once that when that text is gone, the run says so** instead of counting it as caught.
**And show it passes on a correct input** — a check that rejects good input is as broken as one that misses bad.

**If a test reads something the real job also writes** — a log, a state file — how does it tell its own
entries apart?

**And name what your stand-ins cannot reach:** where a test uses a stand-in for the real thing (a fake
server, a local folder in place of a cloud service, a small file in place of a large one), which
code paths does the real thing take that the stand-in never exercises — and which test covers them
against the real thing? A stand-in that differs from the target in *how it is written to* hides
exactly the failures that live in that difference. **Test a script whole,** under the options and the
shell it really runs with — not a function lifted out of it.

**Which inputs will it really receive?** Test against more than the example you have: the sample files
published by the program or format that produces its input, and real files from other people where you can
get them.

**(b) How is the DETECTION verified?** How do we prove the §6 signal actually fires?

**(c) Before an irreversible step: what must be proven healthy first — and does that list include
the parts you are not changing?** Once a one-way operation starts, a weak part may not be
repairable, replaceable or even testable until it ends. The parts you are not changing carry the
operation too, and they are the ones a pre-flight skips, because they read healthy while nothing has
been asked of them yet.

⚠ **An alarm nobody has tested is an assumption, not a safety net.** The only proof is
**inducing the failure** and watching it fire. A check that has never gone red is not a
check.

## 8. Reliability — behaviour when a dependency is unavailable

What does this depend on — network, another host, a service, a share, an external API?

For each: when it is unavailable, does this **degrade** or **fail**? Does it fail *loudly* or
*silently*? Does it recover on its own, or need a human?

⚠ Pay attention to anything that **blocks** rather than errors. A component waiting forever
on an unavailable dependency is the hardest kind of failure to diagnose, because nothing
reports anything.

**If a run is interrupted partway,** what happens to the work already done? Does the next run
resume it, redo it, or trip over it?

## 9. Fault tolerance — what survives one thing breaking?

Single points of failure, named explicitly. For each, what happens: degraded service, total
loss, or silent wrongness?

**Where redundancy exists, state how much margin it gives and what consumes it.** Redundancy
you have already spent is not redundancy.

## 10. Rollback

Can this be undone? By what procedure, and at what cost?

- Is rollback **tested**, or assumed?
- Is there a point after which rollback stops being possible? Name it
- What does rollback lose — data, configuration, time?

⚠ **A design with no rollback is not disqualified, but it must say so explicitly**, so the
one-way door is walked through deliberately rather than discovered later.

## 11. Blast radius

What does this grant, expose, or reach?

New network exposure · credentials or tokens involved · what a compromise would reach · what
a bug could damage · which other systems are touched.

**Anything that widens reach deserves a sentence on why the widening is necessary.**

**If anything runs with more rights than the user** — an admin task, `sudo`, a service running as root or
SYSTEM — does it run, write to or load anything an ordinary user can change?

**When a security switch, allow list, credential or path check is added or moved,** who or what else can write
or change what it relies on — including in the time between the check and the use — and what stops them?

## 12. Dependencies, both directions

**What this relies on** — versions, services, hardware, other projects.
**What will come to rely on this** — because that determines how expensive it becomes to
change or retire later.

**Does anything this work touches have a plan of its own** — another project's design or plan, a migration
under way, a vendor's announced change or end-of-support date? Read it before building, and say whether this
work agrees with it or departs from it, and why.

## 13. Lifecycle and ownership

Who maintains it. When it is revisited. What conditions retire it. Whether it is registered
with whatever tracks updates, backups and health — and if not, why not.

⚠ **A project with no revisit trigger becomes permanent by default**, including the parts
that were meant to be temporary.

## 14. Documentation

What a future reader must be told, and where it will live. Which runbook, which index entry,
which playbook route.

**If the only record of how this works is the live system, it is undocumented** — and the
first thing that changes it will erase the explanation.

---

## Open questions

Anything unresolved at the time of agreement, with who decides and by when. Keep them visible
until answered, rather than letting them dissolve.

⚠ **An open point blocks the work that depends on it.** It is not settled along the way. A
question put to the owner and not answered is still open: ask again, and build nothing that
depends on it until it is. Work that does not depend on it can go ahead.

---

## Revision log

⚠ **Not every change.** A **major** change to the design bumps `design-version` and appends a line
here; **a small correction — a wrong fact, a stale figure, a typo — is just an edit.** Bumping on
every fix creates churn and conflicting histories, and a long revision log gets misread. **If it is
unclear which one this is, ask.** Full rule: [`RULES.md`](../design/RULES.md) D9.

- **v1 — <date>** — initial design, agreed.
