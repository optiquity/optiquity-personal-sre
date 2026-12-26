# Design — <project or thread>

```
status:           draft | agreed | superseded
design-version:   1          # THIS document's version — bump on a MAJOR change only (D9)
template-version: 1.11       # which template version it was written against
form:             short
opened:           <YYYY-MM-DD>
agreed:           <YYYY-MM-DD or em-dash>
```

> **When this is created, which form to use, and how it is named are governed by
> [`RULES.md`](../design/RULES.md).** Sections 2–3 become the postmortem's §2 and §3.
>
> **Use the short form for small, reversible, low-blast-radius work.** If any answer below
> turns out to be long, uncertain, or uncomfortable — **switch to
> [`TEMPLATE-LONG.md`](../design/TEMPLATE-LONG.md).** Discovering that is the form doing its job, not a
> failure.

---

**Every section gets an answer. `N/A` is allowed and must carry a reason** — a blank means
nobody thought about it; `N/A — <reason>` means somebody did.

## 1. The requirement, and what "done" means

One paragraph. State the outcome, and state the condition that makes it finished.

**Then the end state, as the owner will check it:** a tree, a table, a sample of the output. The
result, not the steps. A wrong layout shows in one diagram and hides in a paragraph.

## 2. Constraints, and the feasibility verdict

What you are working under, then one verdict, defended:
**impossible as constrained** · **possible with effort** · **possible but not worth it**.

**For each constraint, say what it protects** — a constraint whose purpose nobody can name is the one most
likely to be worked around.

**If the work is planned around data that already exists, have you read the actual records it will handle,
not just a count or a summary?** What is really there is a constraint too.

**Which claims here predict what a vendor's product will do, and what is each based on** — its documentation, or a
test you ran? A prediction is not an observation.
**And was each fact observed where the work will run:** on that machine, with the program, launcher and settings
the job really uses? Output from your own terminal is not evidence of what a scheduled job sees.

**For every value this work writes into another system:** what does that system, or the source, change or work out
by itself, and when? How would we see it go wrong? Matching text does not prove a correct result.

**If it calls an outside service, what do that service's terms say about this use, and when did they last
change?**

⚠ **"Remove the constraint" is not a verdict.** If you think a constraint should be
revisited, say so once with the cost quantified, then design within it.

## 3. Alternatives considered, and the choice

What else was weighed, why not, and what was chosen. *(Becomes postmortem §2 and §3.)*

**How do the existing things of this kind start, what reaches them, which inventory lists them, and what
monitors them?** Where this one differs, say why.

## 4. Durability — what can silently undo this?

⭐ OS or vendor updates · another tool overwriting it · reboot · rebuild · restore · machine
replacement.

**Is the file you are changing generated?** Then change what generates it. **Does a vendor ship it?** Then
record what the vendor's copy sets, and how an upgrade's new copy reaches you.

**Where else is this setting written** — a runbook, a generator, a second config — that could put the old
value back?

**A choice written down is not yet a mechanism.** If this work rests on a decision — a setting, an order, a
default, a rule in a document — what, in normal use, would fail or complain if that decision were quietly
reversed? If nothing would, add something that does, or make §5 watch it.

**Walk the design through every way it can be started** — by hand, at login, at boot, on a schedule, by another
program. **When it first runs, what must already be true** (the network is up, someone is logged in to the
screen, the keychain is unlocked), **and what else starts at that moment and could take the same thing first** —
a folder, a port, a lock, a device?

**Before a long operation,** list every scheduled job on that machine, or reaching into it, that runs during it.

**If anything here would silently undo it, either prevent that or make §5 detect it.**

## 5. Detection — how would we know it stopped working?

⭐ Name the **signal**, whether it exists yet, and what looks at it.

⚠ *"We'd notice"* is not an answer.

**Has the person who must act seen a real alert from it** — its subject line or title included, as it actually
arrives (email, phone notification, chat)? An alert that arrives looking like noise is not a signal. **Does it
say what failed, and show the value it saw?**

**When does it turn green again — and is that the moment the thing is actually fine?**

## 6. Testing — the work, and the alarm

How the work is verified **by function**, and how the §5 signal is proven to fire — by
**inducing the failure**. A check that has never gone red is not a check. **Prove a permission by using it,**
as the account that needs it — a listing does not show what the account can actually do (parent folders, ACLs,
share or privacy controls).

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
exactly the failures that live in that difference. **Test a script whole,** under the options and the shell
it really runs with — not a function lifted out of it.

**Which inputs will it really receive?** Test against more than the example you have: the sample files
published by the program or format that produces its input, and real files from other people where you can
get them.

**Before an irreversible step:** what must be proven healthy first — and does that list include the
parts you are not changing?

## 7. Rollback

Can it be undone, how, and at what cost? If it cannot, **say so explicitly** so the one-way
door is deliberate.

**If a run is interrupted partway,** what happens to the work already done — does the next run resume it,
redo it, or trip over it?

## 8. Anything else that matters here

Blast radius, dependencies, ownership, documentation — whichever apply. If two or more need
real answers, **this is long-form work.**

**If anything runs with more rights than the user** — an admin task, `sudo`, a service running as root or
SYSTEM — does it run, write to or load anything an ordinary user can change? Answer this even if nothing else
here applies.

**When a security switch, allow list, credential or path check is added or moved,** who or what else can write
or change what it relies on — including in the time between the check and the use — and what stops them? Answer
this too even if nothing else here applies.

---

## Open questions

Unresolved items, who decides, by when.

⚠ **An open point blocks the work that depends on it.** A question put to the owner and not
answered is still open: ask again, and build nothing that depends on it until it is.

---

## Revision log

⚠ **Not every change.** A **major** change to the design bumps `design-version` and appends a line
here; **a small correction — a wrong fact, a stale figure, a typo — is just an edit.** Bumping on
every fix creates churn and conflicting histories, and a long revision log gets misread. **If it is
unclear which one this is, ask.** Full rule: [`RULES.md`](../design/RULES.md) D9.

- **v1 — <date>** — initial design, agreed.
