# 17d · Case study — six test rounds before go-live, and what each one caught

*New here? This is one page of a framework for running your own machines with an AI assistant:
[what it is, and where to start](../README.md).*

> A worked example following [17 · Monitoring](17-monitoring.md), and the testing half of
> [B21 · An off-site backup to cold object storage](examples/B21-offsite-backup-to-cold-storage.md).
> Generalised from a real fleet.
>
> 17a–17c are about checks that watched the wrong thing, or watched the right thing and were not heard.
> This one is about the tests that come **before** a check goes live, and why a suite that passes is not
> yet a suite that could fail.

---

## The short version

A new backup, replacing a tool that had silently skipped a quarter of a media library for over a year,
was not allowed to go live until its owner judged it designed and tested for every edge case. Its design
listed 30 edge-case tests to run on the NAS; where a defect could be planted, the test named the one that
must make it fail. Alongside them, a fast suite of its own checks ran on another machine against a fake object
store, and every one passed.

Then the tests ran on the real NAS against the real store, in rounds. The owner started each round; the
operator read the results, fixed what they showed and asked for the next. **Eight problems came out of six
rounds, and each had a fix before go-live** (one fix needed a second try after it). Two of them would have
let files skip the checksum check without a word, though that check was the reason for the new backup;
another would have sounded a false alarm the first night.

⚠ **The local suite showed none of them.** Most lived in a difference between the stand-in and the real
thing. A few it could have caught, had the right question been asked when the code was written.

---

## What each round caught

| Round | Found | The lesson |
|---|---|---|
| 1 | Files over 256 MiB uploaded but **never checksum-verified**: the tool words large uploads *"Multi-thread Copied"*, and the parser counted only lines starting *"Copied"* | **Count what the tool counted.** Match every success wording in the tool's source, and fail the run whenever your count differs from the tool's own total |
| 1 | A permission probe that **could not fail**: to stay harmless it sent an empty request, which the store rejects as malformed before it checks permission | **A probe that cannot fail proves nothing.** Prove the refusal another way (the provider's policy simulator) and report the probe as not applicable |
| 1 | The tool's logs were readable only by root, so every diagnosis needed the owner | Make logs readable as the run writes them, not only when it ends: a first run lasts days (the first fix did it at the end, and the first real run showed why that was not enough) |
| 3 | A refused key stopped the tool with one line marked **critical**, worded unhelpfully; the parser kept only *error* lines, so the status gave no reason and a tripwire fired with a misleading one | Record every severity, translate the tool's wording in the runbook, and **test the property** (a reason is given), not one wording |
| 4 | One connection reset crashed the suite. Behind it, two problems: the verifier's own small S3 client made **one** attempt where AWS's SDKs make three, and a file whose check **errored** was never checked again | **Retry like the vendor's SDK**, from its documented list, and treat *could not check* as *check again next run*, never as done |
| 5 | The **idle I/O priority protected nothing**: measured against a long disk-array job running at the same time, it read 12× slower and slowed the conversion just as much | **Measure a priority setting against the thing it is meant to protect** |
| 5 | Progress was published **only while uploading**, so a multi-day checksum check would have tripped the watcher's *"no progress for 6 hours"* alarm on the first night | **Publish progress in every long phase**, not only the one you watched |

Rounds 2 and 6 found nothing new: round 2 after the round-1 fixes, round 6 on exactly the code that went
live (32 checks by then, all passed).

---

## Why the local suite did not see them

The fast suite's fake store was a **local folder**. The tool copies into a local folder directly, never with
multi-thread uploads, so the wording that broke round 1 could not appear. The largest test file was 20 MB,
below the 256 MiB cutoff. Even the first attempt to reproduce round 1 used a file below the cutoff and pointed
away from the cause; reading the real log settled it.

⚠ **If a stand-in is written to differently from the real target, the failures that live in that difference stay
hidden.** Ask of every test double: *which paths through the code does the real target force that this one never
does?* Here: large files, multi-thread uploads, real network resets, and a disk array busy with something else.
The question has been in the design templates (`skeleton/design/`) since their version 1.5.

Two of the eight needed no real NAS at all, only a question at the time of writing: the S3 client's retries
against the SDKs' documented list, and progress in every long phase, which round 5 found by reasoning about
how long the check would run.

---

## What the rounds missed, found after go-live

Passing six rounds did not make the suite complete. The worst escapes had the same shape: **a test that
asserted on the wrong thing.**

**The interrupted run.** A test stopped a run partway and checked that the following run succeeded, which it
did. It never looked at the files the stopped run had already uploaded. Their list was held only in memory, so
the following run found them in the store, left them alone, and never checked them. It was found by reading the
code before a planned stop, not by an incident. **Assert on the interrupted work, not on the recovery.** The fix
is a durable *unchecked* list, cleared only by a completed check. The design templates have asked since version
1.6: *if a run is interrupted partway, what happens to the work already done?*

**The limit with no test.** The deletion guard had two limits, a file count and a total size. The tests
tripped only the count, and even that test judged the run's own report rather than the store. The size
lookup returned nothing for every real file and passed every round, until a real deletion was recorded as
0 bytes. **Every limit gets a test that trips it.**

**The hand-over between versions.** A later build of the new backup was tested taking over from a *stopped* run
of the build before it. A *finished* run, the state the first real run would certainly be in, was never tried.
The later build took every upload of that run as unchecked and checked them all again: days of extra work,
during which the next nightly runs found it still going and stood down. No data was at risk. **List every state
the old version can leave behind, and test the new one against each.**

**The data was a stand-in too.** Every round ran against a test folder that **never changed while a run was
going**, and the real library gains files every day. The first real run ended `failed` for files added after
it started, and so would almost every run after it, until each run was judged against a list made when it
started. **Ask the stand-in question of the data too:** the test folder sat still; the real library never does.

Smaller ones followed the same pattern: the logs readable only once a run ended, the weekly comparison's
grace period measured from a date that a move preserves, and a stopped check that could not resume from its
own saved results.

---

## The transferable rules

> ⚠ **A suite that has never failed is not yet a suite.** Name the planted defect for every test that can
> have one, and see it fail.

> ⚠ **Count what the tool counted.** Cross-check your parse of its output against its own total, so a new
> wording fails loudly instead of skipping silently.

> ⚠ **A probe that cannot fail proves nothing**, however harmless it is.

> ⚠ **Behave like the vendor's client.** Its documented retry list is the minimum.

> ⚠ **Measure a setting against what it protects**, and ask the owner what that is before optimising
> for the setting itself.

> ⚠ **Assert on the work, not on the verdict.** A recovery test that checks only the recovery passes whenever
> recovery ignores what came before.

> ⚠ **A new version takes over from whatever the old one left**: test it against every such state, not only
> the one you expect.

---

## What it cost

Six rounds over two days, each started by the owner on the real NAS, before the switch-over. One defect
from round 1 alone would have left most video files unverified, behind a status that said `ok`.

*Generalised from the source fleet's record: the backup's postmortem and test results, the six rounds before
go-live, and the fixes after it.*

*This page is part of [a framework you can use](../README.md).*

Next: [18 · Setup](18-setup.md).
