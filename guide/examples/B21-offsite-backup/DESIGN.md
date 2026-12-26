# Design — off-site backup of the media library, replacing the NAS vendor's sync tool

```
status:           agreed
design-version:   4
template-version: 1.11
form:             long
opened:           day 1
agreed:           day 2
```

> *An example, shortened from a real design. [About these files](README.md). How each part works is in
> [B21](../B21-offsite-backup-to-cold-storage.md).*

## 1. The requirement

Every file in the backed-up part of the library has a **byte-identical copy off site**, proven by a checksum computed
on the NAS and compared with the one the store keeps. New files follow within a day. A deleted file can be recovered
for at least 185 days. **Any file that is not backed up, for any reason, is reported by email**: never again a silent
"complete".

**Done means:**

1. The files the old tool never uploaded, a quarter of the library, are in the store.
2. The new backup runs every night, and the old tool is gone.
3. Each failure in §6 raises an alert, and **each alert has been seen to arrive**.
4. A one-time check has compared every file already in the store with the NAS by checksum.

**The end state, as the owner will check it:**

```
nas
├─ scheduler ── "Media backup" (daily, 02:00)          ← the owner creates it
│               "Media backup test" (disabled; the owner starts it for a test round)
├─ <tools-folder>/                                     writable by root only
│    rclone          one pinned version
│    backup          the wrapper: refuse → copy → check → delete → verify → write the status
│    verify          reads a file's checksum here and in the store, compares, records
│    filters.txt     what is NOT backed up
│    rclone.conf     the upload key: root-only, never in git
│    status.txt      the last run, as KEY=value lines the watcher can read
└─ the old sync tool — gone, after a 30-day trial

store (<bucket>)
├─ <prefix>/         every backed-up file, archive tier, same names as on the NAS
└─ rules             old versions kept 185 days, moved to the archive tier after 1 day

server (the watcher)
└─ daily: the last run · weekly: the NAS against the store, file by file → email on any failure in §6
```

## 2. Constraints, and an honest feasibility verdict

| Constraint | What it protects |
|---|---|
| **No renaming** of files or folders (the owner's decision) | Other programs manage these files by name |
| **One sync tool, not two** (the owner's decision) | *Reason not recorded* |
| The owner does every major step on the NAS; the session prepares, checks before and checks after | *Reason not recorded; a standing rule of the owner's* |
| What is already in the archive tier stays | A week of uploading, and six months of paying twice: the tier bills a minimum of 180 days |
| The NAS's disk array was being converted at the time, with less redundancy than usual | The source itself: heavy reading slows the conversion |
| No keys in any repo; the session never handles them | [Rule 3](../../03-governance-rules.md) |

**Verdict: possible with effort.** "Make the old tool handle it" is **impossible as constrained**: the list of
characters it refuses sits in a file that every update of the package overwrites.

**What this predicts about other people's software, and what each prediction rests on:** that the store keeps a
whole-file checksum for every upload (read from the existing objects, then tested); that rclone recognises the old
tool's uploads without sending them again (a dry run); how the tier's minimum storage period is counted (the vendor's
documentation). **The store's terms for this use:** *not recorded*; the question is newer than this design.

## 3. Alternatives considered

| Option | Outcome |
|---|---|
| Keep the old tool and **rename** the files it refuses | **Refused by the owner.** Do not propose again |
| Keep the old tool and add a **second uploader** for the names it refuses | **Refused by the owner.** Do not propose again |
| Keep the old tool and **edit its filter file** | Rejected: unsupported, and undone in silence by the next update |
| A backup program with **its own packed format** | Rejected: it can't take over plain files already in the store, so everything would be uploaded again |
| The store vendor's **own command-line tool** | The fallback: official and simple, with fewer safety features |
| **Write our own uploader** | Rejected: retries and large uploads are solved problems. Only the checksum check is our own, because no tool did it, and it only reads |
| rclone on the **server**, reading the NAS over the network | Rejected: every byte crosses the network twice, and the backup stops whenever the server does |
| **rclone on the NAS** | **Chosen** |

## 4. Chosen approach

rclone copies, then a check compares both sides, and only then does anything get deleted. Every upload's checksum is
compared with the store's own. A second machine watches. The commands and the reason for each option are in
[B21, *The design, part by part*](../B21-offsite-backup-to-cold-storage.md#the-design-part-by-part).

**The decision that mattered most:** never let the sync tool delete by itself. A run compares first. If more than 200
files, or 100 GiB, would go, it deletes **nothing** and asks the owner.

⚠ *Corrected while building, day 2.* This section first relied on rclone's own limit and said it stops with nothing
deleted. It deletes **up to** the limit, then stops.

## 5. Durability — what can silently undo this?

| What could undo it | Silent? | Prevented or noticed by |
|---|---|---|
| A NAS system update replaces files | — | The tools live on the data volume, which updates don't touch. The daily check would notice (first proven in week 12) |
| The scheduled job is changed or switched off | **Yes** | The watcher compares its settings daily, and alerts after 36 hours without a success |
| The scripts on the NAS drift from the repo, or a fix is never installed | **Yes** | The watcher compares the installed copies with the repo's |
| rclone is replaced by another version | **Yes** | One pinned version, compared daily |
| The upload key is switched off | No: runs fail loudly | The status file |
| The key file becomes readable by others | **Yes** | Its permissions are compared daily |
| Someone turns the old tool back on | **Yes** | A daily check that its task is gone, *planned to start only once the tool was removed*. ⚠ Nothing watched it during the trial, when it was only paused (postmortem §5) |
| The store's settings change: versions no longer kept, a rule removed | **Yes** | Read daily, through a key that can only read names, sizes and settings |
| A power cut in the middle of an upload | No | The next run sends the file again |

## 6. Detection — how would we know it stopped working?

⚠ **The lesson this section is built on:** the old tool said "complete" for over a year with a quarter of the library
missing. So **the tool's word is not proof; the store's listing is**. Every failure is an **email**, not a line in a
log. And *can't tell* counts as failing once it has happened four times in a row.

| Failure | Signal | Read |
|---|---|---|
| No successful run for 36 hours | the status file's date | daily |
| A run that is still going but has stopped moving | no progress for 6 hours | daily |
| A run failed, or a file could not be backed up | the result, with the first file names | daily |
| The deletion limit was reached | a flag; nothing was deleted | daily |
| An upload doesn't match, or was never checked | the checker's own counts | daily |
| Something on the NAS is not in the store, **whatever the cause** | a file-by-file comparison from the watcher's own two listings | weekly |
| A setting from §5 has changed | one row per setting, each with its expected value | daily |
| The old tool is back | a row that expects its task to be gone, from the day it is removed. ⚠ *Never added; the package was uninstalled instead* | — |

**From outside, every one of these is silent.** Nobody sees anything change when a backup stops.

**Not solved here:** if the watcher itself is down, nobody reads any of this. *(Solved outside this project in week 2:
a second machine alerts when the watcher's reports stop, [17](../../17-monitoring.md#who-watches-the-watcher).)*

## 7. Testing — how do we verify it, including the alarm?

- **Where:** a test folder on the real NAS, uploading to a test area in the real store. The old tool and the real
  library are not touched.
- **The work:** 30 tests, each with the **planted defect that must make it fail**, wherever one can be planted. Eight
  more came with later versions. Half of them are listed with their results in [`TEST-RESULTS.md`](TEST-RESULTS.md).
- **The alarm:** cause each failure in §6 and see the email arrive, then the "recovered" email.
- **A restore:** one file, brought back from the archive tier and compared byte for byte.
- **Before each step that can't be undone:** the disks' error counts and the array's state, *including the disks not
  being changed*, before the first real run; 30 clean nights and a clean comparison before the old tool goes.

## 8. Reliability — behaviour when a dependency is unavailable

| If this is unavailable | What happens | Loud? | Recovers by itself? |
|---|---|---|---|
| Internet, or the store | Retries, then the run fails. Nothing is deleted after an error | Yes | The next night |
| The upload key | Every request is refused | Yes | No: the owner makes a new key |
| The library's volume | The run refuses to start | Yes | When the volume is back |
| A tenth of the library or more, compared with the last run | The run was to refuse to start | — | ⚠ *Never built; see the note below* |
| The NAS's scheduler | Nothing runs | **No**, until the 36-hour check | No |
| The watcher | Backups go on, and nobody hears of a failure | **No** | When it is back |

**A run stopped partway:** the next run finishes the upload **and checks what the stopped run had already sent**.
*(The second half was missing until version 2.)*

⚠ *Corrected in week 11.* The row about a tenth of the library described a check the script never had. The owner chose
to correct the design and not build it: the deletion limit already holds back a large loss, and a deleted file's last
version is kept for 185 days.

## 9. Fault tolerance — what survives one thing breaking?

- **The NAS fails:** this is what the backup is for. At most a day of changes is lost.
- **A wrong deletion:** 185 days of old versions. What uses up that margin is **time without noticing**, which is why
  the comparison is weekly.

## 10. Rollback

Until the old tool is removed, one step: resume it and switch the new job off. **The one-way door is removing the old
tool**, so it stays for a 30-day trial. Undoing a wrong deletion is tested before it is ever needed (T-12).

## 11. Blast radius

- **The upload key** can list, upload, mark files as deleted and read checksums. The permission to read a checksum
  also lets it read a file, but only the few small ones outside the archive tier. In the backup's area it can't remove
  old versions, restore archived files or change the store's settings. Stolen, it could add junk or hide files; both
  can be undone for 185 days.
- **The watcher's key** can read names, sizes and settings. It can't read or change a file.
- **The job runs as root on the NAS**, so nobody else may be able to change its scripts: they belong to root, and the
  watcher checks that.
- **No new way in:** nothing listens for connections.

## 12. Dependencies, both directions

**It relies on** the NAS's scheduler and clock (dates decide what is uploaded), the store, and the watcher's checks
and mail. **What will rely on it:** a later reorganisation of the library, which has to raise the deletion limit for
one run. **Another project's plan it touches:** the disk array's conversion, which shares the disks. The upload is
held to half the line by day because the household shares it; load tests then showed the conversion could bear that
rate.

## 13. Lifecycle and ownership

- **Owner:** the person. The session that owns the repo maintains it.
- **Registered in the same commit that built it:** rclone with the update checker, the settings from §5 with the
  watcher, and the job with the list of backups.
- **Keys:** replaced once a year, or at once if exposed.
- **Look again** at a new major version of rclone or of the NAS's system, and before the library is reorganised.

## 14. Documentation

- **The owner's steps:** [`OWNER-STEPS.md`](OWNER-STEPS.md), written before the first of them was due.
- **A runbook:** what each result means, how to stop a run, restore, undo, raise the limit once, replace the key.
  *(Left out of this example.)*
- **The scripts:** in the repo, never edited on the NAS.

---

## Open questions

Thirteen, one of them in three parts, were put to the owner **one at a time, each with a recommendation**. All were
answered on day 2, before the design was agreed. Two of them:

| Question | Recommendation | Answer |
|---|---|---|
| When a file is deleted on the NAS, delete it off site too? | Yes, with a limit of 200 files or 100 GiB a night | Yes |
| How fast may it upload? | Half the line by day, all of it at night | Yes |

---

## Revision log

- **v1 — day 2** — agreed.
- **v2 — day 4** — a stopped run's uploads are checked by the next run. Found by reading the code before a planned stop.
- **v3 — day 7** — a run is judged against the files that existed when it started. The first run was still going, and
  files had arrived since it began. Judged the old way, it was bound to end "failed" (it did, on day 10), and so was
  almost every run after it.
- **v4 — day 15** — the size half of the deletion limit really measures. Until then it always read zero.
