# Test results — off-site backup

```
status:  complete — rounds 1–6 before the switch-over, 7–9 after it
where:   the real NAS and the real store, in a test folder and a test area
```

> *An example, shortened from a real record. [About these files](README.md). The story of the rounds is
> [17d](../../17d-case-six-test-rounds.md); this is the record it was told from.*

**How to read it:** the design named a **planted defect** for each test that can have one: a deliberate fault that must
make the test fail. A test nobody has seen fail proves little.

- **✅ + ✅** — it passed on the NAS, and it was seen to fail with its defect planted.
- **✅** — it passed on the NAS.
- ***fast suite*** — the defect was planted there and caught. That is a quick set of checks run on another machine,
  with a local folder in place of the store.

## The rounds

| Round | Day | Result | What it changed |
|---|---|---|---|
| 1 | 2 | 3 problems | Every wording the tool uses for an upload is counted, and a count that differs from the tool's own fails the run |
| 2 | 2 | clean | — |
| 3 | 3 | 1 problem | A refused key now gives its reason |
| 4 | 3 | 2 problems | Retries as the store's own software does; a check that errored is done again |
| 5 | 3 | 2 problems | Progress is shown during the checksum check too; a priority setting that protected nothing is gone |
| 6 | 3 | clean: 32 checks | The exact code that went live |
| 7 | 7 | clean | Design v3, tested while the first real run was still going |
| 8 | 15 | clean: 48 checks | Design v4 |
| 9 | week 12 | the same outcomes as round 8 | A new version of rclone |

One test can make several checks, so these numbers aren't numbers of tests.

## Some of the 38 tests

| Test | Case | Planted defect | Result |
|---|---|---|---|
| T-2 | A file name with every character the old tool refused | Upload one under an altered name | ✅ |
| T-6 | Files the old tool had uploaded are taken over, not sent again | Make one local file newer: only that one goes | ✅ + ✅ |
| T-8 | A replaced file with an **older** date and another size | Leave out the size check | ✅ + ✅ |
| T-9 | A file that changes while it is uploading | Compare with the checksum from before the change: it must not match | ✅ + ✅ |
| T-10 | A link instead of a file | Count links as files that arrived during the run | ✅ reported by name · *fast suite* |
| T-11 | A large file | Give the checker a copy with one byte changed | ✅ · *fast suite* ⚠ with 300 MB, not the 20 GB the design asked for |
| T-12 | Delete a file, then undo it | — | ✅ |
| T-13 | More deletions than the limit | Switch the limit off: the deletions happen | ✅ + ✅ ⚠ It tripped the file count only (see T-37), and it trusts the run's own report of what was deleted |
| T-14 | The library is missing, or not mounted | Remove the guard | ✅ refused · *fast suite* ⚠ an *empty* library was tested only there |
| T-20 | A run killed partway | The script from before the fix | ✅ · *fast suite* ⚠ **the first pass proved less than it said**: nobody checked the killed run's own uploads |
| T-21 | The network drops and stays down | — | ✅ fails loudly, and the next run recovers |
| T-22 | The store refuses the key (tested with a wrong key) | The same run with the right key must succeed | ✅ + ✅ |
| T-23 | A file root can't read | — | N/A: root reads every file |
| T-26 | The NAS restarts | — | ✅ in week 12, after a system update. Until then not tested, though the backup had run after earlier restarts |
| T-27 | Two runs at once | Remove the lock | ✅ + ✅ |
| T-30 | What the upload key must not be able to do | — | ✅ each attempt refused; one had to be proven in the store vendor's permission simulator |
| T-31 | A file that arrives **during** a run | Judge it as if it had been there at the start | ✅ · *fast suite* |
| T-37 | One deletion **larger** than the size limit | The size lookup from before the fix | ✅ · *fast suite*. On the NAS, raising the limit let the same deletion through |

## The alarm

**Eleven emails, and the owner confirmed each one.** Four alerts, each followed by its "recovered" email: a failing
run, the deletion limit, a checksum that doesn't match, too long without a success. One more pair for everything that
goes out in one combined message: scripts that differ from the repo's, a file missing from the store, six changed
settings. And one real finding from the first comparison. They were sent by the real check and the real mailer, from a
scratch copy of the records, so nothing real had to be broken.

⚠ **Not proven by an email:** "no progress for 6 hours" and "no comparison for over a week". Only tests of the code
cover them.

## The restore

One file: restored from the archive tier, downloaded, checksum and bytes identical.

## The rehearsal

What the first run *would* do, uploading nothing. It agreed with the first inspection name by name: a quarter of the
library to send, nothing to send twice, eleven stray files to delete.

## What was not tested

- **A file as large as the largest real one**, before go-live. The first real run was its test, and a failure would have
  raised an alarm.
- **The store being unreachable for days.** A drop of the connection was tested, inside one run.
- **The watcher being down.** Nothing here covers it. Since week 2 a second machine alerts when its reports stop.
