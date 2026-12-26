# Status — offsite-backup

```
status:        stable — running nightly; the next step waits for the NAS's own disk check
opened:        day 1
last-updated:  week 12
template:      1.0
```

> *An example, shortened from a real status file. [About these files](README.md).*

**Summary:** The NAS's media library backed up nightly to an archive tier; new uploads checked by checksum, the older files still to be compared.

## Current state

- **Day 3** — Switched over: the owner approved after reading the test results, paused the old tool and started the
  first run (verified: `ssh nas cat <tools-folder>/status.txt` → `result=running`).
- **Day 10** — The first run is over: a quarter of the library sent, and every checksum matches (verified: the
  checker's own list, 0 mismatches). It ended `failed`, as expected, because files had arrived while it ran. The next
  run is checking all of the first run's uploads **again**, which holds up the nightly run: the old script never noted
  that it had finished (`POSTMORTEM.md` §5).
- **Day 12** — An unplanned shutdown of the NAS cut that second check off, two-thirds done. No night run on days 11 to
  13.
- **Day 14** — The re-check is complete, and the file-by-file comparison is clean for the first time (verified: the
  comparison's state file → 0 missing, 0 size differences). The same day the owner saw the old tool uploading again.
  Its record shows it began minutes after the NAS came back on day 12, so the restart probably ended its pause
  (inferred from the timing).
- **Day 15** — Design v4 installed; test round 8 passed (verified: `TEST-RESULTS.md`).
- **Week 8** — The trial is over: every night since day 14 clean, and so was each weekly comparison (verified:
  `status-history.tsv`, one line per run). The owner removed the old tool, `OWNER-STEPS.md` step 12.
- **Week 12** — A system update and restart of the NAS, then a new version of rclone, both survived. The tools, the jobs
  and the key file were unchanged after the restart, and the next 02:00 run started by itself and ended `ok`
  (verified: the settings checks; `status.txt`). Test T-26 is closed.

**Done, against the design's four conditions:** 1 and 2 are met. 3 is met for the main alerts; two are covered only by
tests of the code (`TEST-RESULTS.md`), and the check that the old tool stays gone was never added. **4 is open:**
queue item 1. The status is `stable`, not `resolved`, for that reason. The disk array's conversion, which it waited
for, ended in week 12.

## Resume here

Nothing is broken. The next piece of work is queue item 1. Before starting it, check that the NAS's own disk check has
finished: both read every file, so they shouldn't run together. The owner's next step is number 13, in week 13.

## Queue

| # | Item | Who | Needs | State |
|---|---|---|---|---|
| 1 | Compare every file in the store with the NAS, by checksum, once | session prepares · owner starts | the NAS's disk check to finish | waiting |
| 2 | Re-check a small part of the library every week, so that each file is checked about once a year. This also closes a known gap: a replaced file with the **same size and an older date** is neither uploaded nor noticed | session builds · owner switches on | 1 | planned |
| 3 | Small faults in the backup's own checks: an installed test that only works from the repo, and four rare cases in the comparison | session | — | recorded |

## Dated items

- **Week 13** — delete the old tool's account in the store. First the session confirms that its key shows no use since
  day 14, and for that the owner has to renew the session's read-only sign-in (`OWNER-STEPS.md` step 13).

## Deferred

- **Queue item 3** — the owner put its first half off until the rest of the work on the store is finished.
- **A second folder** for the same backup — waits for the owner's choice.

**Declined, so that nobody proposes it again:** a check that refuses to run if the library has shrunk by a tenth. It
was in the design from the start and was never built, and no line here said so until week 11, when someone comparing
the write-up with the script found it. The owner chose to correct the design and not build it (`DESIGN.md` §8).

## Machines and services it changes

`nas` (the tools folder and two scheduled jobs) · `store` (one bucket's rules, two accounts) · `server` (its checks). A
lock is taken on each before a change
([16 · Multi-node](../../16-multinode.md#several-sessions-in-one-repo)).

## Documents

| Document | Status |
|---|---|
| `DESIGN.md` | agreed day 2; v4 day 15 |
| `POSTMORTEM.md` | draft, until queue item 1 is done |
| `OWNER-STEPS.md` | step 13 still to do |
| `TEST-RESULTS.md` | rounds 1–9 |

## Related

- **The disk array's conversion** — shares the NAS's disks. Heavy reading was planned around it.
- **The library's reorganisation** (not started) — needs the deletion limit raised for one run.

## Session log

- **Week 8** — The general session read the 30-day result and prepared the retirement steps. Needed the owner: step 12.
- **Week 12** — The general session prepared rclone's new version and the owner installed it, under a lock on `nas`. The
  lock was released once the test round had passed.
