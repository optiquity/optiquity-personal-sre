# Postmortem — off-site backup of the media library

```
status:             draft — one check is still to come (§7)
kind:               triage
opened:             day 1
closed:             —
postmortem-version: 1
template-version:   1.3
```

> *An example, shortened from a real postmortem. [About these files](README.md). While the project was open this was a
> list of dated lines, one added whenever something happened. Most are tidied into prose here; §5 shows three of those lines. The testing half is
> told in full in [17d](../../17d-case-six-test-rounds.md).*

## 1. The task or problem

The owner asked for a check, not a project: *make sure the backup is handled properly; I think it already is*.

**As observed, before any diagnosis:** the sync tool's screen said **complete**. The monthly bill was lower than that
much data should cost.

## 2. Solutions considered

**(a) Why is a quarter of the library missing while the tool says complete?** In the order they were believed:

| Hypothesis | Outcome |
|---|---|
| Files written over the network, which the tool never notices | **Wrong.** A folder unchanged for years was in the tool's own record, but some of its subfolders never were |
| A first upload that was cut short | **Wrong.** The same folder rules it out, and a restart since then had not picked the files up |
| The tool refuses these **names** | **Right.** Its filter file lists the characters. No uploaded file contained one |

**How to replace the tool:** the options and why each lost are in [the design, §3](DESIGN.md#3-alternatives-considered).

**(b) Refused by the owner. Do not propose again:** renaming the files; running a second uploader beside the old one.

## 3. The chosen solution, and why the others were ruled out

rclone on the NAS, pinned, with a wrapper that compares before it deletes. The owner set the bar before the design was
written: no switch-over until every edge case had been designed for and tested, with a checksum compared at both ends if
the store offered one.

**A trade, not a right answer:** the first run could have been slowed down to go easier on the disks. The owner asked
for that, then said what the worry was: the disks wearing out. Load is not what wears them out, and a slower run meant
longer without an off-site copy of the missing files. That extra limit was dropped before it was installed; the
design's own daytime limit stayed.

## 4. What went right

- **Three independent counts agreed, name by name:** the finished inspection (day 1), rclone's own check and the
  watcher's comparison.
- **The files already in the store were plain copies,** so the new tool could take them over. The rehearsal showed
  nothing would be sent twice.
- **The owner's bar.** Six test rounds found eight defects before go-live. Two would have let files skip the checksum
  check without a word.
- **Old versions kept for 185 days** made every mistake with a deletion one that could be undone.

## 5. What went wrong, and how it was mitigated

**What an entry looks like while the work is going on.** Three of the real lines, shortened, before they were tidied:

> - **Day 1 (execution)** — Two causes were put in the plan as suspects before any evidence; both were wrong. They were
>   labelled unverified, which kept them from being acted on.
> - **Day 2 (execution)** — The design said the tool's deletion limit stops a run with nothing deleted. It deletes up to the
>   limit, then stops. Found while building.
> - **Day 14 (systemic)** — The old tool's pause did not survive the NAS's restart. The cause is inferred from the timing,
>   not read: its settings can't be read.

**Failures of execution**

- **The first count of missing files was too low.** It came from a listing that had not finished. *Marked as
  superseded in the plan, not deleted.*
- **The owner's steps named an option that isn't on that screen.** It came from the vendor's general instructions. *The
  owner asked, and the step was corrected.*
- **A test passed while the thing it was for was broken** (day 4). It stopped a run and checked that the *next* run
  succeeded. Nobody asked what had become of the files the stopped run had already sent: they were never checked.
  *Design v2.*
- **Every test ran against a folder that never changed** (day 7). The real library gains files every day, so the first
  real run was going to end "failed" for files that arrived while it ran, and so was almost every run after it.
  *Design v3.*
- **The new version checked everything a second time** (day 10). It took the first run for a stopped one, because the
  old script never noted that it had finished. Days of extra work, and no night run on days 11 and 12. *Left to run,
  until the shutdown below; no data was at risk.*
- **A guard in the design was never built,** and nobody noticed for eleven weeks: the run was to refuse if the library
  had shrunk by a tenth. *The owner chose to correct the design and not build it (§7).*
- **"The load is too high" was taken as the goal.** The goal was the disks (§3). One question first would have given the
  right advice the first time.

**Systemic failures**

- **The old tool skipped a quarter of the library for over a year and said "complete".** *Replaced; both sides are now
  compared every week by another machine.*
- **A check that runs for days could not resume** (day 12). An unplanned shutdown stopped the second check two-thirds
  done, and the script would have started it again from the beginning. *A one-off script took the files already
  matched off the list. The checker itself still can't resume.*
- **The old tool came back** (day 12, noticed on day 14). It was paused as the rollback, and after the restart it
  uploaded for two days until the owner saw it. *Its key was switched off that day, the files it had sent were checked
  and all matched, and it was removed after the trial.*
- **The size half of the deletion limit had never worked** (day 15). The lookup returned nothing for files in folders,
  so the total was always zero. Every test passed, because no test tripped that half. *Design v4: a size that can't be
  read now stops the deletion.*

## 6. What would have caught this sooner

- **(a) A signal that already existed:** a count of files per folder, on the NAS and in the store. Both were free to
  read on any day of that year. Nobody compared them.
- **(a)** The old tool's documentation lists the characters it refuses. Checking them against the real file names on the
  first day would have shown the problem.
- **(b) A signal that should have existed:** anything at all watching that the old tool stays off. A pause is a state
  inside an app, and no check read it.
- **(c) A test discipline:** *every limit gets a test that trips it.* The size limit had none.
- **(c)** *Test the hand-over in every state the old version can leave behind.* A stopped run was tested; a finished
  one, the state that was certain to happen, was not.
- **(c)** *Look at the interrupted work, not at the recovery.*
- **(c)** *Ask what your stand-in never does.* The fast suite (`TEST-RESULTS.md`) used a local folder in place of the
  store, and a folder never receives a large upload in parts. The worst defect of round 1 lived there. The test
  library had the same fault: it stood still.

The last two are standing questions in the [design templates](../../../skeleton/design/RULES.md) now. That is the loop
working: a miss here became a question every later project is asked.

*Added when this example was written:* nothing in this list would have caught the guard that was never built. **Compare
what was built with what was designed, line by line, before calling it done.**

## 7. Final state, and follow-on work

Switched over on day 3; every night clean since day 14. The old tool was removed in week 8. A system update, a restart
and a new version of rclone were survived in week 12.

| Follow-on | State |
|---|---|
| Compare every file in the store with the NAS, by checksum, once | **scheduled**: after the NAS's own disk check |
| Re-check a small part every week | **scheduled**: after that. It also closes the gap for a replaced file with the same size and an older date |
| Let the checker resume from its own saved results | **proposed**: no decision on record. It matters most for the first row, a far longer check |
| Watch that the old tool stays gone | **not done**: the row planned in the design was never added, and the reason is *not recorded*. The package is uninstalled, so there is nothing left to restart |
| A separate fix for a replaced file with the same size and an older date | **declined** by the owner, because the weekly re-check covers it |
| Refuse to run if the library has shrunk by a tenth | **declined** by the owner; the deletion limit is the guard |

**Does this belong in anything you publish?** Yes: B21, 17d, the `backup` and `backup-compare` rows of the monitoring
starter, and this example.

---

## Revision log

Still at version 1: it has never been final.

## Related

None in this folder.
