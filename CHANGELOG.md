# Changelog

What changed in this framework, newest first — so an adopter can tell what to re-check in their own
repo. One entry per published phase of work. (Started 2026-09-23; earlier history is in `git log`.)

## 2026-12-29 — which computer and which AI, and a place to say how it went

`README.md`: which systems have the most support, and which AI tools and subscriptions to use. New: an *I tried it* form in this
repo's issues. Only its first box is required.

## 2026-12-29 — the busy guard doesn't stop two runs that start together

`guide/14-automation.md`, *Serialising a pipeline without lock files*, and `C20`, text only: two runs that check at the same
instant both see *free*. **If you use the guard,** find out whether your scheduler can start two late runs together, and test
two runs started at once.

## 2026-12-28 — a one-way mirror: an accepted write is not a kept one

`guide/14-automation.md`, *A one-way mirror into another service*, text only: a target can answer *success* and drop the item.
Remember dropped items, and prove the empty form of a field for each kind. **If you built such a mirror,** check what it
does with a new item that the target drops.

## 2026-12-28 — the lock helper's test no longer fails by chance

`skeleton/sessions/tests/test_session_lock.py`: one planted fault put its names in a random order, so now and then it was the
right order and `--mutants` said that the fault had survived. `session-lock` itself hasn't changed. **If you copied the
test,** copy it again.

## 2026-12-27 — a form for feedback

`README.md`, *Found a mistake, or a problem?*: a form for anyone who tried the framework, or thought about it. It isn't public
and needs no GitHub account.

## 2026-12-27 — the lock helper is here: `session-lock`

`skeleton/sessions/` described a helper that stops two AI sessions from changing one machine at once, and left you to build
it. Now it is there, with a starter for the page it reads (`locks-README.md.template`) and its tests. **If you built your
own from the description,** nothing has to change; compare the refusals, and the test that each second lock needs a yes
from everyone who holds one. ⚠ Keep the locks in a private repo.

## 2026-12-27 — a one-way mirror: two more lessons

`guide/14-automation.md`, *A one-way mirror into another service*, text only: when the target overrules a value, look for
a way to mark it as set by hand; and put every time limit of a job side by side before you change one. **If you built
such a mirror,** write its time limits in one list.

## 2026-12-27 — issue tracking 0.1.0006: update steps that say which files to replace

`issue-tracking/README.md`, *Updating to a newer version*. The steps said to copy the newer files over the old ones, and
left it to the reader to see which of them the repo had changed. Now a few lines do it: a file that is exactly an earlier
version's is replaced, a missing one is added, and one the repo changed is left alone and named. No rule, label or form
changed. **If your repo uses the standard,** nothing in it needs this version; use the new steps from the next one on.

## 2026-12-27 — more decisions and mistakes, each with its own section

What happened, what was turned down and why, and what to do. Text only; no tool or template changed.

- `guide/04-structure.md`: *A copy recorded as identical* · *Drafts that stay drafts* ·
  *When somebody is waiting, build the small version first*.
- `guide/05-chezmoi.md`: *A file the app rewrites: four ways to handle it*.
- `guide/10-permissions.md`: *Anything that starts a machine in the real world*. **Compare your own deny list with it.**
- `guide/12-agents-skills.md`: *Someone else's skill: first ask who publishes it*.
- `guide/17-monitoring.md`: *A planned restart is not an outage*; and, under *Run every test every night*, where else the
  tests could have run.
- `E10`: *Updates itself is a claim*, and why a plain list wasn't enough. `E17`: *Test the script with names no
  real site will have*. `E19`: *A file outside every repo*.

## 2026-12-26 — updates that have waited too long

A weekly list of updates teaches its reader to skim it. `fleet-update-check` now remembers the day it first saw each one:

- **The digest opens with what is overdue:** a security fix after 7 days, a routine update after 30, a major version or a
  database after 60.
- **A new health check, `updates`,** turns red the day something becomes overdue, or when the digest has stopped.
- **A decision with a date takes an update off the list** until that date. Before, a declined update was listed every
  week all the same.
- `fleet-local-check` and `fleet-install-audit` exit 2 when their settings file is missing. It was 1, the same as *a check
  failed*, and the digest then reported an install conflict.

**If you copied the tools,** copy `fleet-update-check`, `fleet-local-check` and `fleet-install-audit` again. The clocks
start at the first weekly digest after that; then add the `updates` row from `local-checks.conf.template`. **Give every
hold in `fleet-update-decisions.conf` a date:** without one it no longer holds anything. A `self-updating` row needs none:
its updates now leave the lists too, and are shown under HELD.

## 2026-12-26 — four lessons from the week

- `guide/17-monitoring.md`: a drive that is slower than its neighbours, weeks before its first error; and replaying a
  new alarm on old records before you trust it.
- `guide/06-secrets.md`: what a helper has to get right to sign in to a website without the assistant seeing the
  password.
- `guide/12-agents-skills.md`: what the folder you use a copied skill in can make it run. **If you copied a skill that
  starts another program,** check it.
- `E17`: three records for a domain that never uses mail, and a check for each.

## 2026-12-26 — the scan for secrets reads the value too

With `--secrets`, a setting whose name ends in `_url`, `_command`, `_file` and the like was passed without a look at its
value, so a password inside a connection string (`DATABASE_URL="…;Password=…"`) or a command
(`login_command = "… --password=…"`) got through. Only the name is passed now. In a public repo's scan too, `password=…`
is now caught in the middle of a line, not only at its end.
**If you copied `scripts/grep-guard.sh` earlier today,** copy it again and run it once on your whole repo, with
`--secrets` in a private one.

## 2026-12-26 — useful on the first day

A new repo used to be rules and templates: right, but nothing to see. `bootstrap.sh` now also adds:

- **A scan for secrets, before every commit.** `scripts/grep-guard.sh` has a new mode, `--secrets`, for a private repo:
  it stops the usual kinds of key, token and password, and leaves your own addresses and names alone. bootstrap turns the
  hook on in that clone, unless it would stop your next commit or replace a hook of yours.
- **The health and update tools,** in `home/`, for chezmoi to install. The example rows are off; this computer's row and
  one check, a nearly full disk, are filled in. Nothing runs until you start it.
- **`fleet-backup`, new:** the folders you name in one dated archive, restored and compared file by file before it is
  kept.
- **Links that work.** Sixteen links in a new repo led nowhere.

`docs/onboarding/PLAN.md` has the steps, through to a file you have seen come back, and the setup prompt now hands over
to it instead of repeating it. bootstrap no longer stops in silence when nobody is there to answer, puts a repo it creates
into an empty folder that is there already (it ended up one level too deep, unseeded), and refuses to seed the framework
itself.

**The guard had blind spots, in a public repo too.** Copy the script again and run it on your whole repo:

- A **committed file that `.gitignore` also names** was skipped by the scan of the whole tree (not by the hook).
- A secret in **JSON or YAML** passed (`"api_key": "…"`, `password: …`), and so did lower-case names, PGP and age keys,
  logins inside an address, and the tokens of npm, GitLab, Tailscale, Stripe, Hugging Face and Telegram.
- A line with a **broken character** before the secret passed on macOS, and a file it **could not open** counted as clean.
- The other way round, a name like `disk-usage-report-every-week` no longer counts as an `sk-` key.

**If you already have a repo from this framework:**

1. **Update the framework (`git pull`), and run the new `bootstrap.sh` on your repo again:**
   ```sh
   ./bootstrap.sh --no-create-repo --dir <your clone> --repo-name <its name> --role <this computer's role> --git-user <you>
   ```
   It keeps every file you have, and adds again any of its files that you have deleted since. It adds the scan and its
   hook, says which secret files your `.gitignore` would let through, and lists what it kept, so you can compare. ⚠
   If chezmoi reads your repo's top folder, not `home/`, add `scripts/**` to its `.chezmoiignore` before the next
   apply, or that folder lands in your home folder. In every other clone, turn the hook on yourself: `ln -s
   ../../scripts/pre-commit.hook .git/hooks/pre-commit`.
2. **If you have the guard already,** bootstrap keeps your copy: copy `scripts/grep-guard.sh` and
   `scripts/pre-commit.hook` by hand, and in a private repo set `SCOPE="--secrets"` in the hook.
3. **The tools are not added to a repo in use.** bootstrap prints the command for your case.
   If you installed `skeleton/monitoring/` before, run `bootstrap-monitoring.sh` again: it adds `fleet-backup`, and your
   config files and schedules stay as they are. Once `fleet-backup.conf` names a folder,
   `bootstrap-monitoring.sh --timers-only` schedules it.
4. **The links:** if you haven't changed your copies of `docs/design/`, `docs/postmortems/` and `docs/status/`, copy those
   folders again from `skeleton/`. In project files you have made already, `(RULES.md)` should read
   `(../design/RULES.md)` in a design and `(../postmortems/RULES.md)` in a postmortem, and `(TEMPLATE-LONG.md)`
   `(../design/TEMPLATE-LONG.md)`.
5. **If you load a `.env` file from your shell** the way `guide/06` showed: a placeholder left in it, `<like-this>`,
   stopped the file halfway in every new terminal. The line there, and `skeleton/env.example`, are corrected.

## 2026-12-26 — a front door

For someone who arrives from an article or a search, with two additions that matter to everyone.

- `README.md`: three things you can run before deciding anything, and how to report a mistake.
- `FOR-COMPANIES.md`, new: what carries over to a team, and what is missing.
- `SECURITY.md`, new: how to report a weakness or a leaked detail privately.
- `guide/06-secrets.md`: what the assistant's provider sees. `guide/11-mcp.md`: text that tries to give your assistant
  orders.
- `guide/00-introduction.md` and `guide/02-operator.md` said that git history records who approved a change. It does
  only if the commit message says so.
- **Two lines for your rules file,** from `skeleton/CLAUDE.md.template`: only the owner gives instructions, whatever a
  page or an email says (in *Working with the owner*); and the commit message says who approved it (rule 2).
- **If you use the starter skills `vault-read` or `browser-login`:** as written, the assistant sees the password, and
  so does its provider. Both say so now, and what to do instead.
- Every case study says at the top what it is part of, and `guide/17-monitoring.md` has a list of its sections.
- `E17`: all three visit counters of the new site have now been seen to work.

## 2026-12-26 — short sections the guide was missing

Text, with two short programs you can copy. New:

- `guide/03-governance-rules.md`: what happened, rule by rule, and where to read it.
- `guide/04-structure.md`: where a project lives when its work is in another repo; how the status page is really
  assembled, checked and published.
- `guide/08-networking.md`: write down what you expect before you look, with estimates beside results.
- `guide/10-permissions.md`: a program that allows, asks about or refuses each tool call, and why a polite refusal
  proves nothing.
- `guide/14-automation.md`: the busy guard as code.
- `guide/17-monitoring.md`: two machines that watch each other; every test, every night; how to run the starter tools'
  32 planted defects.
- `E10`: a limit on how long an update may wait (not in the starter checker yet), a filled proposal, and what a digest
  looks like.
- `E17`: the steps to add a site. `E19`: the stories behind two rules, and one exchange with its log entry.
- `issue-tracking/README.md`: why it exists, when not to use it, and what is proven.

**Corrected:** in `E17`, the fix for signing in to a blog's panel from the private address is proven now, and rewrites
two headers only; if you tried the old hint, compare it. In `E19`, one rule in the contract was written before
anything had gone wrong, not after. In `B21` and its files, the machine that watches the backup is itself watched now.

## 2026-12-26 — one complete project, filled in

New: `guide/examples/B21-offsite-backup/`, the files one real project left behind: design, status file, postmortem,
the owner's step-by-step list and test results, with the registry row and a page on how they connect. Until now the
framework had only blank templates and stories about projects. The project is the off-site backup of `B21`, shortened,
with roles for names and days for dates. It keeps the mistakes, among them a guard that was designed, never built, and
not missed for eleven weeks, and it says *not recorded* where a reason was never written down. Three corrections in
`B21`: the backup has come through a system update and restart of the NAS; two alerts were never proven by an email;
and the one-time comparison of every file by checksum is still to come. In `guide/17d-case-six-test-rounds.md`, the
fast tests ran on another machine, not on a laptop. Nothing to re-check in your own repo; compare your first project's
files with these.

## 2026-12-25 — the rules: principle 19, a reason for each, and the habits a new repo was missing

`guide/03-governance-rules.md`, both rules templates and their check. A new repo's operator never saw the working
habits of chapter 02, because the rules file it gets left them out. It now has them. **New principle 19, *Ask so the
owner can answer*:** silence is not a yes; one decision at a time, with a recommendation; every request stands on its
own.

**If you already have a rules file from this framework,** in this order:

1. **Move your own rules, 19 and up, under a new heading `### Your own rules`,** and number them from 50. Without the
   heading, a Markdown viewer renumbers them. Add the old number to each ("was rule 19 until" and the day you do
   this), since older commits still use it, and change every place that cites it.
2. **Copy rule 19** from `skeleton/CLAUDE.md.template` (or `AGENTS.md.template`), above that heading.
3. **Change the sentence that introduces the rules:** the framework's are now 1–19, and yours start at 50, so a later
   principle can't collide with one of yours. Copy the lines after it too: they say who *the owner* and *the operator*
   are.
4. **Copy the template's section *Working with the owner*,** eight habits.
5. **Copy rules 5, 11 and 15 again, or change yours to match.** Rule 5: only steps that follow from a commit are
   approved with it. Rule 11: every update you hold back gets a revisit date, except for a self-updating app; give the
   holds you have a date. Rule 15: what is too small to be a project (`guide/04-structure.md` has more).
6. **Optional:** the one-line reason under each rule, the table of rules that need something in place first, and the
   line that says where `guide/` and `skeleton/` paths are found.

`scripts/check-rules-templates.py` now also checks the order of the rules, the introduction's numbers, the two
headings, and that every principle in the full template has a reason.

## 2026-12-25 — statements that were wrong, out of date, or disagreed with each other

Text only: the guide was checked against the source fleet's records and against itself. **Nothing is required.** Worth
doing if it applies to you:

- **Rules file:** rule 2 now says one approval may cover a whole landing, from staging to a push without force, when
  the request says so. Rule 9 puts deferrals in the project's `STATUS.md`. Copy the two sentences from
  `skeleton/CLAUDE.md.template` or `skeleton/AGENTS.md.template` if you want them.
- **No status files yet:** every project gets three documents, not two. Follow `skeleton/status/README.md`.
- **Config applied on a schedule:** approving a commit is then approving its apply, so the request names the machines
  it reaches, and the job takes the backup (`guide/05-chezmoi.md`).
- **Work tracked in GitHub issues as well:** the queue and its status live in the issues, the rest in `STATUS.md`
  (`guide/04-structure.md`).
- **Self-updating apps in your list of decisions:** no revisit date, but read each one's running version in every
  update pass.

**Corrected facts.** In `guide/17a-case-monitoring-the-proxy.md`, the disk had been running slow for about three
weeks, not failing for three; the failures anyone could see ran for about a day and a half.
`guide/03a-case-four-wrong-causes.md` said they followed weeks of silence; its record covers only the days before. In
`guide/17-monitoring.md`, the failing conversion job ran at least 19 hours, not weeks. **Brought up to date:** the
lock helper and the status file are in daily use; up to seven sessions have worked in one repo at once, still without
a formal pilot; `guide/19-sharing.md` says what one maintainer has changed so far. **Made to agree:** the dashboard is
one page whose data is split into one file per project once several sessions write it, and it shows what was last
recorded, never live health; a wider GitHub token means the operator can do more once you approve, not without asking.

## 2026-12-25 — setup: four faults that stopped or misled a new user

`bootstrap.sh`, the setup prompt in `GETTING-STARTED.md`, both ignore templates, the onboarding plan and
`guide/18-setup.md`. Setting up a new repo as written had four faults, found by having an outsider do it. The setup
prompt never said where this framework is; it now fetches it and runs `bootstrap.sh`. chezmoi would have copied the
repo's own documents into the home folder; a `.chezmoiroot` file now makes `home/` the only folder it reads.
`chezmoiignore.template` stopped chezmoi with an error until a role was set, because a `#` does not stop it from
running a template line. And `bootstrap.sh` left no ignore list for secrets, while `gitignore.template` missed sign-in
files such as `.netrc`, SSH keys with other names, and the names chezmoi gives all of these; its example of allowing a
file did nothing, because git reads a comment after a pattern as part of it. **If you set up your repo before this:**
add the lines of the new `skeleton/gitignore.template` to your `.gitignore`, keeping your own; run `git ls-files -ci
--exclude-from=<this framework>/skeleton/gitignore.template` in your repo's top folder, which lists files already
committed that it would block, and open each one; and look in your home folder for a stray `CLAUDE.md`, `PROJECTS.md`,
`PLAYBOOK.md` or `docs/`. **Don't add `.chezmoiroot` to a repo chezmoi already uses** without reading
`guide/05a-case-silent-config-migration.md` first.

## 2026-12-25 — a one-way mirror: check first that the service allows it

`guide/14-automation.md`, *A one-way mirror into another service*, text only: one line before anything is built.
**If you automate a service through your own account:** read its terms and developer pages for what they allow.

## 2026-12-25 — four out-of-date statements corrected

Text only. The README names the current version of the issue-tracking folder (0.1.0005). `AGENTS.md` counts the case
studies and examples there are now. `guide/02-operator.md` and `skeleton/README.md` say what chapter 16 says about
several sessions in one repo: in use, its formal pilot not yet run. The setup prompt in `GETTING-STARTED.md` lists
Node.js as recommended, as the requirements table does, not as required. Nothing to re-check in your own repo.

## 2026-12-25 — content generation: no named example pipeline

`guide/15-content-generation.md`, *The field*, text only. The link to one example of a grounded generation pipeline is
gone; what to ask of any such tool is unchanged. The remaining entry now says that looking sources up does not by
itself make a tool stop when it finds none. Nothing to re-check in your own repo.

## 2026-12-25 — monitoring: a planted defect that went empty later

`guide/17-monitoring.md`, *Prove each test*, text only: a sixth trap. A safety net added later can stop a planted
defect before it reaches the check it was planted for, while the test still fails as expected, for another reason. And
in `guide/examples/E17-public-websites.md` § 4, the form check here no longer tries again after a test message has
reached production. **If you have added a safety net since you planted your defects:** look again at which check
catches each one, and why.

## 2026-12-25 — public websites: taking a feature off a live site

`guide/examples/E17-public-websites.md` (§ 4 and § 7) and `guide/17-monitoring.md`, *Prove the alert path*, text only.
To remove a page with its own form and API: stop the checks that look for it, publish the site without it, close what
the page used, then watch that it stays closed. Settings saved early can take effect at any restart, which may come
before the publish; a Compose file's wait until the container is recreated. Check the answer's words: a closed form
and an open one sent empty can give the same status. Try a failed form once more before it counts, unless a test
message reached production. And proving one alert can set off another check that watches the monitor: wait for that
check's run to end, and look in the inbox afterwards. **If a check of yours sends an empty form and looks only at the
status:** add the words that only the open form gives.

## 2026-12-25 — repo index: building it through an AI CLI

`skeleton/repo-index/README.md`, text only. Check which commit the index says it was built from, not the last step's
exit code: an extraction that refused to save, followed by a clustering step that succeeded, left an old index looking
new, so run the clustering step only if the extraction succeeded; and build from a checkout nothing moves meanwhile.
Before forcing past a shrink guard, check that the files it calls smaller really lost content: in one refresh the
batches were most likely too large for a full reading, and smaller ones passed. When the semantic pass runs through an
AI CLI, each call loads the folder's MCP servers, it may run one batch at a time, and some files are not read at all
(graphify skips `.template` and `.tmpl`). **If you build an index through an AI CLI in a repo with MCP servers:**
start the CLI without them, and check how many files the tool could not classify.

## 2026-12-25 — MCP: where a server's key is missing, send nothing

`guide/11-mcp.md`, text only. An MCP server whose key comes from an environment variable still connects where that
variable is unset, including in an assistant run started by a script or a tool, and each start is a failed sign-in; a
service that blocks an address after repeated failures then blocks every program at that address. Have a remote
server's key fetched by a helper that sends nothing without it (Claude Code: `headersHelper`, printing `{}` when there
is no key, with the old fixed header removed), and start the assistant without MCP servers for work that needs none
(`--strict-mcp-config`). **If a committed MCP server reads its key from the environment:** check what it sends where
the key is not set.

## 2026-12-25 — nightly backup: a transfer check is not a dump check

`guide/examples/B4-nightly-backup-daemon.md`, text only. A dump streamed into `gzip | ssh` ends with ssh's exit
status, so a dump that fails halfway leaves a short, valid file that `gzip -t` passes: check the dump's own closing
line on the target, and set `pipefail` where the shell has it; the script sketch says so too. A health-check row that
reads the job's log, with an age check for a job that did not run at all. And a settings file kept only in a
container's volume, which the backup leaves out: back it up with its secrets emptied and checked, refusing unless every
known secret was found. **If your backup streams a dump through a pipe:** check its closing line, and test that on a
dump that fails.

## 2026-12-22 — monitoring: a planted defect caught on some runs only

`guide/17-monitoring.md`, *Prove each test*, text only: a fifth trap. A suite of planted defects that passed on one
run failed two runs out of three, each time at a different defect's check. One cause was in the test: a value made
from `id()`, which Python reuses once an object is freed, compared at a single moment; the other is unknown. Run a
suite of planted defects several times before trusting it. **If your tests tell runs or objects apart by `id()`, or a
suite of planted defects was trusted on one run:** use your own counter, and run it a few more times.

## 2026-12-22 — macOS: a scheduled job may open only 256 files

`platforms/macos.md`, text only. launchd gives a job a soft limit of 256 open files, and a shell started by a program
that raises its own limit, such as Node, inherits far more, so a job that passes in such a shell can fail under
launchd with *Too many open files*. How to meet the limit in a shell (`ulimit -Sn 256`) and raise it
(`SoftResourceLimits` → `NumberOfFiles`), and the Verifying line. **If you run a heavy job under launchd:** check
`ulimit -n` where you tested it, and run it once at `ulimit -Sn 256`.

## 2026-12-22 — public websites: the hourly browser test of the forms is built

`guide/examples/E17-public-websites.md` (its opening status and § 4) and its catalog line in
`guide/20-example-projects.md`, text only. The scheduled real-browser test of the sites' forms, until now marked
*designed, not yet built*, is built: its alert was proven on a broken copy of a page, and over its first three days
every hourly run happened, with no false alarm. The catalog line now says the example has parts its status line
names. Three lessons with it. In production, let the check's browser only read the public site, not just stop the
form's known address, which misses a form moved to a new address. Set the time limits of the check's own test suite
for its busiest run. To test that forms take turns, check the order of events, not their times, and run any test
that compares times once with every step slowed down. **If you built the production check:** make its browser
refuse every request that is not a plain read, not only the form's address, and test it with a moved form.

## 2026-12-21 — fleet-local-check: the health email lists its failures first

`skeleton/monitoring/fleet-local-check`. The combined email opens with a count line, then `FAILING` (new ones first,
marked), then `RECOVERED THIS RUN` and `COULD NOT BE CHECKED, NOT FAILING BEFORE`, and then `ALL CHECKS`, every check
in config order, as before. A check that could not answer this run but was failing when last seen stays under
`FAILING`, so the body's count always agrees with the subject's. Subjects and the solo emails are unchanged. Five new
tests and one rewritten; four new planted defects in `--mutants`, each caught. The local-check tests now run the copy
`--mutants` points them at, as the backup tests already did.

**If you copied the tool,** take the new version: its config and state files are unchanged. A mail filter that matched
the old body needs the new section names: the old first line (*Local health checks on <host>:*) now has counts after
the colon, and the closing lines *Changed this run*, *New this run, failing from its first check* and *Could not be
determined this run* are gone.

## 2026-12-21 — public websites: adding a form must not touch the others

`guide/examples/E17-public-websites.md` § 7, text only: one form program for any number of forms. Each form is one
description, and the shared parts are written once; the shared tests are generated from the descriptions; the program
checks every description when it starts and refuses to run with one that cannot work; the visitor chooses the form, so
a form never sends mail to an address the visitor supplies and never changes the limits; and an email check catches
every error the mail library can raise for an address. The section's status line says what has not been seen in use;
the example's opening status names it too.

## 2026-12-20 — issue tracking 0.1.0005: a priority on every open issue

`issue-tracking/` is now version 0.1.0005. The milestone already says when an issue ships; the new `priority:` labels
say how much that release needs it, and so what happens if it is not ready when the release is due:
- **`priority: P0`** — required: the release waits for it.
- **`priority: P1`** — wanted: it moves to the next release.
- **`priority: P2`** — can wait: it moves to `Later`.

Every open issue has exactly one, except periodic ones. The owner changes them at any time; a session gives an issue
its first one only when it is obvious, and otherwise asks. Sessions take ready P0 issues first. The rules are in section
4 of `.github/ISSUES.md`, with small changes in its sections 1, 3, 6 and 11; every other file copied into a repo
changes only its version number.

**If your repo uses an earlier version,** follow *Updating to a newer version* in `issue-tracking/README.md`. Its
0.1.0005 point lists the open issues to prioritise with the owner. A repo not yet updated keeps working as before.

## 2026-12-20 — design templates 1.11: what does the other system change or work out by itself?

`skeleton/design/TEMPLATE-SHORT.md`, `TEMPLATE-LONG.md` and `RULES.md`; text only. One new question in the
constraints section, the same words in both forms:
- *"For every value this work writes into another system: what does that system, or the source, change or work out
  by itself, and when? How would we see it go wrong? Matching text does not prove a correct result."*

It comes from two failures of one program that copies a service into another; the rules they led to are in
[14 · Automation](guide/14-automation.md), *A one-way mirror into another service*.

**If you copied the templates,** first take any versions you missed (the revision log in `skeleton/design/RULES.md`
lists them). Then add the question to the constraints section, just before the one about an outside service's terms,
copy the 1.11 row into your `RULES.md`, and set `template-version` to 1.11. Documents already written keep the version
they were written against; re-check any open design that writes into another system.

## 2026-12-20 — a one-way mirror: four more lessons

Text only (`guide/14-automation.md`, *A one-way mirror into another service*); no tool changed.
- **Skip the one difference that did not stick, never the whole item.** This corrects the guard's own bullet,
  which said the item stays on the skipped list: later edits to it are then held back as well.
- **Compare what the target works out for itself**, such as a map position from an address: "in sync" can hide
  a wrong place.
- **Leave live values to each side**: mirror the planned value, not a live estimate.
- **Write down what the pilot did not cover.**
- **The closing status note** now says which of these are proven on the real target and which only in tests.

**Re-check your own mirrors:** what does yours skip after a change that did not stick, and for how long? Does it
check where the target placed an address?

## 2026-12-20 — public websites: four ways to pass every check and still be wrong (E17)

Text only (`guide/examples/E17-public-websites.md`); no tool changed.
- **§4:** a "keep for a year" rule that matches only the path also marks the 404 for a missing file, and the CDN
  stores it. Make the rule require that the file exists.
- **§4:** your private network's name can be in the source of your public pages. Search the built output before
  each publish.
- **§4:** a form that mails the account it signs in with: accepted, logged as sent and, with
  Gmail in one test, not in the inbox.
- **§5:** a limit per visitor that trusts the first `X-Forwarded-For` entry counts an address the visitor
  writes. Corrected with it: the spam example said its load came from many addresses, which its log never
  showed.

**Re-check your own sites:** ask for a new made-up file name under your hashed assets (the 404 must not say a
year); search your public pages for your private network's name; check that your form delivers to a different
account from the one it sends from; and see which address your visitor limit counts.

## 2026-12-20 — issue tracking 0.1.0004: the monthly review covers everything no earlier review did

`issue-tracking/` is now version 0.1.0004. The monthly review's issue opens at the start of a month and asked
for "this month's" postmortems: worked on that day, it would find none, and the month just ended would never be
read. It now covers every postmortem, and every `regression` issue, open or closed, that no earlier review's
closing comment lists, and lists its own; with none, it says so and closes. The change is the review's line in
`.github/periodic-tasks.txt` and its point in section 9 of the rules (`.github/ISSUES.md`); every other file
copied into a repo changes only its version number. The task keeps its name, so updating opens no second issue
for the month.

**Re-check your own repo:** follow the setup folder's "Updating to a newer version", from any earlier version.
If you have a scheduled task of your own that reads "this week's" or "this month's" records, check which day it
runs: at the start of a period there is nothing in it yet.

## 2026-12-19 — a crashed container engine, started again with nobody there

`guide/09-runtimes.md`: a first answer to the chapter's open question (its ⛏ TODO): the rules for a
small job that starts a crashed engine again, leaves a stop on purpose alone, and gives up after a second
crash within the hour; and what is not proven yet. `skeleton/sessions/STARTING.md`, part E: after a restart, give such a job
its few minutes before starting the engine by hand.

**Re-check your own repo:** if a machine runs your containers with nobody there, ask what would start its
engine again at 3 am. If you have a job that does, check that it leaves a stop on purpose alone, and that
something notices when the job itself stops running.

## 2026-12-19 — four lessons from running it

- `skeleton/monitoring/gatus-config.yaml.template`: the sample alert for an app corrected. It said how to
  start a stopped container, and not that a sidecar sharing its network must be restarted too; until it is,
  the app stays unreachable at its published address. `skeleton/monitoring/README.md`,
  `guide/examples/E13-fleet-metrics-stack.md` and `E16-fleet-health-and-alerting.md` now cover a stop and a
  start as well as a restart. The README shows how to tell whether a sidecar shares the app's network, and no
  longer says to recreate one when a restart is enough; `fleet-container-check`'s printed advice now says
  *replaced*, not *restarts*.
- `guide/examples/E17-public-websites.md`: a CDN can add a script to your pages after they leave your server,
  and the script can set a cookie before the visitor has agreed to any. How to see it and how to stop it.
- `guide/examples/E10-fleet-update-pass.md`: read the full version on both sides before calling an
  update a security fix.
- `skeleton/sessions/README.md`, §2: if you commit only part of a file, how to stage it, and why to run the
  checks on a clone of the commit.

**Re-check your own repo:** look in your alert texts for a start command for any app whose sidecar shares
its network, and add the sidecar's restart. If your site is behind a CDN, compare its public home page with
your own copy, and look at its cookies in a fresh browser profile.

## 2026-12-18 — after a restart, check the services first

From the source fleet's second restart run from a record: every session came back, and the container engine had
crashed.
- `skeleton/sessions/STARTING.md`, part E. **After the restart,** check that your services are up before any
  session's step, and read which alerts stay open once the machine itself is back; after an OS update, read back the
  settings you chose; check each session's name; and set again only the scheduled checks that are missing, since a
  resumed terminal session gets most of its own back, and a task set to message a session that has ended stays
  switched on. **Before it,** leave out sessions on your other machines, and ask each session for its scheduled
  checks and its conversation ID: the record's resume lines now use the ID, because a generated title can change.
- `guide/09-runtimes.md`: an open container app is not a running engine, and a restart policy cannot start one. A
  pointer in `guide/examples/C7-container-runtime-stack.md`.
- `platforms/macos.md`, Time Machine: how to tell whether today's backup is there, and why `totalBytes` in `tmutil
  status` is not the amount left to copy.
- `guide/16-multinode.md`: what the second restart showed.

**Re-check your own repo:** put a check of your services before any session's step in your own restart steps; if you
keep a restart record, change its resume lines to conversation IDs and add the scheduled checks; look at your
scheduled tasks for one that still messages an ended session; and stop reading `totalBytes` as a backup's size in
any script.

## 2026-12-18 — sessions: archiving may leave the working copy behind

`skeleton/sessions/STARTING.md`: corrected. It said archiving a server session in the app removes its working
copy. In the source fleet it did the first time; another time the session's process stopped and its working
copy and branch were still there two minutes later. It now says to land first, archive, then check with
`git worktree list` and `git branch --list`, and to remove a leftover only after the checks the same paragraph
already gives (nothing unlanded, nothing uncommitted, ignored files looked at).

**Re-check your own repo:** run `git worktree list` and `git branch --list` in each repo whose server sessions
you have archived; a working copy or branch left for a session that no longer exists was left behind.

## 2026-12-17 — index ignore file: a `!` may bring back what git ignores

`skeleton/repo-index/indexignore.template`, and this repo's own `.graphifyignore`: corrected. Both said a `!`
in the index's ignore file can never bring back something `.gitignore` excluded, and told readers to check
with `git check-ignore`. That depends on the tool and its version. Tested on a throwaway repo with graphify
0.9.129's own file scan, it does bring it back, with three limits: a file inside a directory `.gitignore`
excludes comes back only after a `!` for the directory, and that `!` brings back everything in it that no
other line excludes; a `.gitignore` in a deeper directory still wins over the root's `!` (a `.graphifyignore`
in that directory works); and a `!` does not undo the tool's built-in skips. `git check-ignore` answers only
for git; check a `!` line against the indexer: in the list of files it would read, before a build if it can,
and in its record of the files it read after one (graphify keeps that in `graphify-out/manifest.json`). Never
write a `!` for anything secret: where the tool honours it, a `!` is never inert. The keep-some-of-a-directory
example says when it needs the extra line, the generated-code note prefers a targeted `!` to the switch that
reads every git-ignored file, and `guide/13-repo-comprehension.md` adds this to the questions to answer from
your indexer's docs, and says to test the answers, since the docs may be wrong. This is also what lets issue
tracking's setup step 4 (`!.issues/`) work.

**Re-check your own repo:** list the `!` lines in your index's ignore files (`grep -n '^!' .graphifyignore`,
and any `.graphifyignore` in a subfolder). For each path git also ignores (`git check-ignore -v <path>`), look
at what your indexer reads under it: a `!` for a directory may have brought in every file there, a secret
included. If you turned on your indexer's switch for reading git-ignored files, consider a targeted `!` line
instead.

## 2026-12-17 — issue tracking 0.1.0003: graphify reads every issue, and a session checks it

`issue-tracking/` is now version 0.1.0003, which only adds:
- **Setup step 4** gains two lines for `.graphifyignore`, `!.issues/open/*` and `!.issues/closed/*`: a folder
  brought back by `!.issues/` still loses any issue that another line matches, such as a pattern for archived
  files. Its text now says why the `!` line names the folder itself.
- **Section 13 of the rules** (`.github/ISSUES.md`): if the repo uses graphify, after each graph build a session
  checks that the graph holds the issues (`0` it does, `1` it doesn't, `2` no graph yet) and, when it doesn't,
  tells the user, with the likely causes.

Tested with graphify 0.9.129's own file scan: with the new lines every issue was read and the copy tool's own
files were not. A real graph build containing issues has not been tested. A repo on 0.1.0001 or 0.1.0002 can go
straight to 0.1.0003: follow the setup folder's "Updating to a newer version".

## 2026-12-17 — issue tracking 0.1.0002: a read-only local copy of the issues

`issue-tracking/` is now version 0.1.0002. Each checkout keeps a read-only copy of the repo's issues in
`.issues/`, made by the third-party tool `gh-issue-sync` 0.3.0, so tools can search the issues and connect
them with each other and with the code:
- **Setup step 4** (`README.md`): lines that keep the copy out of git, let graphify index it if the repo
  uses graphify (tested with 0.9.129), and build it. Running them again changes nothing.
- **The step 3 paragraph** gains one sentence: refresh the copy at the start of every session.
- **Section 13 of the rules** (`.github/ISSUES.md`): how to refresh, search and never change the copy, and
  what to tell the user when the refresh fails. Issues still change only as section 11 says.

Every version only adds: a repo still on 0.1.0001 keeps working as it was. To update, follow the setup
folder's "Updating to a newer version".

## 2026-12-17 — alerts that say what to do

- `guide/17-monitoring.md`, "Alerts a human will actually read": an alert can fire on time and still
  leave its reader stuck. Each check gets a short description: what is down, who is affected, the likely
  cause, a command that looks before one that acts, and whom to ask. Prove it by inducing that check's
  own failure and reading the mail as its reader, with the commands actually run then, not a dry run;
  only a real outage shows whether the cause named is the usual one.
- `skeleton/monitoring/gatus-config.yaml.template`: two endpoints carry a `description:` to show the shape,
  which the relay already mails on its own line. Gatus inserts it unescaped, so keep double quotes and
  backslashes out of it, or the relay mails the raw payload instead. Corrected: its note that Gatus fills
  every placeholder raw — Gatus now escapes the double quotes in `[RESULT_ERRORS]`, though not newlines.
  Learned from an alert that fired as designed and said nothing about what to do.

## 2026-12-17 — issue tracking: its version is 0.1.0001, not v1.0

Labels only: every "v1.0" in `issue-tracking/` now reads "version 0.1.0001" — the first lines of its
files, the setup doc and the rules — and this changelog and the README say the same. Nothing else
changed; a copy taken earlier works the same, and its labels can be corrected the same way. The example
release "1.0" in its setup steps is a repo's own release, not the standard's version, and stays.

## 2026-12-17 — search engines: notify and check on production publishes only (E18)

`guide/examples/E18-search-and-answer-engines.md` §5 and §6: a publish to a staging copy must not ping
IndexNow, because the ping names production's addresses and nothing at them has changed; and it must not
run the served check, which would inspect production, not the copy just published, so its result says
nothing about the change. A staging publish skips both and says so, decided by the publish's target, not
by whether the site has a public domain; a production publish is the test's control, which must reach
both. Learned from a platform whose staging publishes did both.

## 2026-12-17 — issue tracking in GitHub Issues: a setup folder (version 0.1.0001)

New: `issue-tracking/`. One way to track work in GitHub Issues, the same in every repo that uses it:
- **The rules** (`.github/ISSUES.md`): one type and one status label per issue, every open issue in a release,
  designs kept as files in the repo and linked, a claim before anyone works on an issue, at most three
  reviews before the owner decides, a postmortem for every regression, nothing secret or personal in an issue.
- **Four issue forms** (task, bug, decision, manual test), the labels, a postmortem template, and a daily job
  that opens each periodic task once per period — a monthly review of postmortems and regressions comes with
  it.
- **A three-step setup doc** for a repo's own AI session: copy the `.github/` files without overwriting the
  repo's own, create the labels and milestones with `gh`, and point the repo's rules file at the standard.

**Tested so far:** the forms and the job parse as YAML; run against a stand-in for `gh`, the job opens each due
issue once, opens nothing on a second run, and fails on a malformed task line; the label commands and the copy
step were run the same way, on repos with and without their own `.github/`. **Not yet run on a real GitHub
repo** — the first real setup is the next step.

## 2026-12-17 — the same claims in other words are checked too (verification rule)

`guide/03-governance-rules.md` (trigger (b)) and rule 18 of `skeleton/CLAUDE.md.template` and
`skeleton/AGENTS.md.template`; text only.
- The rule that five phrases are verified before they are written now also covers **any of those claims
  in other words** — *"the last copy"*, *"the only place X remains"*, *"X is nowhere else"* (for a copy,
  check with a command that lists every copy). The trigger is the shape — a claim about the whole system
  from a local look — not the wording. A backup called the last place some settings remained, as a reason
  to delete it, turned out not to be: the claim passed because it was not worded *"X doesn't exist"*.

**Re-check your own rules file** if it lists these phrases word for word.

## 2026-12-16 — design templates 1.10: its two additions worded more plainly

`skeleton/design/TEMPLATE-SHORT.md`, `TEMPLATE-LONG.md` and `RULES.md`; text only, no version change.
- **Testing:** *"And if a defect is planted by editing the code's text, show once that when that text is gone,
  the run says so instead of counting it as caught"* — it now says how the defect is planted, and is bold like
  the sentences around it.
- **Privilege:** *"who or what else"* (a program or an account can change what a check relies on, not only a
  person) and *"in the time between the check and the use"*.

**If you copied 1.10 already,** take these two sentences again.

## 2026-12-16 — who else can change what a security check relies on (design templates 1.10)

`skeleton/design/TEMPLATE-SHORT.md`, `TEMPLATE-LONG.md` and `RULES.md`; text only. A question and a sentence,
from a postmortem's §6, the same words in both forms except where noted:
- **Privilege**, after the more-rights question: when a security switch, allow list, credential or path check
  is added or moved, who else can write or change what it relies on — including between the check and the use
  — and what stops them? The short form asks it even if nothing else in that section applies. (A trust
  setting first moved into a folder an AI session could write without asking; a check approved a file path
  that another user could change before the tool wrote to it. Security reviews found both; the design asked
  neither.)
- **Testing**, inside *prove each test can fail*: show once that a planted defect which no longer matches the
  code is reported, not counted as caught. (The helper that plants a defect by editing the code reported "this
  text is no longer in the code" with the same error a caught defect raises, so a stale defect counted as caught.)

**Re-check your open designs** that add or move a security check, and any test that plants defects by
editing the code it tests.

## 2026-12-16 — a publish stopped midway leaves the old pages live (websites starter)

`skeleton/websites/deploy-site.sh`, its tests and README.
- **Changed regular files are held back and switched over together**: each waits in a hidden `.~tmp~`
  folder (one per folder with changes) until the copy ends, then all are renamed into place, and files the
  build dropped go only after that. A publish stopped midway used to leave old pages beside new ones; now
  the old pages stay live. Closer to atomic, not atomic: symlinks and new folders still change at once, a
  stop during the final renames leaves a mix, and a copy that fails on some files still switches the
  others over.
- **A stopped copy's holding folders go with the next publish.** rsync 3 protects them from deletion, and
  keeps one inside the served folder once its files are no longer in the build; the copy now marks them
  deletable, and a dry run shows them going. ⚠ Until then their files can be fetched, unless your web
  server hides dot-folders.
- **Two new tests**, run against each rsync found: a real copy stopped after its first file, and a
  leftover holding folder. Removing any one of the three flags fails one of them (the holding-folder test
  under rsync 3; macOS's openrsync removes the folder regardless).

**Re-check your own publish step** if it mirrors with `rsync --delete` straight into the folder your web
server serves: add `--delay-updates --delete-after --filter='R .~tmp~/'` (rsync's manual pairs that filter
with `--delete-after`).

## 2026-12-16 — the lock check before landing is its own step

`skeleton/sessions/README.md` (§2, §4, §5) and `guide/16-multinode.md`; text only.
- **A commit your config manager will apply to machines** still waits while another session holds a
  lock on them, but the commit's lock check is now **a step of its own, read before anything is staged**,
  and read again after a refused push — never chained into the command that commits and pushes, where a
  held lock is printed and the push goes ahead anyway. The source fleet's records show one commit landed
  that way.
- **New: landing under a held lock** when each holder, or the operator, confirms that nothing the apply
  will write, restart or run touches the held change — like the permission a second lock needs, but
  recorded in the commit message (the lock, who agreed, when), and the holder told when it lands.

**Re-check your own landing steps** if a lock check and a push share one command line.

## 2026-12-16 — a one-way mirror: three more lessons, and its status corrected

Text only (`guide/14-automation.md`, *A one-way mirror into another service*); no tool changed.
- **Check for undocumented fields again after the first write of each kind**: run before it, the check
  sees nothing of that kind.
- **Read the actual data a step is planned around when it is first counted**: a count says how many, not
  what they are.
- **A file's temporary download address is a credential; a saved link is content**: never copy the
  address; copy a file only as a file, or not at all, and a saved web link as text. A source that cannot
  list its documents is unknown, not empty.
- **The closing status note**: the mirror now also copies the source's saved web links, proven on a test
  record and in a first real run. The delete hold's mail, said to be proven by tests only, has since been
  delivered once through the real mail path as a marked test copy, as have three newer alert mails (the
  first file, unreadable documents, a run that needs its owner); what sends each on a real event is still
  proven by tests only.

**Re-check your own mirrors** if one copies anything the source serves from a temporary address.

## 2026-12-16 — one pin per image (container check)

- **`skeleton/monitoring/README.md`, *Intentional pins*:** the container check reads each image once, from the
  first service that uses it. A `# pin:` copied onto a second service with the same image is ignored while the
  two match, and once they diverge it silently holds the service left behind. Keep one pin and point the other
  copies at it with a plain comment. No code changed; a new test pins the behaviour down.

**Re-check your own compose files** for a `# pin:` repeated on services that share an image.

## 2026-12-16 — was each fact observed where the work will run? (design templates 1.9)

- **Design templates 1.9**, both forms: one sentence after the vendor-predictions question in the constraints
  section — *was each fact observed where the work will run: on that machine, with the program, launcher and
  settings the job really uses? Output from your own terminal is not evidence of what a scheduled job sees.* From a
  health check whose design relied on a lookup run in a terminal; run by the scheduler, the same command answered
  differently.

**Re-check your own designs** if a fact they rest on was observed only from your own shell.

## 2026-12-14 — watching a backup: its own verdict, and a comparison from outside

- **New check rows in `fleet-local-check`:** `backup` reads a backup's own status file (local or `host:path`)
  and passes a finished run only if it says `ok` **with its proof**: both listings matched, every upload
  verified, and finished within the limit. A run still going passes only while its progress moves; a time in
  the future fails, since it would pass every freshness test for ever. The status file's contract is in the
  monitoring README, since the skeleton has no backup tool of its own. `backup-compare` reads the result of
  the new tool below, and fails when that result is too old.
- **New tool `backup-compare`:** a weekly comparison of a backup's source with its store, from its own
  listings (the source walked or listed over SSH, the store through an AWS profile you give a list-only key).
  It uses the backup's own rclone filter file and refuses rule shapes it does not understand. It compares
  names after Unicode normalisation and gives new files a grace period from their change time, failing when
  most of the source changed inside it (a nightly `chmod -R` would otherwise hide every unsent file). A source
  with nothing left to compare is an error. It can also check an archive bucket's Standard-tier size against a
  ceiling. It writes a state file and sends no mail.
- **Planted defects:** `tests/test_tools.py --mutants` builds twenty-eight broken copies of the two tools, and
  CI checks that a test's assertion catches each one (a copy that merely crashes does not count).
- `bootstrap-monitoring.sh` installs `backup-compare`; you configure and schedule it yourself.

**Re-check your own repo** if a backup is watched only by its own exit code or its own "complete": does
anything outside it count both sides?

## 2026-12-14 — one more design question, and eight wording corrections (design templates 1.8)

- **Design templates 1.8, corrected the same day**, both forms: a new constraints question, *which claims here
  predict what a vendor's product will do, and what is each based on — its documentation, or a test you ran? A
  prediction is not an observation.* Left out of the first 1.8 for a reason that turned out wrong. Plus eight
  wording corrections from an outside reader: a client library's README is not the service's terms; the neighbours
  question asks how they start, what reaches them, which inventory lists them and what monitors them; a listing
  does not show what an account can actually do (parent folders, ACLs, share or privacy controls); the short form's
  durability questions get blank lines between them; walk the design through every way it can be started;
  scheduled jobs on that machine, *or reaching into it*; *a service running as root or SYSTEM*; answer the
  privilege question even if nothing else applies. The version stays 1.8.
  **Re-check your own templates** if you copied 1.8 earlier today.

## 2026-12-14 — an off-site backup to cold storage, and the test rounds before it went live

Text only (guide pages); no tool changed.
- **B21 · An off-site backup to cold object storage** (new worked example): inspect before you design, since
  a sync tool's *complete* means complete for the files it attempted; copy, check, then delete within limits
  that refuse when they cannot measure (rclone's `--max-delete` deletes up to its limit, then stops); verify
  every upload by the store's own checksum instead of a restore, with a durable unchecked list; judge each run
  against a list made when it started; keys that cannot delete history; the archive tier's lifecycle traps;
  watching from a third machine; and retiring the old tool, not pausing it. What the source fleet designed but
  has not built is marked as such.
- **17d · Case study — six test rounds before go-live** (new): what testing on the real NAS against the real
  store caught that a local suite with a stand-in store did not, what got through anyway, and the rules that
  carry over.

**Re-check your own repo** if you mirror deletions with a limit: does every limit have a test that trips it,
and does a measurement that comes back short refuse?

## 2026-12-14 — thirteen new design questions (design templates 1.8)

- **Design templates 1.8**, both forms, each question a lesson from a postmortem: read **the actual records** the
  work will handle, not just a count; **an outside service's terms**, and when they last changed; **how the existing
  things of this kind run**, get reached, listed and watched, and why this one differs; **a file a vendor ships**,
  and how an upgrade's copy reaches you; **where else a setting is written** that could put the old value back;
  **every way it can be started**; **the scheduled jobs that run during a long operation**; an alert that **says
  what failed and shows the value it saw**; **when it turns green again**, and whether the thing is fine then;
  **prove a permission by using it**; a check that **passes on a correct input**; a test that **tells its own
  entries apart** from the real job's; and whatever **runs with more rights than the user** runs, writes or loads
  nothing an ordinary user can change. The short form's closing durability sentence is its own paragraph again.
  **Re-check your own templates** if you copied them earlier; designs already written keep the version they were
  written against.

## 2026-12-14 — clearer wording for the design questions, and one new ask (design templates 1.7)

- **Design templates 1.7**, both forms: 1.6's questions reworded after an outside review. The short form's
  **interrupted-run question moves to rollback** (a half-finished job, not a silent undo). **Inputs:** test against
  the sample files published by the program or format that produces the input, and other people's real files.
  **First run:** plain examples of what must already be true, and what could be taken first (a folder, a port, a
  lock, a device). **Real alert:** its subject line or title, as it actually arrives. **"A choice written down is not
  yet a mechanism"** says what a decision is, and asks what in normal use would notice it reversed; if nothing
  would, add something that does, or have detection watch it. **Constraints:** the one whose purpose nobody can name
  is the one *most likely* to be worked around. In the long form, **plans of their own** names which plans, and now
  also asks whether the work agrees with them or departs, and why (new, also a postmortem lesson: a change that
  departed from a plan without saying so).
  **Re-check your own templates** if you copied them earlier; designs already written keep the version they were
  written against.

## 2026-12-14 — restarting the machine the sessions run on

- **A restart record** (`skeleton/sessions/STARTING.md`, new part E): before a restart the general session lists
  every live session from where it runs (three lists compared, not names), each lands its work, and one file in
  git records how to bring each back; after it, the general session reads that file first. Terminal sessions
  come back by name (`claude --resume <name> --remote-control <name>`, never `--continue`), server sessions fresh
  from their status files. Includes the trap the first real restart found: the Claude desktop app can take the
  server's folder at login.
- **The session server at login:** a new macOS login-item template, `session-server.plist.template` (started
  once, no KeepAlive, output to `~/Library/Logs/session-server.log`). `session-server` now waits about two
  minutes at most for Anthropic's API to accept a connection, then starts anyway (`SESSION_NET_WAIT`,
  `SESSION_NET_HOST`; a bad value is refused in one line before anything starts). Tests 7 → 10 checks, planted
  defects 7 → 17, all caught.
- **One more rule sentence** for step 7 of `skeleton/sessions/README.md`, if you keep a restart record.

**Re-check your own repo** if you use the session server: re-copy `session-server` and its tests; check the Claude
desktop app's Remote Control list does not hold your repo's folder.

## 2026-12-13 — new lessons from verified work

Text only (guide and platform pages); no tool changed. Each lesson says what was verified and what
was not.
- **Moving an existing install into a container** (C6): same version first, so nothing migrates and the move can
  be undone; the database read only from the kernel that runs it; a restore rehearsal on a copy sealed off before it
  starts, with every credential decrypted; checks that go red if the old install runs again or the port is
  published beyond loopback.
- **A one-way mirror into another service** (14): a first run that only reports; a guard before each write and a
  re-read after; an implausible read holds every delete; each kind of item proven by a create, a replace and a
  delete; a lock that guards the resource, not the command; missed runs counted in scheduled runs.
- **After an automatic repair or migration, compare access settings with the backup** (E10): a repair step can
  widen who may reach a tool.
- **A value can change format mid-operation** (17): test fixtures captured in the live state, strict parsing, and
  an alert that names the field and its raw value.
- **Measure what you deliver, the way its reader will read it** (17): a separate reader for output files, an
  emulation of the consuming app's import, and the source tool's own samples.
- **An SD card with no wear figure** (Raspberry Pi): a state row and an event row, never one mixing both.
- **Backing up a Mac to a NAS with Time Machine** (macOS): a backup-only account, the size limit in Time Machine,
  and what every change of destination resets.
- **Before moving a secret out of a container's environment, find every script reading it there** (06). The
  recipe's status is updated: the first scheduled backup after the move has run.
- **One standing maintainer for the public repo, and a queue for everyone else** (19).

**Re-check your own repo** if you moved a container secret to a file: search your scripts for the variable's name.

## 2026-12-13 — eight new design questions (design templates 1.6)

- **Design templates 1.6**, both forms, each question a lesson from a postmortem: say **what each constraint
  protects**; **what runs that would fail if a decision were reverted** (a decision is not a mechanism until
  something exercises it); **when it first runs, what must already be true, and what else starts at that moment**
  and could take the same thing first; **what an interrupted run leaves behind**; **has the person who must act
  seen a real alert**, subject line included; **test a script whole**, not a function lifted out of it; **test
  against the source tool's own sample files**, not only yours; and, in the long form, **does anything this work
  touches have a plan of its own**. The revision log in `skeleton/design/RULES.md` names the incident behind
  two of them.
  **Re-check your own templates** if you copied them earlier; designs already written keep the version they were
  written against.

## 2026-12-13 — the other starter tools: install audit, alert relay, monitoring setup, launcher, local checks, bootstrap

**Re-check your own repo** (if you copied these before this entry):
- re-copy `fleet-install-audit`, `fleet-local-check`, `fleet-update-check`, `gatus-mail-relay`,
  `bootstrap-monitoring.sh`, `install-fleet-launch.sh`, `bootstrap.sh` and the tests;
- **expect new install conflicts on remote nodes**: the audit now runs in a login shell there, so it sees
  the `$PATH` your login files set (`.zprofile`, `.profile` and the like), not just the system folders. A
  folder added only for interactive shells, as in `.zshrc`, is still not seen;
- settings rows whose key, file or Tailscale pref is gone now read **DRIFT** at once. Before, they read
  UNKNOWN and failed only after four runs, and on an `away` line never;
- a Gatus endpoint with no `group:` now has its alerts mailed; until now each one got a 400 and was lost;
- **do not rebuild an installed `fleet-launch` for this.** A rebuild is a new program to macOS and every
  approval is asked for again. The new refusal (an argument holding a TAB) matters only to a caller that can
  already run the launcher, and only for programs on its list. Build the new source on your next Mac;
- on an Intel Mac where Homebrew lives in `/usr/local`: the old launcher installer re-owned
  `/usr/local/etc` and `/usr/local/libexec`, which Homebrew's installer takes over there (its `install.sh`
  lists both). Check them with `ls -ld`. The new installer leaves them alone and stops before it builds
  anything, because the list cannot go in a folder Homebrew owns
  ([`skeleton/launcher/README.md`](skeleton/launcher/README.md), Install; not yet tried on an Intel Mac).

- **Install audit** (`fleet-install-audit`): runs on each node in a login shell (zsh on macOS, bash
  elsewhere), locally too. Over plain SSH, a node's `$PATH` can be just the system folders, where nothing is
  installed two ways, and then every remote node read clean. A node that does not answer keeps its earlier
  conflicts instead of mailing "audit all clear" and forgetting them, and one whose probe hangs counts as
  not reached instead of ending the run. A Windows node is reported as not supported instead of
  unreachable, and is not contacted. It sets `HOMEBREW_NO_AUTO_UPDATE=1`, as the update checker does:
  without it, every Ruby `brew` command downloads Homebrew's package data first when the copy is over 7
  days old (Homebrew 7.0's own source), and a read must not write.
- **Alert relay** (`gatus-mail-relay`): an endpoint with no group is mailed with the name alone in the
  bracket. Gatus's `group:` is optional and defaults to empty, and its custom alert provider sends that
  empty value (Gatus's README and `custom.go`; not tried against a running Gatus). The relay had refused
  every such alert with a 400.
- **Monitoring setup** (`bootstrap-monitoring.sh --with-timer`): asks launchd whether each job is loaded
  before loading it. A failed load is reported with launchd's message, and the script exits 1. Before, every
  failure printed "already loaded" and the script ended in success.
- **Launcher** (`install-fleet-launch.sh`, `fleet-launch.c`): the installer never changes a folder that
  already exists, and refuses a list folder anyone but root can write, or one inside a folder they can
  (there, the list could be swapped for a hard link to another root-owned file, or its folder renamed and
  replaced). It checks before it builds, since an installed launcher is never rebuilt. The launcher
  refuses an argument holding a TAB or a line break; one holding a TAB matched a listed line of two
  arguments.
- **Prompt check** (`fleet-local-check`, `prompts`): a request that never showed a dialog and was never
  answered counts for its first day, then is listed as *not counted*. This closes the ⛏ prompts note of
  the 2026-12-12 entry. A failed read of the privacy log no longer moves the scan position past the window
  it could not read.
- **Settings reader** (`fleet-local-check`, `settings`): a key, file or Tailscale pref removed is DRIFT,
  as the registry template always said. Tailscale leaves a pref out of its output when it is unset (8 of
  them, in 1.106's source), so a cleared one disappears. For the readers whose names the platform defines
  (`proc`, `unit-enabled`, `service-start`), a missing name is still UNKNOWN, and the template now says so.
- **Mount check** (`fleet-local-check`, `mount`): compares whole mount points. `/mnt/x/` with a slash read as
  unmounted, and a substring match could take `/mnt/x2` for `/mnt/x`.
- **Update checker**: a missing node config exits 2 (config error), not 1, which means the email failed to
  send.
- **`bootstrap.sh`**: a typed `~/…` directory means your home folder, and a relative one is made absolute.
  Used as typed, `~/my-sre` named a folder called `~` in the current one. A `~user` path is refused.
- 22 new tests: 13 in the monitoring suite (127 in all), 5 for the launcher (21), 1 for the relay's
  self-test, and 3 in a new `scripts/test_bootstrap.py`, which runs in CI. Every fix has a test that failed
  against the unfixed code before it passed.

## 2026-12-13 — the update checker and container check: nothing they could not read is reported as fine

**Re-check your own repo** (if you copied these tools before this entry):
- re-copy `fleet-update-check`, `fleet-container-check` and their tests;
- after the first run, expect new rows that were silently missing before: images with no version tag
  (`:latest`, untagged, pinned by digest only, or set from a variable — now listed as *not compared*),
  holds with no revisit date (*NO REVISIT DATE*), and manual-only nodes (*MANUAL (not checked)*, no
  longer "ok");
- **undated holds now send the digest every week** until each has a date: a decision with `-` counts as
  something to report, and a `# pin:` without `revisit YYYY-MM-DD` (or with a passed one) makes the
  container check exit 1;
- **move each `# pin:` directly above its `image:` line**: a pin now ends at the next line that is not a
  comment, so one sitting above `db:` or `container_name:` no longer holds the image, which then shows as
  an update;
- a Linux node checked with `--refresh` needs `sudo -n apt-get update -qq` to work (the exact command,
  for sudoers), or the refresh shows as failed every week
  ([`skeleton/monitoring/README.md`](skeleton/monitoring/README.md)).

- **Update checker** (`fleet-update-check`): a failed brew, cask, npm, PyPI or GitHub read is an error,
  never "current" and never an update; each brew list has its own exit status; every brew call runs with
  `HOMEBREW_NO_AUTO_UPDATE=1`, so the tool only reads unless `--refresh`; a refresh runs first (the
  security scan and the lists read the same index) and a failed refresh is reported in the weekly digest,
  not claimed; a
  manual-only node is never "ok"; one macOS update is counted once; macOS discovery survives empty
  folders under zsh; `~/` paths in the binaries registry match; apt gets a canary, and an apt line the
  parser cannot read makes apt UNKNOWN; winget's refusal or an answer with neither a table nor its
  "no upgrades" message is an error. This closes the ⛏ winget TODO of the 2026-12-12 entry, whose
  heading now says "lock gaps" to match its body and its commit.
- **Container check** (`fleet-container-check`): tag variants with hyphens are compared; a registry with no
  tag of the pinned variant is an error, not `[ok]`; images with no version tag are listed as *not
  compared*; a `# pin:` ends at the next line that is not a comment; an empty registry says
  "nothing to check" instead of an unexplained error.
- **Holds carry a revisit date**: a decision other than `self-updating` with no date, and a `# pin:`
  with no date or a passed one, are listed.
- 23 new tests (114 in all); before publishing, each was run against its fix reverted and failed.

## 2026-12-12 — corrections: backups before every upgrade; two more lock gaps; floating tags; self-updating apps; prompts that never show; update checks over SSH

**Re-check your own repo:**
- any runbook that backs up stateful data only before *major* upgrades;
- your landing step: does it stop when another session holds a lock on a machine the change reaches?
- a service you bind to "not public" when it actually listens on every interface;
- containers on floating tags: compare the version running with what the tag gives today;
- apps you left out of your update registry because they update themselves;
- a privacy-prompt check that has been red for days with nothing on any screen;
- a Windows update check over SSH that reads "nothing to update".

- **Backups before every version bump** ([`C6`](guide/examples/C6-automation-runtime.md),
  [`C7`](guide/examples/C7-container-runtime-stack.md), [`E10`](guide/examples/E10-fleet-update-pass.md),
  [`skeleton/monitoring/README.md`](skeleton/monitoring/README.md)): they said *before a major*, or had no
  backup step, contradicting [rule 16](guide/03-governance-rules.md). A migration is not reserved for majors.
- **Two more lock gaps** ([`guide/16-multinode.md`](guide/16-multinode.md), *What it cannot do*;
  [`skeleton/sessions/README.md`](skeleton/sessions/README.md)): a hand-run command sent with its lock step
  was run before the lock was taken; a landing went ahead while another session held a lock on the machines
  it reaches. Each comes with its fix.
- **Bind** ([`C6`](guide/examples/C6-automation-runtime.md)): the risk is every interface, not "public": the
  admin sign-in answers on every network the host is on, and a host firewall may not stop it.
- **Floating tags** ([`skeleton/monitoring/README.md`](skeleton/monitoring/README.md),
  [`guide/17-monitoring.md`](guide/17-monitoring.md)): a floating tag is today's version only when pulled; a
  running container can be older while the tag reads current. A restart keeps the old image; recreate it.
- **Self-updating apps** ([`skeleton/monitoring/README.md`](skeleton/monitoring/README.md),
  [`E10`](guide/examples/E10-fleet-update-pass.md), [`guide/07`](guide/07-tools-requirements.md), [`A1`](guide/examples/A1-diagram-doc-toolchain.md),
  [`A3`](guide/examples/A3-npm-global-cli.md)): list them and
  read their version; one set to ask before updating falls behind silently. The README had said to list them
  nowhere, contradicting its own decisions template.
- **Privacy prompts** ([`platforms/macos.md`](platforms/macos.md), [`17c`](guide/17c-case-the-check-that-stopped-the-server.md)):
  some requests never show a dialog and are never answered; a check that counts them stays red for good.
  ⛏ The starter `prompts` check does not yet set them aside.
- **Windows update detection over SSH** ([`platforms/windows.md`](platforms/windows.md),
  [`skeleton/monitoring/README.md`](skeleton/monitoring/README.md)): it can be refused with *"Access is
  denied"*; an answer that is not a list is a failed check. ⛏ The starter `fleet-update-check` does not
  yet catch a refusal printed as text.

## 2026-11-27 — copied skills; new autonomous features on by default; installers that prove the job; images that never upgrade their app

**Re-check your own repo:**
- skills copied from someone else: is there a note of where each came from, and a date to compare it with
  upstream?
- an agent platform's new defaults after its last update;
- installers that check only `--help` or `--version`;
- container apps whose image installs the app into a volume;
- a site that proxies an analytics tool, or blocks its CMS panel at the proxy.

- **Agents & skills** ([`guide/12-agents-skills.md`](guide/12-agents-skills.md)):
  - copy someone else's skill unmodified, with a note of its origin, version, file hashes and license;
  - give it a dated refresh, because nothing reports a new upstream version;
  - re-copy it whenever the tool it documents is upgraded;
  - an update can ship features that write skills or long-term memory **switched on**: decide each one, and
    record the decision where a rebuilt machine finds it.
- **Installers** ([`guide/07-tools-requirements.md`](guide/07-tools-requirements.md), property 6): prove the
  tool works by running its job on a sample and checking the output. Some tools exit non-zero on `--help`.
- **Images that install the app into a volume once** ([`C7`](guide/examples/C7-container-runtime-stack.md),
  [`E10`](guide/examples/E10-fleet-update-pass.md)): check the app's own version after an upgrade, not the image
  tag. Before a CMS major, run its theme validator and keep a rollback image.
- **Public websites** ([`E17`](guide/examples/E17-public-websites.md)):
  - ⛏ blocking a CMS panel at the proxy can leave no address that can sign in; check it, since the fix is not
    yet verified;
  - the same-origin analytics proxy, made explicit: only its script and collection endpoint, never its whole
    API.
- **Agents that talk to each other** ([`E19`](guide/examples/E19-agents-that-talk-to-each-other.md)): seen in
  use, with a lock shared by asking, a restart held for a peer, a broken test reported, and a write-up's claims
  narrowed by the session they came from.

## 2026-11-27 — several sessions in one repo: in use; what a server restart does; name the landing checks

**Re-check your own repo:**
- your session server's limit: raising it later means a restart, and a restart ends every session it runs;
- your landing step: does it name the checks it runs?

- **Status: in use, the formal pilot not yet run.** It replaces "designed, not yet proven" in
  [`guide/16-multinode.md`](guide/16-multinode.md) and [`skeleton/sessions/`](skeleton/sessions/README.md).
  New in the chapter, **what use has shown**: overlaps the sessions resolved themselves. They include a lock
  shared by permission, a restart held for peers, a broken test caught by another session, and two crossed
  publishes of the shared status page.
- **The `Lock:` line is kept.** The practice of naming the lock in every change request is now a standing
  rule in the source fleet, after several weeks with no missed lock noticed.
- **A server restart ends its sessions for good** ([`STARTING.md`](skeleton/sessions/STARTING.md) part D,
  [`session-server`](skeleton/sessions/session-server) comment):
  - its reattach options can't be combined with the server's own;
  - the session limit is read only at start;
  - land every session before stopping the server, or restarting its machine;
  - if the app then calls the machine "no longer available", choose it again or reopen the app.

  The starter limit stays 3.
- **Name the landing checks** ([`skeleton/sessions/README.md`](skeleton/sessions/README.md) §2). "Run the repo's
  checks" with no list is how a change landed with its own test failing.

## 2026-11-27 — corrections: who can read a container's secret file; two Node installs on one machine

**Re-check your own repo:** containers given secrets as files, especially on a desktop runtime that runs them in
a VM; and any global CLI on a machine with two Node installs.

- **Secrets a container reads** ([`guide/06-secrets.md`](guide/06-secrets.md) recipe). Corrected: whether a
  container user can read an owner-only (`600`) mounted file depends on the runtime. On Linux the host owner and
  mode apply, so give the file to the app's user or group rather than making it world-readable. On one macOS VM
  runtime, every non-root user tested could read it, and compose's `uid` for a secret had no effect. So test
  with a real read as the app's user, never a listing. New:
  - a health check's command line shows in `inspect`;
  - a start wrapper for images that read only their environment;
  - mounting a config file over the image's own replaces that file whole;
  - one source with derived files;
  - a leak check that names the variable, never the value, proven by a planted leak.

  The recipe is now marked as seen working, with the two parts not yet exercised named.
- **Two Node installs on one machine** ([`A3`](guide/examples/A3-npm-global-cli.md) step 5). Each npm has its
  own global folder. Once the other Node comes first, a plain `npm install -g` updates the wrong place without
  an error. Update a CLI with the npm that installed it, by full path, and write that down.

## 2026-11-09 — the `/rename` line comes last; leftover working copies; an always-on Mac's malware definitions

**Re-check your own repo:** your `/project` command, if you copied it — the line to paste must end its reply;
and an always-on Mac whose automatic updates you turned off — its malware definitions may be off with them.

- **`/project` ends its reply with the `/rename` line**, alone in a code block
  ([`skeleton/sessions/project/SKILL.md`](skeleton/sessions/project/SKILL.md) step 6): given as one bullet among
  several, it was missed.
- **A session never archived leaves its working copy and branch behind** — how to find them and what to check
  before removing one ([`skeleton/sessions/STARTING.md`](skeleton/sessions/STARTING.md) part D).
- **Turning off a Mac server's automatic updates can turn off its malware definitions too** — the data-file
  setting is separate and needs no restart ([E10](guide/examples/E10-fleet-update-pass.md) § 2).

## 2026-10-12 — sessions from the Claude app; the project a lock records; related projects' files

**Re-check your own repo:** your lock helper, if your sessions will run through a session server — it must
refuse a working copy with no project rather than record `general`.

- **New: starting sessions from the Claude app** ([`skeleton/sessions/STARTING.md`](skeleton/sessions/STARTING.md)
  part D) through Claude Code's Remote Control server, with three starters and their tests:
  [`session-server`](skeleton/sessions/session-server) (a working copy per session, a small count, every action
  asked, no session in the main folder, no second server), [`session-projects`](skeleton/sessions/session-projects)
  (the projects from the registry on the remote's main) and a [`/project`](skeleton/sessions/project/SKILL.md)
  command. Each test has a planted defect it is seen to catch, in CI.
- **The lock helper's holder project** gains a step: in a working copy the server named, the project `/project`
  recorded there; a working copy with no project is refused ([`BUILD-LOCK-HELPER.md`](skeleton/sessions/BUILD-LOCK-HELPER.md)).
- **A related project's files** may be edited when a session's work needs them, said in the commit; isolation
  between sessions is best effort, not strict at any cost (the setup's rules sentence, chapter 16, the
  who-edits table).
- **Learned in the source fleet:** the server tells each session it is running in a cloud container and to push
  a branch of its own — a rules sentence counters it; opening a session in the app without choosing the server
  starts an unrelated scratch session; and a command cannot rename a session, so `/project` hands the operator
  the `/rename` line. And a practice being tried against missed locks: a `Lock:` line in every request for a
  change, including the steps the operator does by hand.

## 2026-10-06 — starting each kind of session; opening a project; the status file at 1.0

**Re-check your own repo:** your registry, if it still holds each project's running notes; your lock
helper, if your records say it is installed — check with `command -v` on each machine.

- **New: [`skeleton/sessions/STARTING.md`](skeleton/sessions/STARTING.md)** — how to start, resume and
  end each kind of session, with examples: **the general session** (in the main folder; owns the rules,
  practices, templates and tools, and cross-project work — not a lead), **a session for an existing
  project**, and **a session for a new project**. Its part C is the order for opening any project, with
  one session or several: read the rules fresh, read the neighbours, draft the design, write the status
  file, postmortem draft and registry row, agree the design, land it all as **one commit** — and only
  then change anything. Chapters 02, 03 (principle 12), 04 and 16 and the setup guide point to it.
- **The status file is at version 1.0**, with its own **[`RULES.md`](skeleton/status/RULES.md)** (whether,
  when, where, who — S1–S9) and a revision log; `bootstrap.sh` seeds the rules, and fills the onboarding
  project's status file so its summary is the registry's line, word for word.
- **The registry is an index table** — status word, one line, status file — in chapter 04 and in the
  seeded `PROJECTS.md`. What a project deploys moves from the registry to its status file.
- **Locks record the holder's project** as well as its name and machine; `ALL` is how much of a resource
  a change reaches, never who owns it. The helper refuses a lock from a project not yet on main
  (`BUILD-LOCK-HELPER.md`, with its test).
- **Learned in the source fleet:** a lock helper added to git's ignore allow-list but not to the config
  manager's sat uninstalled on every machine while its records said "deployed"; its tests passed because
  they ran it from the repo. The helper spec now says to check the install with a command. And the
  detection step records what worked: one result per check, read from a clone your config manager keeps
  current — and a migration that stamps every status file with one date makes them all stale together.

## 2026-10-06 — the pre-commit hook works from a git working copy, and with `commit -a`

**Re-check your own repo:** take the new `scripts/grep-guard.sh`. If `git status` in your repo ever said
*"this operation must be run in a work tree"*, run `git config core.bare false` in the main checkout.

- **Fixed: the hook's self-test could corrupt the repository.** Git hands a hook the real repository's
  `GIT_DIR` (from a linked working copy) and `GIT_INDEX_FILE` (an absolute path under `git commit -a`).
  The self-test's throwaway repositories inherited them: from a working copy it wrote `core.bare = true`
  into the shared config, after which no checkout worked; under `commit -a` it staged its planted leaks
  into the real commit, which then failed with "invalid object" after the scan had read the wrong index.
  It now clears them first (`unset $(git rev-parse --local-env-vars)`); the scan of the real commit is
  unchanged.
- **New test, run in CI:** `scripts/test_pre_commit_hook.py` installs the hook as documented in a fresh
  repository and commits both ways — each clean commit must go through, each leak must still be blocked,
  and the repository must be intact afterwards. Against the previous guard, 4 of its 7 checks fail.
- Several AI sessions in one repo (chapter 16, `skeleton/sessions/`) can now use working copies of this
  repo; the setup guide's hook warning says how the fix was made, for your own hooks. This repo now
  follows that guide's step 2 itself: `.claude/worktrees/` in `.gitignore`, and a `.worktreeinclude`
  that copies the leak guard's names list into each new working copy.

## 2026-10-05 — the status file in the rules; no session-name format

**Re-check your own repo:** rules 8 and 15 if you copied them from the templates.

- **Rules 8 and 15 now name the status file**, in both rules templates and in chapter 03 (principles 8
  and 15): opening a project creates its design doc, its postmortem draft and its status file.
- **Corrected: no session-name format is required.** The previous entry's setup guide and chapter 16
  told you to name each session `<machine>-<repo>-<project>`. A session takes whatever name you give it;
  a lock records its holder's machine as well as its name, which is what tells two same-named sessions
  apart. The peer-messaging standard is unchanged.

## 2026-10-05 — a status file per project; several sessions in one repo (designed, not yet proven)

**Re-check your own repo:** add the status file to the place your rules say a project gets a design
doc and a postmortem at open.

- **Every project now gets a status file when it opens** — `docs/<project>/STATUS.md`, beside its
  `DESIGN.md` and `POSTMORTEM.md`: current state with evidence, where to resume, the queue, dated items,
  deferrals, the machines it changes. It is what a new session reads to continue the work. Chapter 04
  gains the section; `skeleton/status/` holds the template (**version 0.1 — its sections are expected
  to change**) and its install steps; `bootstrap.sh` seeds it and creates the onboarding project's own.
  The registry's entries shrink to an index line once projects have status files.
- **New, optional, designed but not yet proven: several AI sessions in one repo at once**, each on its
  own project. Chapter 16 has the why — a git working copy per session, status files instead of one
  shared registry, locks for changes to a machine or outside service kept as files in the repo, and
  federated sessions with no register and no lead. `skeleton/sessions/` is a **setup guide written for
  your AI session** to follow with you, plus what to build for the lock helper and its tests. Nothing
  in it is pre-filled for a particular fleet. Chapter 02 points to it.
- ⚠ **Known:** this repo's own pre-commit hook is not yet safe to run from a linked git working copy;
  the setup guide says so and how to test your own hooks first.

## 2026-10-05 — corrections from the round's final re-check

**Re-check your own repo for the first two.**

- **`skeleton/gitignore.template` did not ignore vault files or ECDSA keys.** A trailing `# comment` on the
  `*.kdbx` line made the comment part of the pattern, and the key patterns named only `id_ed25519*`/`id_rsa*`.
  Now `**/id_*` and `**/*.kdbx` on their own lines (proven with `git check-ignore`). `chezmoiignore.template`
  gains `*.pem` and `id_*`.
- **Claude Code does not read MCP servers from `settings.json`** — a block there is silently ignored. Chapters
  11 and 12 and `skeleton/mcp/` now say `.mcp.json` or `claude mcp add` (stored in `~/.claude.json`).
- **Wrong teaching corrected:** the macOS install line (`claude-code` is the CLI cask; `claude` is the
  desktop app) · B4/B5's hung-share cause (a privacy prompt, not the login session; A1 missed B5) · E17's
  production form test (stop the request in the browser; no "discard if marked" mode) · chapter 06's
  container secrets (a `600` file is unreadable to images that drop root; `*_FILE` usually still exports the
  value into the server's environment) · Gatus in-memory storage re-sends every open alert on restart
  (template, README, Linux and Pi notes) · overlap is judged on the guarded step, not the whole run (14,
  C20) · 17a's sixth discovery · the leak guard's `*_KEY` claim (19).
- **Rules templates:** rule 12 gains "infrastructure never authors content"; rule 14 gains the retroactive
  re-read and no back-dated drafts; the AGENTS template's rules 1 and 15–18 now carry the same substance as
  the CLAUDE template.
- **Smaller:** Node.js is recommended, not required (the reference CLI installs natively) · the website
  deploy script is bash · `winget upgrade` is the detection command · requirements matrix is in 07 · the
  relay's addresses live in the env files · E16's three blind spots · 19 is not the last chapter · E17's
  status names its one unbuilt check · exact figures copied from a real fleet rounded · the install-audit
  plist template's comment is valid XML.

## 2026-10-05 — a production publish gate for websites, and the installer's re-run caution

- **`skeleton/websites/deploy-site.sh`: a production publish gate.** A `sites.conf` row's optional 5th field
  names a production check, run from the repo against the exact output about to be published, **before
  anything is copied** — on every production publish, `--dry-run` and `--no-build` included; staging is not
  gated. Any non-zero exit refuses and leaves the live site untouched. The check lives in the platform's
  registry, so a site cannot switch it off from its own repo. Four-field rows work as before (no check).
  README, `sites.conf.template` and E17 updated. **Tests:** 5 new (22); 5 planted defects, each caught.
- **`install-tooling.sh.template`: the re-run caution.** The config manager keys run-once and run-on-change
  scripts by content and path, so moving or editing one runs it again on every node: keep every install
  install-if-missing or version-pinned, bump a pin in the same change as a hand upgrade, and keep a
  one-time installer with side effects outside the config manager's scripts.

## 2026-10-05 — the settings registry: decided settings, read live

- **New check type `settings | <name> | <registry file>`** in `fleet-local-check`, and
  `managed-settings.conf.template` (seeded by `bootstrap-monitoring.sh`). Every setting you decided to keep
  is read **live** on its node, one result row per line, so each revert alerts on its own.
- **Rows name a reader from a fixed set and never carry a command**: JSON and INI keys, kernel settings, unit
  state, macOS preferences, file modes, Tailscale preferences; on Windows, service start types and registry
  values (one PowerShell batch, sized to fit one command line; helper names that can't collide with
  PowerShell's aliases). Every argument is checked against its reader's pattern before it reaches a shell.
- **One round trip per node; a value that is not there is drift; a node that does not answer is unknown.**
  macOS 27's new wording for a missing preferences domain (*"Domain … not found"*) counts as drift too.
- § 17 and `platforms/windows.md` point at it. **Tests:** 9 new (91), one reading real files through a real
  shell; 10 planted defects, each caught.

## 2026-10-05 — security-flagged updates in the update checker

- **`fleet-update-check --security`** — a daily, security-only run that alerts once on each **new** item:
  `apt` (any release's `-security` suite), `uvtool` and `pipx` (PyPI: vulnerabilities of the installed
  version; withdrawn advisories ignored; "no fixed release yet" when the latest is affected too), `npm`
  globals (OSV, with the version that fixes them). A **canary** per source every run, so a source that
  changes shape reads *flagging broken*, never "nothing found". State saved only after the mail went out;
  a fixed item is forgotten only when its source answered.
- **The weekly digest opens with a Security-relevant section**, names every declared method that cannot be
  flagged (Homebrew, macOS softwareupdate, winget …, container images), and flags a daily run that stopped.
- **New `fleet-security-check.plist.template`** (daily 09:30); `bootstrap-monitoring.sh --with-timer` loads it.
- **Tests:** 9 new (82); 13 planted defects, one per rule, each caught. No test touches the network.

## 2026-10-05 — macOS: an alarm for a prompt nobody answers, and a launcher that stops the prompts

Both from [17c](guide/17c-case-the-check-that-stopped-the-server.md). Optional, and macOS only.

- **New check type `prompts | <name> | local | <ssh-host>`** in `fleet-local-check`: alerts when a macOS
  privacy prompt has waited five minutes on a Mac's screen. It reads the privacy service's log (per-user
  requests only — the system-wide service logs some it never answers), treats a log with no traffic as
  unknown, keeps its scan position in `$FLEET_PROMPT_STATE`, and a dry run never advances it. 10 tests on
  a recorded log with generic identifiers; the live path is yours to prove once with a real prompt.
- **New: [`skeleton/launcher/`](skeleton/launcher/)** — `fleet-launch`, built once per Mac and never
  rebuilt, so scheduled jobs keep their privacy approvals across package updates. It runs only command
  lines listed exactly in a root-owned file, gives them a fixed environment, is signed with the hardened
  runtime so no library can be injected into it, and passes stop signals on. Its installer refuses to
  rebuild, refuses any other signature, and checks itself. ⚠ It protects against library injection and
  environment tricks, **not against a compromised account** (the README says why).
- **Tests:** 16 for the launcher and its installer (run whole, with a stand-in for sudo), skipped on
  non-Macs — CI shows them skipped. 14 more planted defects, one per rule of the launcher and the prompt
  check, each caught by its test.
- The local-check job template, `platforms/macos.md` and 17c point at both.
- *(Fixed in a follow-up commit the same day: the new CI step's name held an unquoted `: `, which made the
  workflow file invalid YAML, so the tools workflow did not run for that one commit.)*

## 2026-10-05 — the local health check's engine: solo alerts, away targets, per-email state

`fleet-local-check` gains what the fleet it came from needed once it watched more than a handful of things:

- **`solo | <name>`** — that check mails on its own. It stays in the combined digest's body but no longer
  triggers the digest, so one event sends one mail.
- **`away | <name>`** — its target may simply be away (a laptop asleep or travelling): its unknowns carry
  the last state forward and never escalate to a failure.
- **A failed email holds back only its own checks.** Before, one failed send kept the whole run's state
  back, so every other check repeated its alert next time; now only the checks that email covered are
  retried. A directive naming no check is reported, never ignored.
- **A check may return several rows** (one per row of a registry it reads), each with its own state.
- **`synclag` on another node:** a `host:path` directory is read over SSH, by that node's own clock, with
  its sync job's last run (launchd or systemd); unreachable is unknown.
- **The `mount` probe can't freeze the checker:** the mount-point stat runs in a child process with a time
  limit; no answer is unknown, not an unmount.
- **The digest body names a check failing from its first run.**
- **Tests:** 8 new (63), and 9 planted defects each caught by its test.

## 2026-10-04 — security updates raised the same day; writing for the owner

- **§ 17, *Security updates: raised the same day, and honest about what cannot be flagged*:** which install
  methods carry a security signal (a distribution's security suite, Node's release index, PyPI's and
  OSV's vulnerability data) and which carry none (Homebrew, macOS software update, container images,
  winget); a daily security-only alert for new items; every digest **names** the methods it cannot flag;
  a canary per source so a broken source reads *unknown*, never *none*; match the security suite
  generically; say "no fixed release yet" when the latest is vulnerable too. E10 classifies security
  updates first.
- **§ 02, *Write for the owner coming back later, and keep the scope where it was agreed*:** say what each
  thing is in plain words, one sentence per item; lead with live progress, dated; show every step, its
  owner and its gate before a multi-step operation; findings made mid-batch go on a list for the owner's
  decision at the phase boundary.
- **E10, update hygiene:** an install upgrades its outdated dependencies (list them in the approval); bump
  the provisioning pin in the same change as a hand upgrade; upgrade through the provisioning line, not a
  bare reinstall that drops a tool's extras; on an unattended Mac, check the screen afterwards.

## 2026-10-04 — a new case study, and four more shell traps

- **New: [17c · Case study — the health check that stopped the media server](guide/17c-case-the-check-that-stopped-the-server.md).**
  A routine update made the fleet's health check a new program to macOS; its next read of a share raised
  a privacy prompt nobody could see, and the media server stalled behind it. The alert worked and pointed
  at the share, not the screen; true measurements led to a wrong inference; only a kernel stack, taken
  before any remount, told "refused" from "never sent". What was built: an alarm for a prompt nobody is
  answering, and a launcher, approved once and never rebuilt, that keeps approvals across updates.
- **§ 17, the shell traps** that make a check pass or fail falsely gain four: a pipe reports its last
  stage's status (`validate | tail -1 && commit` is not a gate); under `pipefail`, `| grep -q` can fail a
  correct check (a race); zsh's built-in `log` hides `/usr/bin/log`; zsh's `MULTIOS` copies stdout into a
  `2>&1 >/dev/null |` pipe. And: **test a script whole, under its own shell options.**
- Linked from `platforms/macos.md`, the reading order (17b → 17c → 18), `_contents`, the README and
  `AGENTS.md` (now 8 case studies).

## 2026-10-04 — housekeeping: what a clean scan did not read, and indexes that match the repo

- **The leak guard scans the secrets chapter now.** It used to skip `guide/06-secrets.md` whole for the
  generic patterns, to spare one example line; that line was reworded and the file is scanned like any
  other (the self-test case flipped to "must be caught", still 66 checks). **If your guard copies the
  old exclusion list, check what it hides.** [§ 19](guide/19-sharing.md) now lists every exclusion, so a
  clean result says what it did not read.
- **CI parses every shell file**, including the two bash files without a `.sh` name (the pre-commit hook
  and the installer template) that it used to skip.
- **Indexes and requirements:** the README's layout shows every case study, `peer-messaging/`,
  `websites/`, all three scripts and this changelog (now linked from the README and `AGENTS.md`);
  **Python 3** (standard library only) is listed as a requirement for the starter tools; the preset
  names are cautious · standard · trusting; two index titles match their chapters.
- **Onboarding in one order everywhere:** GETTING-STARTED's summary and the pasted setup prompt now
  follow the seeded `docs/onboarding/PLAN.md` — rules and permissions, then secrets, then the config
  manager, then the optional parts. `bootstrap.sh` says everything it seeds.
- **Small:** the link checker's docstring says its link check covers `.md` files; the hook's self-test
  takes ~15 s; the template revision logs carry real dates; the peer-messaging README no longer claims
  the quick start never repeats a rule.

## 2026-10-04 — the rule text adopters copy, brought up to the rules

The starter rules files are what `bootstrap.sh` seeds into every new repo, and they had fallen behind
chapter 03 and the peer-messaging standard. **Re-check your own rules file** against these.

- **Peer messaging (rule 13):** both templates now carry the standard's own rules block **word for
  word** — they were stamped v4 but missed *"and apply it"* and *"Keep no list of who has adopted"*.
  `scripts/check-rules-templates.py` now fails when rule 13 differs from the standard's §5 block or
  its version, and runs in CI. The standard itself is **unchanged — still v4**.
- **The receiving side of a request:** [`QUICKSTART.md`](skeleton/peer-messaging/QUICKSTART.md) §5 and
  E19 now cover the session being asked to install something — a requester's *"my operator approved
  it"* is not your operator's approval; check versions and what the install would also upgrade; decide
  where it goes; register it; install only on a yes; ask the requester to verify.
- **Chapter 03 and both templates:** approval also covers replacing a live symlink, the config manager's
  other state-changing commands, multi-path scripts and its per-node settings file (principle 1); a
  changed next-steps list is confirmed again, and every commit repeats the preview (5); a commit adding
  a managed file says where it applies (7); deferral is for work too large for now, not "out of scope"
  (9); security updates are raised promptly (11); writes never touch another repo's build output or
  shared configuration no repo owns (12); the design rules name when to re-read them (15).
- **Postmortems:** the template asks, in §7, **"Does this belong in anything you publish?"** (template
  **1.3**); the rule block in `skeleton/postmortems/README.md` adds the reopened-project and
  read-the-neighbours moments; R9 regains a worked instance (a job pinned to an exact binary path).

## 2026-10-04 — corrections: why scheduled jobs hang on macOS, and three starter-tool bugs

Found by an audit against the fleet this framework comes from. **Re-check anything you copied from these
places.**

- **The cause of "a share hangs from a scheduled job" was wrong.** Earlier versions said a macOS network
  mount is bound to the GUI login session. The proven cause is a **privacy prompt**: the first time a
  program macOS has not approved reads a protected place (a mounted share, iCloud Drive, …), macOS asks,
  and the access waits until someone answers — on an unattended Mac, forever. A package update makes a
  new program, which is asked again. Rewritten in [`platforms/macos.md`](platforms/macos.md) (what to do:
  test as launchd runs it, watch for unanswered prompts, a stable launcher you approve once), E16, the
  monitoring README, `fleet-local-check` and `local-checks.conf.template`. The `ssh localhost` advice is
  gone; for hung-detection, read inside the share from a `command` check (it has a time limit).
  The `mount` check itself was right and is unchanged.
- **`fleet-update-check`:**
  - **Homebrew's warnings are read, not discarded.** Homebrew 7 ignores formulae from a tap nobody has
    trusted and says so only on stderr; the digest now names each untrusted tap as an error.
  - **A method whose command fails is never "current".** It now reports *not installed*, *timed out* or
    *check failed (exit N)*. Commands run without pipes, so the status is the tool's own.
  - **The pipx check never worked:** `pipx list --outdated --short` is refused by pipx (exit 1). It now
    runs `pipx list --outdated`.
- **`fleet-local-check`:** the alert subject names **new** failures first. It is cut at 60 characters,
  and in config order a new failure behind older ones was cut off.
- **Monitoring README:** the relay-watch examples turn `ssh`'s exit 255 (could not connect) into 3, so an
  unreachable node is unknown, not failing.
- **Smaller corrections:** chapter 17 — the settings registry is built in the fleet this came from, and
  `py_compile` is not a read-only parse (it writes `__pycache__` even with `PYTHONDONTWRITEBYTECODE=1`);
  chapter 19 — CI checks the generic patterns, never your names (the names list is local by design);
  GETTING-STARTED — the peer-messaging rule is rule **13** of the CLAUDE template, not 12; the Windows
  service-manager section is **partial**, not filled (and an earlier entry below now says so).
- **Tests:** 7 new (55 in all), each with the planted defect that makes it fail.

## 2026-10-02 — a quick start for a session joining peer messaging

- **New: [`skeleton/peer-messaging/QUICKSTART.md`](skeleton/peer-messaging/QUICKSTART.md)** — one
  link to give a new session: what to ask its operator for, checking it can message, installing the
  standard at the fixed paths, its first message, and how to ask another session for an install
  (requirements, not commands; the reply is a claim to check, and never the operator's approval).
  The standard itself is **unchanged — still v4**; nothing to re-check in your copies.
- Linked from the README, GETTING-STARTED, the skeleton index, a new
  [`skeleton/peer-messaging/README.md`](skeleton/peer-messaging/README.md) (which file is for whom),
  § 03, § 16, and E19 (a new section, *Adding a session to a running fleet*).

## 2026-09-30 — the stand-in question (design templates 1.5)

- **Design templates 1.5:** testing asks which code paths the real thing takes that a test's
  stand-in never exercises (a fake server, a local folder in place of a cloud service, a small file
  in place of a large one), and which test covers them against the real thing. **Re-check your own
  templates** if you copied them earlier.

## 2026-09-25 — corrections to this phase, and the guard's blind spots

Found by the re-audit that follows every phase. **Re-check anything you copied from these sections
earlier today.**

- **§ 17, empty globs:** the recommended fix was wrong. `nullglob` alone turns an empty glob into no
  arguments, so `grep` reads its standard input and prints nothing (or waits forever): the same false
  clean. Collect the files first and report a count of zero as its own result.
- **§ 17, BSD `find -size`:** units are case-specific (`c`, `k` lowercase; `M`, `G`, `T`, `P`
  uppercase), not "uppercase".
- **§ 08:** the unflushed-write example measured the client's memory, not an impossible rate; and the
  wired-versus-wireless case no longer quotes an "eight times" that compared two different tests.
- **`scripts/grep-guard.sh`: your names are now scanned in every file**, including the docs the
  generic patterns skip; the sharing chapter is no longer skipped at all (two of its lines were
  reworded so it scans clean). The self-test proves all three (66 checks). ⚠ **If you copied the
  guard, copy this version:** the old one never checked your names in two whole chapters.
- **`fleet-install-audit`:** a malformed node line (too few fields, or a blank one) is reported and
  alerts, instead of silently dropping that node from the audit.
- **§ 04:** the project tree shows `docs/peer-conversations/` (E19). **§ 20** lists E17's multi-site
  section. Two changelog lines corrected: the L4 test count, and the Codex template in L3.

## 2026-09-25 — a multi-site starter: a platform-side registry and a deploy with no site argument

- **New in E17 § 7: "When each site has its own session".** The site registry lives on the platform
  side; deploy takes no site argument and resolves the site from the repo it runs in, so a site's
  session cannot publish another site; it fails closed (an empty build would otherwise delete the
  live site); monitoring and backups are provisioned with the site. The honest limit: sessions
  running as the same OS user are protected from accidents, not from intent.
- **New `skeleton/websites/`:** `sites.conf.template`, `deploy-site.sh` and its tests (17 tests, one
  per thing the script must do or refuse; 16 planted defects, each caught by its test). The CI `tools` job runs
  them. Deliberately small: no provisioning and no container stack.

## 2026-09-25 — who maintains the public repo; what the guard cannot catch

- **New in § 19: "Who maintains the public repo".** A public repo derived from a private one
  normally shares its owner, because its author needs both. The control is the guard, not the
  separation, and the exception must be written into the rules by name, or a later session re-derives
  "one session, one repo" and refuses the work.
- **§ 19 now says what the guard cannot catch:** identifying context (a distinctive figure, date or
  phrasing), which is why derive-don't-copy and the stranger review still apply.
- **Principle 12 (§ 03), and rule 12 in `skeleton/CLAUDE.md.template` and
  `skeleton/AGENTS.md.template`:** one sentence naming that exception. **Re-check your rules file** if you publish a derived repo.

## 2026-09-25 — measuring a link honestly; the pre-flight question (design templates 1.4)

- **New in § 08: "Measuring a link honestly".** Test each layer on its own: the pure link memory to
  memory; writes flushed and larger than any write cache; reads warm and cold, labelled. A worked
  case: one link measured at about 85%, 40% and 13% of line rate, and only the first was the link.
  ⚠ A comparison is only valid between the same test.
- **Design templates 1.4:** testing asks, before an irreversible step, what must be proven healthy
  first, and whether that includes the parts you are not changing. **Re-check your own templates**
  if you copied them earlier.

## 2026-09-25 — tooling traps: command names, side-effect agents, file modes, silent checks

- **New in § 07: "Naming a new command".** A `PATH` collision runs the wrong program without an
  error. Check `PATH` on every node, the package registries, and the wrapped tool's former name.
- **New in § 07: "A command that installs a service".** Some CLIs install a background agent from
  routine commands such as `start` or `pair`; beside your own copy, that makes two instances. Fix the
  reach: a guard, a wrapper, and a check that exactly one instance runs.
- **§ 05:** a file-sync service is not a config manager (it can keep the content and drop the
  permissions), and a captured script must declare its mode in the source.
- **New in § 17: "Empty output is not a clean result".** A check that passes by printing nothing must
  prove it ran. Four shell traps that fake a clean result: `xargs` and shell functions, zsh's
  empty-glob abort, BSD `find -size` units, and zsh not word-splitting a variable. Plus: an in-place
  edit resets a file's creation time.
- **`platforms/macos.md`:** list LaunchAgents before and after running a tool's setup, start or pair
  commands.

## 2026-09-24 — discovery folders you choose

- **`fleet-nodes.conf` takes an optional fifth column: extra discovery folders** for that node
  (comma list, `~/` resolved in the node's home), searched along with `/usr/local/bin`, plus `/opt`
  on Linux. A program you placed by hand in, say, `/usr/local/lib/<you>` can now be reported as
  unregistered instead of never seen.
  - ⚠ The template carries the warning with it: add only a folder that really holds hand-placed
    programs. One full of managed scripts and shims reported 35 of 36 entries as unregistered.
  - An empty or extra field is reported as malformed, as before.
- **Fixed: Linux discovery split paths that contain a space.** It now reads `find`'s output line by
  line.
- 1 new test running the real probes; 10 planted defects, each caught at its own assertion.
- § 16 and the monitoring README describe the new column.

## 2026-09-24 — secrets as files, failures in the browser, asking the owner, status that decays

- **§ 06, the daemon recipe now leads with `LoadCredential` + `DynamicUser`.** The secret is
  read-only, there is no second copy, and the service owns no files (systemd 247+). `EnvironmentFile`
  is the fallback. The worked example now points at the relay unit that already did this.
- **New in § 06: "A secret a container reads".** A read-only file under `/run/secrets` or compose
  `secrets:`, not `environment:`, which `docker inspect` shows. Use the image's `*_FILE` variables.
  The honest scope: it is not access control.
- **Aligned:**
  - E16, `platforms/linux.md`, C6 and C7 now teach secrets as files or credentials;
  - E16's sample config and failure-email section, and the monitoring README, now describe the
    relay default, not Gatus's built-in email.
- **New in E17:**
  - "A form that breaks in the browser sends your servers nothing": zero messages is ambiguous; use
    a scheduled headless submission (*labelled: designed, not yet built in the fleet it came
    from*).
  - "Abuse on a public form: measure before you fix": 0 honeypot catches in 6,219 submissions
    ruled out every page-side fix.
- **New in § 02: "When you need the owner, ask; don't report".** Put the one required action first,
  on its own.
- **New in § 04: "Status decays".** It covers `verified <date> (<command>)` stamps, re-measuring
  before acting, and a scheduled re-check. Rule 18 in § 03 now points to it.

## 2026-09-24 — config drift: generated settings, a wedged apply, code that didn't reload (templates 1.3)

- **New in § 17: "Settings the platform owns".**
  - A generated file is changed at its source, not by hand.
  - Change the setting, not the task that delivers it.
  - Some settings live only in the platform's database.
  - Keep a registry read *live*. *Labelled: designed, not yet built in the fleet it came from.*
  - A script that changes a setting reads the result back.
- **Corrected in § 05:** an unattended apply that meets a changed file doesn't only "wait forever".
  It can also **error on every run**, applying nothing after that file (about 960 runs over 20 days,
  in one fleet). Either way one file stops sync for all. New in the same chapter:
  - app-owned files are seeded once (`create_`), with the diff as the tell;
  - check `chezmoi managed` before deleting on a managed node;
  - read a stalled queue entry by entry, because a lost execute bit shows only as `old mode` /
    `new mode` header lines.
- **New in § 09:** the mirror of "recreating is not restarting". `compose up -d` with only a mounted
  file changed reports "Running" and reloads nothing. Restart, and verify from a line only the new
  version prints.
- **`synclag` can name the sync job** (a launchd label or a systemd unit) and then also checks
  that the job's last run succeeded: a fresh fetch followed by a failed apply used to pass.
  - A unit systemd doesn't know reports "success, exit 0", so loading is checked first (measured
    on systemd 257).
  - It trusts systemd's own verdict, which honours `SuccessExitStatus=`.

  1 new test; 11 planted defects, each caught at its own assertion. One survived at first, and
  that exposed the raw exit-code comparison as wrong.
- **`platforms/windows.md`:** its TODO is filled. Define scheduled tasks from a tracked script that
  reads its registration back, because task settings live only in the scheduler. *(Corrected later:
  partly filled — the Podman headless-at-boot pattern is still to do, and the section is marked partial.)*
- **Design templates 1.2 → 1.3:** Durability asks *"is the file you are changing generated?"*.
- **Corrected in `platforms/windows.md`:** Group Policy is Pro and above only (Home has none), and the
  repair service is the likely cause of a reverted update pin, not a proven one.

## 2026-09-24 — automation runtime: time limits, a busy guard, a queue pipeline

- **New in C6: "Time limits: measure what a timeout does".** It explains how to measure a
  timeout with a throwaway run.
  - What one runtime was measured doing (n8n 2.21.7, regular mode): the run is marked canceled at
    the limit and later steps never run, but **the remote work keeps running**. Its documentation
    says the opposite.
  - So: alert on stopped statuses; assert the global cap; re-measure after upgrades.
- **New in § 14: "Serialising a pipeline without lock files".** A pipeline is busy while its fence
  holds anything, or while a running process names its in-progress path. The needle must not
  match the guard itself, and the self-match is tested from a shell inside a shell. It fails
  closed, and overlaps are detected. *Labelled: designed and deployed, not yet proven on a live
  job.*
- **New example C20: a queue pipeline.** It covers visible stages; one-move hand-offs on one
  filesystem; names fixed once on pickup; filing that never overwrites. The alerts are STALLED
  while idle, STUCK (no progress), and any failure, one check per workflow. It also covers the
  measurement traps: ctime rather than mtime, the server's clock, zero found = UNKNOWN, and a
  blind check = FAIL.
- **§ 17:** a check whose source has gone is blind, and blind is a failure, not "unknown".

## 2026-09-23 — prove each test: one planted defect per rule

- **New in § 17: "Prove each test: one planted defect per rule".** It covers:
  - the method, which needs no tool: list the rules, plant the smallest faithful defect, and
    require that rule's test to fail *at its own assertion*, then restore;
  - a surviving defect is a finding about the test;
  - the four traps, each met in practice: a bytecode cache running the previous mutant; discarded
    stderr hiding a crash; a pass that ran the wrong branch; tests that could not fail.
- § 02's "restate the end state" section now points to it for step 5, *it verifies*. The design
  templates have asked for this since 1.2.

## 2026-09-23 — what your config manager never deploys

- **New in § 16: "A fix that reaches four nodes out of five looks done".** It covers two kinds of
  file that fall behind the repo silently:
  - copies installed by hand on the node the config manager doesn't manage;
  - files it stages but cannot install, because the live path needs root.

  The remedy for both: compare the file that runs with the repo copy by checksum, and register
  hand-placed programs so discovery reports new ones. § 17 points to it from reconciliation.
- **Fixed: the `hash` check couldn't do the first case, which its own example claimed.** It read
  both files on the machine it ran on. On a node the config manager doesn't manage, the installed
  file and the repo copy are on different machines, so the example could not pass anywhere.
  - The installed side may now be `host:/path`, read over SSH.
  - An unreachable node is UNKNOWN; a missing or different file is FAIL.
  - A one-letter "host" is a drive letter, so it stays local.

  2 new tests; 9 planted defects, each caught by its own assertion.
- **Re-check:** if you copied the `hash | gateway relay | …` example, add the `host:` prefix. As
  written, it could never have passed.

## 2026-09-23 — build what was asked (design templates 1.2)

- **New in § 02: "Before building: restate the end state, and wait for every yes".** Restate the
  result the way the owner will check it (a tree, a table, a sample output). A question that
  wasn't answered is still open, so build nothing that depends on it. Add nothing that wasn't
  asked for; propose it and wait. It comes with the case that taught it: a day's work reverted.
- **Design templates 1.1 → 1.2** (short and long). Two postmortem lessons became standing prompts:
  - §1 now asks for the end state as the owner will check it;
  - testing asks for the planted defect that proves each test can fail;
  - "Open questions" changed meaning. They used to be *carried into the work*; now an open point
    **blocks** the work that depends on it.

  **Re-check:** designs you write from now on should use 1.2. Existing designs keep the version
  they were written against. That is what the field is for.

## 2026-09-23 — what the earlier corrections missed

The corrections below finish two changes that earlier entries only partly made. No code behaviour
changes. If you followed either one, re-check your setup:

- **Subnet-router "hot standby"** (E12, example catalogue): the earlier fix corrected E12's
  section 3 but left the title, intro, rationale and checklist, and the catalogue entry, still
  recommending a standby. All of them now say to retire the old host's route. Section 3 also had the
  cutover backwards. Under oldest-wins the new node cannot become primary while the old one
  advertises, so you withdraw the old route first, then verify.
- **Network-mount keeper** (B5): it read inside the share to test health and unmounted a "stale"
  mount automatically. Both are wrong. The first can hang from a scheduled job, and the second cannot
  tell *broken* from *busy*, so it kills in-flight writes. The keeper is now passive: it checks the
  mount table, mounts what is missing, and never touches a mount that is present. Detecting a hung
  mount is left to monitoring, where a timeout means unknown.
- **"A mount check does no I/O"** (E16, `platforms/macos.md`): now matches the monitoring README. The
  check never reads inside the share, but checking the mount point and the mount table can still
  block, so a check that cannot answer is unknown, not unmounted.
- **Two smaller fixes:** § 11's diagram labelled CLI permissions `[09]` (it is chapter 10), and a
  bullet in § 19's exclusion list was cut in half by another bullet.

## 2026-09-23 — navigation: every cross-reference points where it says

- **New: `scripts/check-guide-links.py`, run in CI.** It checks four things a renumbering breaks:
  relative links resolve; a numbered link label matches its target (`[14](19-sharing.md)` was
  wrong); chapter files named in plain text exist (templates cited `09-permissions.md`,
  `10-mcp.md`, `13-setup.md`); and the "Next:" reading order holds, including case studies.
- **Fixed, all 21 problems it found:** 5 mislabelled links, 6 stale chapter names in templates,
  and 10 broken or missing "Next:" links. The case-study chain now reads 03 → 03a → 03b → 04,
  05 → 05a → 05b → 06, and 17 → 17a → 17b → 18.
- **Fixed by hand:**
  - three "§ 14" references meaning monitoring (now 17);
  - two bare `guide/NN` references;
  - the 03a/05a descriptions attached to the 03b/05b links;
  - a sentence in § 12 cut in half by another bullet;
  - the README's Linux status.

  The example catalogue now explains its ID gaps.

## 2026-09-23 — `fleet-container-check`: every stack, every registry, no silent errors

- **Fixed: every non-ghcr image was looked up on Docker Hub,** so `lscr.io` and `quay.io` images
  failed. The check now speaks the standard OCI anonymous-token flow to any registry (verified live
  against Docker Hub, ghcr.io, quay.io and lscr.io).
- **Fixed: a failed check reported as current.** Errors now exit 2, and `fleet-update-check` reports
  them instead of treating exit 2 as "no updates".
- **New: `fleet-composes.conf`.** Registered stacks are checked, and discovered-but-unregistered ones
  are reported. The hard-coded `~/selfhost/compose.yaml` default is gone.
- **New: variant-aware tags** (`5.13-apache`, `mysql-v2.19.0`), **floating tags** not reported as
  behind, and `# pin: <reason>` for intentional pins.
- **Docs:** the sidecar table gains the dangerous case, an app that restarted **by itself**, which
  leaves a namespace-sharing sidecar dark with no error anywhere.

## 2026-09-23 — `fleet-update-check`: coverage you can trust

- **Fixed: gaps reported as "current".**
  - A declared method with no checker (gem, cargo, pipuser …) is now reported as **NO CHECKER**
    every run.
  - `not-audited` is reported as NOT AUDITED, instead of being treated as a method name.
  - New: `?name` records a known gap.
- **Fixed: brew was never discovered on macOS.** Its count came from padded `wc -l` output.
- **Fixed: every Windows node read as unreachable.** The probe was `ssh … true`, and a Windows SSH
  shell has no `true`. It is now `echo ok`.
- **Fixed: an offline node sent a weekly error.** It is now noted and skipped, since a laptop
  asleep is not an error.
- **Fixed: malformed rows in `fleet-nodes.conf` were silently skipped.** They are reported.
- **New: `winget` method.** Detection works over SSH (cached index; the digest says so). The parser
  follows the table's structure; a first version counted a progress-spinner line as a package.
- **New: `fleet-binaries.conf`.** Executables no package manager owns are discovered and
  reconciled: UNREGISTERED, MISSING, and `upstream` rows version-checked against GitHub.
- **New: `fleet-update-decisions.conf`.** Decisions with a reason and a revisit date; overdue ones
  are flagged.
- **Tests:** 35 in the suite (9 new for this tool).

## 2026-09-23 — Gatus alerts in your subject format: `gatus-mail-relay`

- **New: `skeleton/monitoring/gatus-mail-relay`** and a hardened systemd unit. Gatus hard-codes its
  email subject, so its `custom` provider now POSTs each alert to this localhost relay, which builds
  the subject with `fleet-mail` (`[Fleet/Alert/Apps/api] api: triggered`) and sends it.
  - The endpoint name is repeated after the bracket, because a mail client may thread while
    ignoring a leading `[tag]`.
  - A `/` or bracket in a group or name no longer costs an alert.
  - The self-test runs in CI.
- **Changed: `gatus-config.yaml.template` alerts through the relay by default.** Gatus's own
  `email` provider remains as a commented alternative. `gatus.env.template` gains `MAIL_FROM`,
  `MAIL_TO` and an optional `SUBJECT_TAG`. The drop-in is only for the alternative. The
  `Metrics/dashboards` endpoint is renamed `Dashboards`.
- **Docs:** install order (relay first, so no alert finds it absent), and how to watch the relay
  from another node.

## 2026-09-23 — `fleet-local-check`: three states, and two new check types

- **Changed: every check has three outcomes, OK, FAIL or UNKNOWN,** as guide § 17 teaches.
  - A timeout or an unreadable mount table is UNKNOWN. It keeps the previous state and sends no
    mail. Four in a row become a FAIL worded as blindness.
  - Mount checks retry before concluding.
  - `command` checks can exit 3 to mean "could not determine" (the Nagios convention).
  - Your state file is migrated automatically.
- **Fixed:** a malformed config line was silently skipped. It is now reported as a failing check.
- **New: `hash`** (an installed file must match its reference copy) and **`synclag`** (the last
  successful fetch must be recent). These watch what a config manager doesn't: a script installed
  by hand on a node it doesn't manage, and a sync that has quietly stopped.
- **Tests:** 26, including in-process probe classification; 7 mutants caught.

## 2026-09-23 — rules, presets and practices agree with the guide

**If you seeded a repo from `CLAUDE.md.template` or `AGENTS.md.template`, compare your Rules section
with the new template.** Rule numbers changed.

- **Changed: the rules templates now number rules 1–18 exactly as `guide/03-governance-rules.md`
  does, with the same titles.** They had 12 rules, numbered differently: "Rule 7" meant symmetry
  in the guide but deferral in the template. The six missing principles (updates, one plan/one
  owner, postmortems, the design pass, stateful services, exposure, evidence-or-doubt) are added.
  Your own rules start at 19. CI (`scripts/check-rules-templates.py`) keeps them in sync.
- **Changed: principle 1 covers writes outside the repo.** Any overwrite there counts, and the AI
  CLI's live settings change only through the config manager.
- **Fixed: permission presets that were less safe than described.**
  - `cautious` ("reads only") allowed `find` (`-delete`).
  - `standard` and `trusting` allowed `sed` and `awk` (which write), and `trusting` allowed
    `git branch` (`-D`).
  - `standard` allowed unscoped `Edit`.
  - `/tmp/*` meant `~/.claude/tmp/*`. It is now `//tmp/**`.
  - `.env` was denied only at the repo root.
- **Fixed:** the design-practice rule D8 now mirrors the postmortem rule R8 (no back-dated design
  for work already under way). The template-version stamps now match the rules' revision logs
  (1.1, 1.2). The concepts diagram names the real design templates. `AGENTS.md` counts were
  corrected, as were two wrong rule citations (§ 02, § 14). A sentence in § 10 was cut in half by
  another paragraph.

## 2026-09-23 — setup works for a new user

- **Fixed: `bootstrap.sh` was not executable** (`./bootstrap.sh` gave *Permission denied*).
- **Fixed: `bootstrap.sh` could damage or skip an existing repo.**
  - It re-cloned over a clone you had made by hand, and aborted.
  - It never seeded with `--no-create-repo`.
  - It **overwrote** an existing repo's `CLAUDE.md`, `PROJECTS.md` and the other seeded files.
  - Now it uses an existing clone as-is (`--no-create-repo --dir <clone>`), refuses a non-empty
    non-git directory, **never overwrites a file**, and lists what it kept.
  - It no longer falls back to your git *display name* as your username.
- **Changed: `bootstrap.sh` also seeds the design + postmortem practice** and the onboarding
  project's own design doc and postmortem draft, as principles 14–15 require.
- **Docs: `--yes` answers yes to installs and repo creation.** The header used to claim those
  always ask. Guide 18's Tiers 1 and 2 now describe what actually ships:
  - Tier 1 is by hand, since no `.chezmoi.toml.tmpl` ships.
  - Tier 2 creates and seeds your repo. It does not set up SSH keys or the mesh.
- **Fixed: `install-tooling.sh.template`.** Its default role never matched its own `case`, and it
  reinstalled any tool whose command differs from its package (`ripgrep` → `rg`). Use
  `package:command`.
- **Docs fixes:**
  - The monitoring README now creates `/etc/gatus` and shows a minimal, hardened `gatus.service`.
  - `platforms/linux.md` and the monitoring README no longer claim systemd units ship.
  - The README no longer points at a dashboard starter that does not exist.
  - `enable-repo-index.sh` no longer claims to commit.

## 2026-09-23 — corrections: six things this guide taught that were wrong

No code behaviour changes. If you followed any of these, re-check your setup:

- **Gatus's subject** (E16, monitoring README, § 17): it is `<group>/<name>: Alert triggered`, with no
  brackets, not `[<group>/<name>] …`. New advice: route it through a localhost relay into your own
  mailer, or add a second filter. Test in the client you read, because clients may group alerts that
  differ only inside the leading `[tag]`.
- **Subnet-router "hot standby"** (E12): under oldest-wins primary selection, the old gateway takes
  the route back at the first re-election, silently. Retire its route instead, and assert the role.
- **Automation-runtime deploys** (C6): a public-API `PUT` on an active workflow *publishes*. Only a
  database edit or a restart leaves the pointer alone. New traps: settings aren't versioned, and the
  stored timestamp format matters.
- **Windows updates** (windows.md, E16, `fleet-update-check`): *detecting* works over SSH. Only
  *installing* needs elevation.
- **Windows Update pinned to manual** (windows.md): the OS repairs this. Verify the scripts' own
  result, check the live values on a schedule, and set no-auto-restart-with-logged-on-users.
- **"`mount` checks do no I/O, reliable everywhere"** (monitoring README, `fleet-local-check`): false.
  The mount point and table both touch the network, so a failure can mean *could not determine*.

## 2026-09-23 — the monitoring tools' alert mail works again

**If you installed `skeleton/monitoring/`, re-run `bootstrap-monitoring.sh` (or copy the four tools),
then send yourself a test:** `fleet-mail --kind Report --source Test --text "hello" --body "it works"`.

- **Fixed: every real alert from `fleet-local-check`, `fleet-install-audit` and `fleet-update-check`
  crashed.** An undefined name (`SUBJECT_PREFIX`) sat on the send line. `--dry-run` never reaches
  that line, so the quick start could not show it. Two of the tools saved their state before the
  crash, so those alerts were lost for good.
- **Changed: `fleet-mail` is the one owner of the subject format.**
  - New: `--kind Alert|Report|Digest --source <Source> --text "…"`.
  - A pre-built `--subject` must already match `[<Tag>/…] text`, or it is **refused** (exit 2).
    `fleet-mail -s "test"`-style calls no longer send; use `--kind/--source/--text`.
  - New: `--dry-run` (prints the subject and body; needs no credentials).
  - Your tag: `SUBJECT_TAG` in `mail.env` or `$FLEET_SUBJECT_TAG`; the default is `Fleet`. The old
    `FLEET_SUBJECT_PREFIX` form is still accepted.
  - Usage and config errors now exit 2, as documented.
- **Changed: alerts are no longer lost.**
  - `fleet-local-check` now also mails when a check is failing on its **first** run (a new check,
    or a lost state file).
  - `fleet-local-check` and `fleet-install-audit` save state only **after** the email is sent. A
    failed send exits 3, and the next run retries.
- **Changed: `fleet-update-check`'s default mailer** is `~/.local/bin/fleet-mail`, like the others.
- **New: `skeleton/monitoring/tests/`** (17 tests, stdlib only), which drive the real send path
  through a fake mailer. **New: CI `tools` workflow:** `pyflakes`, the tests, and `bash -n`.
- **Docs:** guide § 17 gains "Syntax-checked is not correct" and "build every subject in one place".

## 2026-09-23 — the leak guard works again, on every platform

**If you copied `scripts/grep-guard.sh` or the pre-commit hook, replace both and run
`scripts/grep-guard.sh --self-test`.**

- **Fixed: on macOS the guard caught only home paths.** `git grep -E` there ignores `\b`, and most
  patterns used it, so private IPs, emails and secret assignments all passed. The patterns are now
  portable POSIX ERE with no `\b`.
- **Fixed:** the `10.x.x.x` pattern could never match on any platform. A scan *error* was treated as
  clean; it now fails closed (exit 2). The hook now scans the **index** (`--staged`), so a leak that
  was staged and then edited away can no longer slip through. `pre-commit.hook` is now executable,
  so the symlink install works.
- **New: `--self-test`.** It plants one leak of each shape, **one per file**, and proves each is
  caught, in both modes. The hook and CI run it before scanning, so a guard that stops matching
  blocks the commit or build instead of reporting clean.
- **New: a local list of your names** (`.grep-guard.local`, gitignored; or `$GREP_GUARD_LOCAL`). It
  is mandatory once you set `git config --local grepguard.requireLocal true`.
- **New patterns:** the 172.16/12 range, the CGNAT/tailnet range (narrowed to 100.64/10), tailnet
  hostnames, unquoted `*_KEY=`-style values, and common token prefixes.
- **Docs:** [`guide/19-sharing.md`](guide/19-sharing.md) now lists what the guard actually checks,
  including what it does **not** detect (arbitrary high-entropy strings).
