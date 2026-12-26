# B21 · An off-site backup to cold object storage

**Section B — scheduled services & backups.** Back to the [catalog](../20-example-projects.md).

**What this shows:** a nightly backup from a NAS to an object store's **archive tier**, built so that
every claim the backup makes about itself is checked by something else: the store's own checksum
instead of a restore, a comparison run from a third machine, a deletion limit that has deleted nothing
when it trips, and keys that cannot destroy the store's history. Plus the lifecycle traps that make an
archive tier cost more than it should, and the old tool that came back by itself.

**The project's own files are here too:** [the design, status file, postmortem, owner's steps and test
results](B21-offsite-backup/README.md), filled in, as an example of how a project is run.

> Generic pattern, no personal config. `<placeholders>` are yours to fill. Commands are for
> [rclone](https://rclone.org) and Amazon S3, which the source fleet used; the shape carries over to other
> tools and stores. Parts marked ⛏ were designed or learned but **not built** in the source fleet.

---

## The scenario

A NAS holds a media library of tens of terabytes, too big to restore often and too valuable to lose. The
off-site copy lives in the store's cheapest tier, where a restore takes hours and every object has a
**minimum storage period** (180 days in S3's Deep Archive). The NAS vendor's own cloud-sync package did the
job, and its screen said **complete**.

## Inspect first: what "complete" was hiding

The project began as a question, whether the library was in fact backed up, and the check came before
any design. It found three things.

1. **A quarter of the library had never been uploaded, for over a year, while the tool reported
   complete.** The vendor package refuses names containing any of a list of characters (`[ ] { } # % ~`
   and others), which media names use all the time. It skips them by design, whether a scan is scheduled
   or started by hand. It was found by **counting**: files and bytes per folder on the NAS, against a
   listing of the store. Both could have been read on any day of that year; nobody compared them.
2. **The old tool kept a record of its own uploads that anyone could read.** That gave three lists to
   compare: the disk, the tool's record and the store. The record and the store agreed exactly, which told
   *never tried* apart from *uploaded, then lost* at once.
3. **Every object already had a checksum the store had computed itself.** S3's default integrity
   protection had stored a full-object CRC-64/NVME with each upload, though the old tool sent none. So any
   file could be checked against the NAS **without restoring it**. Check that your own objects carry one
   (`GetObjectAttributes` shows it); objects stored before a store adds checksums by default will not.

The old tool could not be made to store those names: an edit to its filter file would be overwritten by
the next package update, so it would be silently undone. Renaming thousands of files was ruled out, so the
tool was replaced.

> ⚠ **A sync tool's "complete" means "complete for the files it attempted".** Check the tool's documented
> limits (character rules, path lengths, file types) against your real file names on day one, and compare
> the two sides' listings, not the tool's status.

## The design, part by part

### 1. A tool that stores every name

rclone, **pinned** to one version: its Linux build is a static binary, so an OS update on the NAS cannot
break it by changing a library. It passes the problem characters through unchanged; a test uploads a file
named with **every** one of them. Two options let it take over the old tool's uploads without sending them
again: `--update --use-server-modtime`. Without them rclone would have uploaded the whole library again,
since the old copies carry neither its date metadata nor a hash it can compare.

⚠ `--update` decides by date before size, so a replacement with an **older** date is skipped. The size
comparison after every copy (part 3) re-uploads any file whose size differs. A replacement with the same
size **and** an older date is missed by both. Only re-reading the NAS copy's checksum would see it, and in the
source fleet nothing does that yet (part 4).

### 2. Refuse to start on a missing source

Before anything runs, the backup refuses, loudly and into its status file, if the source folder is
missing, is not on the expected volume, or any of a list of required top-level folders is missing or empty.
Mirroring deletions means an empty source would otherwise mean *delete everything*.

⛏ A floor on the file count (say, fewer than 90 % of the files the last run saw) would catch a partial loss
as well as a total one. The source fleet designed one and did not build it; its deletion limits (part 3) are
what stop a shrunken source from deleting much.

### 3. Copy, then check, then delete, never "sync with a limit"

rclone's `--max-delete` **deletes up to the limit, then stops**. A run that should have been stopped still
deletes the first N files (200, with `--max-delete 200`). So the backup is separate steps:

```
rclone copy   <src> <remote>:<bucket>/<prefix>  --filter-from filters.txt --update --use-server-modtime \
              --s3-storage-class DEEP_ARCHIVE --s3-no-check-bucket --s3-disable-checksum \
              --transfers 4 --use-json-log --log-file <dated log> --stats 1m
rclone check  <src> <remote>:<bucket>/<prefix>  --filter-from filters.txt --size-only --combined <list>
              # each line: "= " same · "+ " only on the NAS · "- " only in the store · "* " size differs · "! " error
rclone copy   <src> <remote>:<bucket>/<prefix>  --files-from-raw <size-differs list> --ignore-times \
              --no-traverse --s3-storage-class DEEP_ARCHIVE --s3-no-check-bucket --s3-disable-checksum
rclone delete <remote>:<bucket>/<prefix>  --files-from-raw <only-in-store list> --no-traverse
              # ONLY after a clean copy and check, and only if count <= N and bytes <= M
              # every call also gets the logging options, into the same dated log
```

- **The same filter file for copy and check**, or every file the copy leaves out reads as missing.
- **Judge the check by its `--combined` file, not its exit code.** rclone's check returns an error whenever it
  finds a difference, and a growing library has differences every night; a missing or partial file is the
  failure.
- **The source fleet also passed `--ignore-case` and `--fast-list`** with every filtered command: its filter
  rules match names in any case.
- **The lists are the check's lines with their two-character mark removed.** The pinned rclone refused to
  combine `--files-from-raw` with other filters, and the check has already applied them.
- `--s3-no-check-bucket`: the upload key may not create buckets, so rclone must not try. `--s3-disable-checksum`
  skips rclone's own MD5 pass, a second full read of every large file; the store still kept a whole-file
  checksum of its own (tested).

**Measure what you would delete, and refuse if you can't.** The size of the files to delete was read with
`rclone lsjson --no-traverse --files-from-raw <list>`. **Without `-R` that lists only the top level**, and
every library file is in a folder, so the total was always 0 and the size half of the limit could never
trip. That was found soon after go-live, when a real deletion of a gigabyte file was recorded as 0 bytes.
The fix has two halves: `-R`, and **every file asked about must come back with a size**, or nothing is
deleted and the run fails. A short answer now fails instead of counting as zero.

⚠ **Every limit gets a test that trips it.** The size half had none, so a lookup that returned nothing
passed every test round. Even the count half's test judged only the run's own report of what it had done.

### 4. Verify by the store's checksum, not by a restore

For every file a run uploads: compute its checksum on the NAS, read the value the store kept (S3's
`GetObjectAttributes`), compare, and write the result to a **manifest** (path, size, date, version,
checksum, when checked). Reading a stored checksum needs `s3:GetObject` and `s3:GetObjectAttributes` (the
`…Version…` pair to read one version), which AWS's API reference states; the first plan assumed metadata
permission alone would do. CRC-64/NVME has no common command-line tool; the source fleet used AWS's CRT
library (`awscrt.checksums` in Python). The verifier also accepts a whole-file CRC-32 or CRC-32C if that is what
the store kept, and reports a per-part (*composite*) checksum as unverifiable, never as passed.

- **Find every upload.** The list comes from rclone's log, plus the size-differs list from part 3. rclone words
  large uploads differently (*"Multi-thread Copied"*, above its 256 MiB cutoff). The first build counted only
  lines starting *"Copied"*, so it skipped the check for most video files. Every upload wording is matched now,
  and a **tripwire** fails any run whose parsed uploads differ from rclone's own transfer count.
- **Check again what could not be checked.** A file whose check *errored* (no answer, as against a wrong
  one) stays on the list for every later run, until it either matches or does not.
- **Keep the list on disk.** Uploads go into an unchecked list the moment the run knows them, and only a
  **completed** check takes them off. Otherwise the list dies with a stopped run: the next run finds those
  files already in the store, uploads nothing for them, and so never checks them.
- **Retry like the vendor's SDK.** The verifier talks to the store through a small client of its own; it
  retries as AWS's SDKs do ([17d](../17d-case-six-test-rounds.md), round 4).
- ⛏ **A check that runs for days should resume from its own saved results.** The source fleet's did not:
  after a shutdown, a one-off script, run by hand, took the files already marked *match* off the list.
- ⛏ **A rolling re-check:** each week, 1/52 of the manifest recomputed and compared, so every file is
  re-verified about once a year. A mismatch means the two copies differ: damage on the NAS, or a replacement
  the copy skipped (part 1). Planned in the source fleet, not yet built.

### 5. Judge each run against what existed when it started

A library gains files every day, so a run that calls itself `failed` for every file not yet uploaded fails
every time, and *failed* stops meaning anything. Before copying, the run lists the source **with the
backup tool itself, through the same filters**, and saves that **start list**.

| Missing from the store after the copy | Counts as |
|---|---|
| On the start list | **not backed up: the run fails**, naming it |
| Not on the start list | **arrived during the run**: reported, not a failure; the next run has it on its own list |

Guards, so the rule cannot excuse everything: **no start list, no verdict**. A listing that fails, or holds
more than 5 % fewer files than the check found in the same run, is treated as broken: nothing is excused.
(Part 2 compares the source with what should be there; this compares two listings of one run.) rclone skips
symbolic links by default, so they are not backed up, and its listing leaves them out with only a notice in
its log. The start list takes them from that log, or every link would pass as an arrival on every run; a link
is reported *not backed up*, by name.

File dates cannot answer *"did it exist at the start?"*: a move keeps the **modified** date, and a
permission change renews the **change** date.

### 6. Keys that cannot destroy history

- **Versioning on**; a deleted file leaves a delete marker over its last version, kept for a few days
  past the tier's minimum.
- **The upload key** may list the bucket, upload, add delete markers and read objects and their checksums,
  under its prefix (and in a separate test area, where it may also clear old versions for the tests). An
  explicit deny stops it deleting old versions, restoring archived objects, or changing versioning, the
  lifecycle, the bucket policy, public access or encryption. A stolen key can add and hide, not destroy,
  for as long as old versions are kept.
- **The watching machine gets its own key**: it may list names, sizes and versions, read the bucket's
  safety settings and its storage metrics, and read or write no object.
- **Prove each refusal.** A live attempt the store refuses proves it. Where a harmless attempt is refused
  before the permission is even checked, it proves nothing; use the provider's policy simulator instead
  ([17d](../17d-case-six-test-rounds.md), round 1).

### 7. The lifecycle traps

| Trap | What happens | The fix |
|---|---|---|
| A rule moves **current** files to the archive tier, nothing else | A file uploaded to the standard tier (as the old tool did) and replaced before the daily move ran leaves its old version there until it expires | A rule for **non-current versions** too, moving them after a day |
| The rule is scoped to one prefix | A new top-level folder is never covered | An empty filter: the rule covers the whole bucket |
| Minimum storage periods | Deleting an archived version early is billed as if it stayed | Expire old versions late enough. S3 counts an old version's move and its expiry from the same day, the day it became old, and starts the minimum when the rule applies rather than at the physical move; so move-after-1 with expire-after-185 gives 184 days in the archive tier, above the 180 minimum (AWS S3 User Guide) |
| Small objects | Lifecycle does not move objects under 128 KB by default | Upload straight to the archive tier, so the lifecycle is only a safety net; the small files cost cents |
| Interrupted large uploads | Their uploaded parts stay, billed, with no object to show for them | Abort incomplete multipart uploads after a few days (7 in the source fleet) |

### 8. Watch it from a third machine

Nothing a person sees changes when a backup stops, so every failure ends in an **email**, sent by a
machine that is neither the NAS nor the store
([E16](E16-fleet-health-and-alerting.md)).

- **Daily, read the backup's status file.** Alert on a failed result, a tripped limit, an unchecked upload,
  a mismatch, or a run that has not succeeded for 36 hours. A run that is **still going** counts only if
  its byte counter moved in the last 6 hours. That needs the backup to **publish progress in every long
  phase**, the checksum check included, or a multi-day check reads as hung.
- **Weekly, compare both sides from the watcher's own listings**: the NAS over SSH at its lowest priority
  (measure that the priority protects something, [17d](../17d-case-six-test-rounds.md)), the store through the
  watcher's own key, so the NAS is not the only witness to its own state. Compare names after Unicode
  normalisation, use the backup's own filter list, and give new files a grace period measured from the
  **change** date, since a move keeps the modified date. Treat a store listing it cannot parse as an error,
  and alert if more than a week passes without a comparison.
- **The hot tier's size is a leak detector.** The archive tier's bucket should hold almost nothing in the
  standard tier; a size above a low ceiling means old versions are piling up again. Lower the ceiling once
  the leak is fixed, and read an unreadable size as *unknown*, never as fine.
- **Settings rows**, each comparing one setting with its expected value: the key file's mode, the scheduled
  task, the pinned version, versioning, the lifecycle rule and public access.

### 9. Retire the old tool for real

The old package was **paused, not removed**, as the rollback, and nothing watched it. After a restart of the
NAS it resumed, by itself as far as anyone could tell (inferred from the timing; its settings were not
readable), and uploaded for two days into the same prefix before the owner saw it running. The new tool's
`--update` then skipped those files, because the store's copies were newer, so they never went through its
checksum check. The old tool's key was deactivated and the package stopped; then a one-off check of those
files found they all matched. After the trial, the package was uninstalled.

> ⚠ **Ask what each state survives.** A pause is a state inside an app that no check reads, and a restart
> may not keep it. If you keep the old tool as a rollback, watch that it stays stopped.

## What was verified, and what was not

*Built and run in the source fleet. Before go-live:*
- *edge-case tests on the real NAS against the real store, in six rounds, and three more after go-live
  (two for later fixes, one for a new version of rclone); most planted defects were seen to make their test
  fail
  ([17d](../17d-case-six-test-rounds.md) has the gaps);*
- *the main alerts proven by their emails arriving ("no progress for 6 hours" and "no comparison for over a
  week" are covered only by tests of the code);*
- *one restore, checksum and bytes identical;*
- *a rehearsal (a dry run of what the first run would upload and delete) that agreed, name by name, with the
  inspection.*

*Then a 30-day trial, the old tool retired after it, and two months of clean nightly runs, the trial
included.*

*Later: the tool, its scheduled task and its key came through a system update and restart of the NAS
unchanged, and the next nightly run was clean. A run stopped mid-way was tested by killing it, and one was stopped for real
by an unplanned clean shutdown; the one-off script in part 4 reused its saved results, and the next nightly
run checked the rest. Still to come: comparing every file in the store, once, by
checksum. Not built: the file-count floor (part 2; the owner chose to rely on the deletion limits), the
rolling re-check and resuming from saved results (part 4). If the
watching machine is down, nothing above is read; since then a second machine alerts when its reports stop
([17](../17-monitoring.md#who-watches-the-watcher)).*

## What you learn from this example

- **"Complete" is the tool's opinion.** Count both sides, from a third machine.
- **The store's checksum is a restore you don't have to do**, if you read it and record every result.
- **A limit that cannot be measured must refuse**, and every limit gets a test that trips it.
- **A key that cannot delete history** turns a compromise into an inconvenience.
- **Judge a run against what existed when it started**, or its verdict stops meaning anything.
- **Retiring is not pausing.**

## Adapt it

In **your** repo: inspect before you design. Count both sides, and read the old tool's limits against
your file names. Then write the copy, check and delete wrapper with its refusals; a checksum verifier with
a durable unchecked list; the two keys and their policies; and the lifecycle rule. Test each rule against a
planted defect on the real store. Add the daily and weekly checks to your monitoring: the skeleton has a
`backup` row that reads your backup's status file, and a `backup-compare` tool and row for the weekly
comparison ([`../../skeleton/monitoring/`](../../skeleton/monitoring/README.md#backups-read-the-backups-own-verdict-and-check-it-from-outside)).
Prove each alert by its email, and do one restore before you rely on it.

**Related:** [B4 · Nightly backup daemon](B4-nightly-backup-daemon.md) ·
[17d · Case study — six test rounds before go-live](../17d-case-six-test-rounds.md) ·
[17 · Monitoring](../17-monitoring.md) · [E16 · Fleet health and alerting](E16-fleet-health-and-alerting.md) ·
[06 · Secrets](../06-secrets.md) · [catalog](../20-example-projects.md).
