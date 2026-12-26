# One complete project: the off-site backup

*New here? This is one page of a framework for running your own machines with an AI assistant:
[what it is, and where to start](../../../README.md).*

**This is a project folder as this framework leaves it behind, filled in.** The templates in
[`skeleton/`](../../../skeleton/README.md) show the questions; these files show answers. The project is the one in
[B21 · An off-site backup to cold object storage](../B21-offsite-backup-to-cold-storage.md), which explains how the
backup works. Here you see how the work was run.

**In one paragraph:** a NAS (the home file server) holds a large media library. Its vendor's sync tool was supposed to
copy it to cloud storage, and said it had. A quarter of the library had never been sent. The project replaced that tool
with **rclone**, an open-source copying program, run by a small script of its own (**the wrapper**), and gave a second
machine (**the watcher**) the job of checking the result.

**Who and what:** *the owner* is the person. *The session* is the AI assistant at work. *The store* is the cloud
storage, and its *archive tier* is the cheapest kind, where a file takes hours to come back.

In your own repo the folder would be `docs/offsite-backup/`, and the registry would carry this row:

| Project | Status | Summary | Status file |
|---|---|---|---|
| offsite-backup | **stable** | The NAS's media library backed up nightly to an archive tier; new uploads checked by checksum, the older files still to be compared. | `docs/offsite-backup/STATUS.md` |

## Read them in this order

| File | Written | Answers |
|---|---|---|
| [`DESIGN.md`](DESIGN.md) | Drafted on day 1, agreed on day 2, before anything was built | What must this survive, and how would we know it stopped working? |
| [`TEST-RESULTS.md`](TEST-RESULTS.md) | Day 3, before the owner approved the switch-over; later rounds added | Which tests ran, and was each one seen to fail? |
| [`OWNER-STEPS.md`](OWNER-STEPS.md) | Before the first step the owner had to do; corrected as steps were done | What does the person do, click by click? |
| [`POSTMORTEM.md`](POSTMORTEM.md) | From day 1, a line whenever something happened | What was tried, what went wrong, what would have caught it sooner? |
| [`STATUS.md`](STATUS.md) | From the second week, when this framework first had status files | Where is it now, and what does a new session do first? |

## How they connect

- The design's rejected options (§3) are the postmortem's §2.
- The design's list of failures (§6) became the alerts. The main ones were proven by
  emails that arrived; two are covered only by tests of the code, and one planned check was never added.
- Three things the tests missed became new versions of the design (its revision log). Two of the lessons are now
  standing questions in the [design templates](../../../skeleton/design/RULES.md).
- `STATUS.md` is what a new session reads first. The design and the postmortem are for when it needs the reasons.

## What was changed for this page

Taken from a real project and shortened: the real design is about 700 lines. Machines are named by role, figures are
rounded, and dates are days or weeks since the project opened. The files are laid out as today's templates ask, and some
of the templates' smaller questions are left out. **Where a reason or a result was never written down, the file says
*not recorded*.** A likely reason made up afterwards is worse than a gap.

**Do you need this much?** This project touches storage and is hard to undo, so the design rules ask for the long
form. It also had 38 tests, because the owner asked for every edge case to be designed for and tested. A small,
reversible project uses the [short form](../../../skeleton/design/TEMPLATE-SHORT.md) and needs no separate page of
steps or results. Some changes are [too small to be a project](../../04-structure.md#too-small-to-be-a-project) at
all.