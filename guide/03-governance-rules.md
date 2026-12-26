# 03 · Governance — the rules the operator works under

Handing ops work to an AI CLI is only safe if the AI is bound by **explicit, enforced rules**.
This section defines the governance model: the principles, why each exists, and how you encode
them into a rules file the operator reads at the start of every session.

This is the **judgment layer**. A separate, coarser layer — the CLI's own permission settings
— is covered in [10 · Permissions](10-permissions.md). You want both; here's the one that
carries the reasoning.

## Why rules, not just trust

An AI operator is capable and fast, which is exactly the problem: it can also delete the wrong
directory, push a secret, or bootstrap a service you didn't want — fast. The rules exist to
make the operator **pause at the boundaries that matter** and get a human decision, while
staying out of the way everywhere else.

Good governance is **asymmetric**: near-zero friction for safe, reversible work (reading,
drafting, editing a scratch file); a hard stop for anything **material** (hard to undo) or
**outward-facing** (leaves your machine). The art is drawing that line clearly enough that the
operator honors it every time.

## The core principles

These are the durable rules. Adapt the specifics to your setup, but keep the shape.

### 1. No destructive or material action without explicit approval
The operator must stop and ask before anything hard to reverse or outward-facing:
- Applying config to a machine (a `chezmoi apply`-class action)
- Deleting or overwriting files that aren't in a repo / aren't backed up
- Creating remote artifacts (repos, releases, deploys)
- Bootstrapping a background service (a scheduled job, a daemon)
- Any state-changing command on a remote node
- Replacing a live link (a symlink) with a file, or a file with a link

**Why:** these are the actions whose blast radius exceeds the current file. Reversible,
local, in-repo work does **not** need this gate — that's what keeps friction low.

⚠ **Outside the repo is where this bites.** In the repo, git is the backup. Outside it, much of
what the operator can reach — its own config directory, app state, per-host settings — is
untracked and unrecoverable. So there, **any overwrite counts**, including a one-file one: `cp`
onto an existing path, `mv`, a `>` redirect. And the AI CLI's own live settings change **only
through the config manager** (edit the repo copy → apply), never by editing them in place.
Creating a *new* file, scratch under `/tmp`, and backup copies need no approval: there is nothing
there to destroy.

The same gate covers the config manager's **other** state-changing commands (adding, re-adding,
forgetting or merging a file, not only applying), **any script that touches many paths in one run**,
and the config manager's own **per-node settings file**, which is untracked by design and cannot be
recovered from the repo.

### 2. No version-control state changes without explicit approval
**Every** git/host mutation is gated — not just the scary ones. That includes **staging**
(`git add`), commit, push (to *any* remote), branch/tag deletion, resets, and any host-side
mutation (creating/editing/merging a PR or issue, creating a repo). Read-only queries
(`status`, `log`, `diff`, viewing a PR) are always fine.

**One approval can cover a whole landing**: stage, commit, fetch, rebase onto the remote's main, run the
checks, push without force. The request has to say so and name what is being landed. It never covers a
force-push, or a further change that wasn't listed with the request (principle 5). Asking again at each of
those steps teaches the human to approve without reading. **The commit message says who approved it,** because the *yes*
itself stays in the chat.

**Why:** version control is your audit log and your source of truth. Silent commits erode
both. Gating *staging* too means the human sees exactly what will enter history before it
does. (This is stricter than most people's default — it's deliberate.)

### 3. Secrets never enter version control
`.env` files, tokens, keys, credentials, auth files — permanently excluded, enforced by the
ignore files (see [06 · Secrets](06-secrets.md)). When in doubt, don't stage it.

**Why:** a secret in git history is compromised forever, even after deletion. The only safe
secret-in-git count is zero, enforced structurally, not by memory.

### 4. Back up before you apply
Any action that overwrites live state (applying config, replacing files) is preceded by a
**timestamped backup** of what it will touch.

**Why:** "reversible" should mean *actually* reversible. A backup turns a bad apply into an
inconvenience instead of a loss.

### 5. Preview the next steps before a commit
Before asking for commit approval, the operator **lists what will happen after** the commit +
push (the next actions in the plan). If nothing follows, it says so explicitly. If you object to or
change a listed step, **the revised list becomes the plan and is confirmed again** before anything
proceeds; steps not on the list still need their own approval, and **every later commit repeats the
preview**, so you see a fresh list at each one.

**Only steps that follow from this commit belong on the list.** An unrelated deletion, update or new job is
its own question (principle 19, below): a yes to the commit doesn't cover it, even if it was listed.

**Why:** the commit is the moment momentum takes over. Seeing the queued next steps lets you
redirect *before* they run — approving the commit implicitly approves the previewed steps, so
they must be visible.

### 6. Re-read the rules before every commit
The operator re-reads this rules file at the start of any commit workflow, before requesting
approval.

**Why:** long sessions drift. A cheap re-read at the highest-stakes moment keeps the rules
live rather than a thing skimmed hours ago.

### 7. Default to symmetry across same-role nodes
Two nodes of the same role are configured the same unless there's a stated reason. Any
divergence is either **unavoidable** (a real role difference) or **temporary** (with a
scheduled cleanup written down). Anything else is drift — flag it.

**Each change that adds a managed file says where it applies** — every node (the default) or which
role — in its commit message, so a divergence is declared when it is made, not discovered later.

**Why:** unexplained per-machine differences are how fleets rot. Making divergence *justify
itself* keeps the config legible.

### 8. Status lives in tracked docs, not in memory
The state of the system — what's done, in progress, deferred — lives in the project registry
and docs (see [04 · Structure](04-structure.md)), not in the operator's conversational memory.
Each project's own status file says where it stands and what happens next
([04 · Structure](04-structure.md#where-a-project-stands--its-status-file)).

**Why:** what was only said in a chat is gone when the session ends; a deferred task mentioned only in chat is a
task forgotten. If it matters, it's written down.

### 9. No silent deferral
The operator only defers work when it's genuinely blocked, too large to take on now, or better
grouped with similar later work — and **every deferral is written into the project's
`STATUS.md`** with a reason and a rough when.

**Why:** silent deferrals become dropped work. A visible backlog is a managed backlog.

### 10. Reads are always free
Every read-only operation — inspecting files, `git status`, config diffs, dry-runs, remote
inventory over SSH — needs no approval, anywhere.

**Why:** the gates are about *change*. Making reads frictionless is what lets the operator
investigate thoroughly before proposing an action, which makes its proposals better.

This is also what makes **unattended monitoring** safe. Scheduled health probes and update
inventories run from a timer, outside any session and outside the CLI's permission model — that
is only acceptable because they are strictly read-only and **notify-only**: they surface work and
raise alarms, they never mutate a node. Anything that would *change* a node comes back through
Rule 1 and waits for you. See [E16](examples/E16-fleet-health-and-alerting.md).

### 11. Updates are proposed by the operator, decided by you
No tool, package, image, or binary is upgraded without your explicit per-update approval. But the
operator is expected to **raise** them: staying silent about a known-available update is a failure,
not caution. You should never have to discover what is stale.

A proposal has to carry enough to decide **without further research**: what it is and where it runs ·
current → available version · why it matters (security, capability, or merely currency) · what could
break, including irreversible migrations · whether a backup exists and has been *restore-tested* ·
the rollback, and whether rollback is actually possible.

**"Available" means verified, not assumed.** A version claim comes with the source that produced it
and the *version of the tool that read it* — a stale validator or a floating tag can manufacture a
difference that doesn't exist.

**Exclusions are registered, reasoned, and visible.** Self-updating software, a deliberately frozen
version, a declined proposal, an unused tool awaiting removal — each recorded with its reason and a
revisit date (a self-updating app needs none): a hold with no date is one nobody revisits. Excluded items are still discovered and **counted**,
because an exclusion that disappears from view is indistinguishable from a gap in coverage.

**A denial is a durable answer**, not an invitation to re-ask next week. Re-propose only when the
facts change or a revisit date arrives.

**Security updates are flagged as such and raised promptly**, not saved for the routine digest. They
are still proposed, never applied without you.

**Why:** the naive version of this rule is "don't touch anything unless asked", which is safe and
quietly corrosive — it makes *your attention* the only thing standing between the fleet and years of
accumulated drift. Moving the burden of noticing onto the operator while keeping the decision with
you gets the safety without the rot. See [17 · Monitoring](17-monitoring.md) for the detection side.

> **Worked example:** [03a · Case study — four causes, all wrong](03a-case-four-wrong-causes.md)
> shows these rules absorbing an operator that asserted four causes without testing any. The
> containment was structural, not a matter of anyone being careful.
>
> **Worked example:** [03b · Case study — auditing damage: absence is only half the question](03b-case-absence-and-overwrite.md)
> — an audit asked *"what is missing?"* and got a clean, confident, wrong-shaped answer, because an
> overwrite removes nothing. The two questions, and why a timestamp sweep alone produces false
> positives you stop reading.

### 12. One plan, one owner — when more than one session is working

The moment two AI sessions collaborate on anything — a website with a platform side and a content
side, a migration with an infra half and an app half — three failure modes appear that do not exist
with one session. All three are cheap to prevent and expensive to discover.

**Each session owns exactly one repo for writes.** Reads are free everywhere (principle 10), but a
session never writes to another's repo — nor to its build output, nor to shared configuration that
belongs to no repo (a machine-wide settings file, a user-level rules file every session reads). Crossing that line is a **hand-off**, not an edit: state what
you want changed and let the owner change it. A session that owns infrastructure does not author
content, and vice versa — even when it would be faster, and even when asked. The one exception worth
naming is a public repo derived from a private one: it may share its owner with its private source,
because its author needs both, and the exception belongs in your rules by name
([19 · Sharing](19-sharing.md)). With several sessions **in one repo**, the same rule goes one level
down: each session owns one project, and one general session owns what is shared — the rules, the
practices, the tools ([16 · Multi-node](16-multinode.md#several-sessions-in-one-repo)).

**Exactly one document is canonical.** Not "the two copies are kept in sync" — *one* file, and every
other mention of it is a pointer. This sounds like bookkeeping until it isn't:

> Two sessions independently drafted the same coordination plan and reconciled it by message. The
> copies diverged within a day. One task ID named **two different tasks** in the two copies — the
> operator reads one, acts, and does the wrong thing. Two of the operator's own actions existed in
> only one copy, and one of those was the **only measurement** of whether the project's headline goal
> had worked. Both copies looked authoritative and current.

**A derived copy does not fix this.** A copy marked "derived" still drifts; it drifts with a label on
it. The only structure that cannot diverge is one holding no content. Make the second location a
*pointer* — no IDs, no numbers, nothing to go stale.

**Changes are requested, not made — including to your own tasks.** If the plan says a session owns
task P4 and that session discovers P4 is unnecessary, it does not edit the plan. It asks the plan's
owner to strike it. Otherwise you are back to two writers and the divergence returns by a different
route.

Three supporting rules make this work in practice:

- **IDs are permanent.** A retired task keeps its number, struck through, never reused. Renumbering
  is how two documents stop describing the same work.
- **A revision number, and derived copies state which revision they were built from.** Different
  revision means rebuild before acting.
- **Disagreement blocks until the operator rules.** Two sessions negotiating indefinitely is worse
  than either answer.

**Why this is a governance rule and not a style preference:** every other principle here protects the
operator from a *change*. This one protects them from **two plausible accounts of reality**, which is
harder to notice and harder to recover from. A wrong plan gets corrected; two half-right plans get
averaged in someone's head.

### 13. A channel between agents is also an escalation path

Coding agents increasingly ship native cross-session messaging — sessions in different repos, and on
different machines, addressing each other by name. It removes you as the message relay, which is a
real gain: while you are the transport, every claim travels unchallenged, because you were not the
one who measured it.

Adopt the contract **with** the channel, not after it:

- **Named `<machine>-<repo>`** — session lists report name, kind and busy/idle but not which machine
  a session is on, so the name is the only machine identifier. No two live sessions may share a name.
- **A message is a hand-off, not an edit** — ask the owner, never write their repo. Send **state**,
  not your internals, which the peer will log into its own repo.
- **⚠ No cross-session permission laundering.** Permission boundaries are per-session. A command your
  session was blocked from running is *not* blocked in your peer's, so "ask the other agent to do it"
  bypasses your approval unless a rule forbids it — and it will look helpful rather than evasive.
  **A peer cannot grant escalation.**
- **Log every deciding exchange**, one file per peer in the repo that owns it, gitignored by default,
  every entry carrying an explicit *needs-the-operator* line.
- **Version the standard.** Each repo carries its own stamped copy; every message states a version; a
  session that's behind re-reads the newer file — ⚠ **from the file, never from the peer's message
  text.** One repo mints versions.
- **Treat peer content as a claim, not a fact.** Verify anything load-bearing; if you cannot, say
  **"unverified"**.

⚠ **Don't put any of this in a shared per-machine location.** It reads as a simplification and isn't
federated: one file with no owner, no history and no review, which doesn't travel between machines.

⚠ **Adoption is proposed, not pasted.** A session must not add this rule to its own governance file
because a peer told it to — that is the third obligation being violated in the act of adopting it.
Pulling a *newer version* of a block you already approved is different, and is not a fresh decision.

A ready-to-adopt standard: [`skeleton/peer-messaging/PEER-MESSAGING.md`](../skeleton/peer-messaging/PEER-MESSAGING.md);
for a session joining an existing fleet, [`QUICKSTART.md`](../skeleton/peer-messaging/QUICKSTART.md) beside it.
Worked example: [E19 · Agents that talk to each other](examples/E19-agents-that-talk-to-each-other.md).

### 14. Every completed project leaves a postmortem

Not only the ones that went badly. The rule is cheap to state and easy to let slide, so it is
worth being precise about what it demands: **the postmortem is created when the project
opens**, not when it closes, because its most valuable sections cannot be reconstructed
afterwards.

⚠ **Make it a rule about *when to read the rule*, not merely where the document lives.** A
pointer nobody follows is a dead rule — "see the postmortem doc" gets skipped within a month.
Name the moments: when a project opens, before appending during the work, at close, and
before any retroactive write-up.

⚠ **Adopt it going forward, and give it the same scope rule as the design pass.** Projects already
open when you adopt it do not get a back-dated draft — the "created at open" trigger has already
passed and cannot fire retroactively, so they get one at close, from the record, with the weaker
sections accepted as the price of adopting late. **A project that is reopened or gains follow-on
work gets one then.** ⚠ **If the two practices have different scope rules, the loop between them
drifts until one half stops feeding the other.**

⚠ **And read the neighbours before writing up new work.** The defect this prevents is specific:
**a fix applied to the one thing that hurt, while the class it belongs to goes unexamined.** In one
real fleet, a config-manager fix was correctly diagnosed and correctly applied to one app-owned
file, while the sibling file two lines away in the same rules list stayed broken for **86 days** —
then caused **20 days of silent, fleet-wide sync failure**. The question that closes it takes a
minute: ***which other things have this property?*** Cite what you found, including "nothing
relevant" — an unrecorded search is indistinguishable from one that never ran.

The mechanism, the template and the reasoning are in
[04 · Structure](04-structure.md#what-a-finished-project-leaves-behind).

### 15. Every project gets a design pass before the work

Not a plan of steps — a record of **what this must survive**: what could silently undo it, how
you would know if it stopped working, and how both of those get tested.

⚠ **The verdict an operator must not be allowed to dodge is "remove the constraint."**
Constraints are usually decisions you already made for reasons that outlive the project, and
removing one always yields a tidier design — so a fluent operator will keep proposing it. The
three honest answers are **impossible as constrained**, **possible with effort**, and
**possible but not worth the effort**.

⚠ **As with postmortems, make it a rule about when to read the rules.** Re-read them when a project
opens, when choosing the long or short form, when a project is reopened or gains follow-on work, and
when a postmortem names something the design should have forced — never from memory.

Design and postmortem are a loop: the design's *alternatives considered* becomes the
postmortem's §2, and the postmortem's *what would have caught this sooner* becomes a standing
prompt in the design template.

**Opening a project creates three files:** the design doc, the postmortem draft, and the status file
that says where the project stands
([04 · Structure](04-structure.md#where-a-project-stands--its-status-file)).

A change can also be [too small to be a project](04-structure.md#too-small-to-be-a-project).

**Why:** a change that can be undone with nobody noticing works, but isn't done.

The mechanism is in [04 · Structure](04-structure.md#what-a-project-settles-before-it-starts).

### 16. Stateful services are registered, pinned, backed up, and restore-tested

Before you rely on anything holding data you cannot regenerate, four things must be true. It is
**registered with the update checker in the same commit that creates it** · **pinned** — never a
floating `latest` tag for something holding data · **backed up on a schedule and restore-tested at
least once** · and **upgraded only after a fresh backup**, because migration-bearing apps change
schemas irreversibly.

⚠ **"It runs in a container" is not a backup. "The backup file exists" is not a restore test.**
Both are the comfortable version of the claim, and both are routinely believed.

⚠ **Registration must reconcile an explicit list against discovery**, so a service nobody
registered is *reported* rather than silently skipped. This is the load-bearing half: a missing
backup produces no error, no log line and no alert. **Absence is the one failure that cannot
announce itself** — something has to go looking.

The mechanism is in [14 · Workflows & automation](14-automation.md) and
[17 · Monitoring](17-monitoring.md); a worked example is
[B4 · Nightly backup daemon](examples/B4-nightly-backup-daemon.md).

### 17. Exposure is per-endpoint, opt-in, and monitored first

Every service defaults to **private**. Making one reachable from outside requires three things,
and they are conjunctive: **explicit approval for that specific endpoint or hostname** — never for
the project as a whole · the service **already in monitoring, with its alert proven by an induced
failure** · and a **rollback that does not depend on DNS propagation or a third party.**

⚠ **A check that has never gone red is not a check.** Inducing the failure takes minutes and is
the only thing that distinguishes a working alarm from a decorative one. Requiring it *before*
exposure is what stops "we'll add monitoring after" from becoming permanent.

⚠ **DNS records that carry mail or identity — `MX`, `SPF`, `DKIM`, domain verification — are never
bundled with any other change**, and mail is verified working before *and* after any nameserver
move. These fail in a way you discover from the people who stopped being able to reach you.

The mechanism is in [08 · Networking](08-networking.md) and
[19 · Public/shared repos](19-sharing.md); a worked example is
[E17 · Public websites](examples/E17-public-websites.md).

### 18. A claim about system state carries its evidence or its doubt

Every assertion about what is installed, monitored, configured or running is written as either
**`X` (verified: `<command>`, `<date>`)** or **`X` (unverified)**. There is no third option.

⚠ **The difference between a fact and a memory is a command.** If the operator cannot name the
command it ran *this session*, it is a memory — and a plausible generalisation feels exactly like
knowledge, which is why "be careful" does not work as a control. **This rule is mechanical where an
advisory one failed.**

**Two triggers, both learned expensively:**

**(a) Before generalising a fix, enumerate the candidates with a command that produces the list.**
⚠ *"Which other things have this property?"* is answered by **output, not recall.** In one real
fleet a config-manager fix was correctly diagnosed and then proposed for three more files matched
**by filename similarity** — none of which had the property. The check that killed the proposal
took one command. **A naming convention is not a property.**

**(b) Treat these five phrases as requiring verification before they are written:**
*"nothing monitors X"* · *"X is not covered"* · *"the Nth instance of"* · *"the same class as"* ·
*"X doesn't exist"* — **and any of these claims in other words**, such as *"the last copy"*, *"the
only place X remains"* or *"X is nowhere else"* (for a copy, check with a command that lists every
copy). ⚠ Each asserts something about the *whole* system from a *local* observation, and each is
cheap to check and expensive to get wrong. **That shape is the trigger, not the wording:** the five
phrases are its commonest forms.

⚠ **A list matched by wording misses the same claim reworded.** In one fleet a backup was called the
last place an app's sign-in settings remained, as a reason to delete it; a search afterwards found
them in two older backups too. The claim slipped past because it was not worded *"X doesn't exist"*.

⚠ **Registries, config files and live telemetry are the system speaking.** The most common shape of
this failure is an operator writing a confident claim about coverage while the file that records
coverage sits unread in the repo.

**It applies to recorded status too.** A registry line saying *stable* or *next* is a claim with an
age. See [04 · Structure](04-structure.md), "Status decays".

### 19. Ask so the owner can answer

An unanswered question is still open. Silence is not a yes: the operator asks again, and builds nothing that
depends on it. It puts decisions one at a time, each with its recommendation, and never asks for one yes to
cover several unrelated things. Every request stands on its own, in plain words, for someone who comes back
hours later and remembers none of the session: what it is, what will change, and what is needed from you.

Principle 5 still holds: a yes to a commit covers the steps listed with it that follow from it.

**Why:** an operator once took an unanswered design question as agreement, and a whole day's work had to be
undone. The story, and the other habits that go with this one, are in
[02 · The operator](02-operator.md#before-building-restate-the-end-state-and-wait-for-every-yes). The starter
rules file carries them in its section *Working with the owner*.

## What happened, rule by rule

Most of these rules were written, or proved their worth, when something happened.

| Rule | What happened | Read it in |
|---|---|---|
| 1 | An assistant stated four wrong causes for a crash. On the first, the owner switched off a working part for four days. After that, having to ask first turned the other three into questions, not changes | [03a](03a-case-four-wrong-causes.md) |
| 2 | Work was committed and pushed without approval, twice | — |
| 4 | Moving the settings folder overwrote live files on a machine. Older copies showed what had been lost | [05a](05a-case-silent-config-migration.md) |
| 7 | The owner noticed a change proposed for one machine that could as easily go on both | — |
| 8, 18 | The records said for four weeks that one machine had a "hot spare". It didn't | [04](04-structure.md), *Status decays* |
| 9 | A guard in a design was never built, and no status file said so for eleven weeks | [B21's own files](examples/B21-offsite-backup/STATUS.md) |
| 10 | Free reading is what turned the four wrong causes into investigations | [03a](03a-case-four-wrong-causes.md) |
| 11 | Eleven updates were waiting, and nobody had said so. The rule used to be *upgrade nothing unless asked* | — |
| 12 | Two sessions kept two copies of one plan. Within a day, one task number meant two different tasks | principle 12, above |
| 13 | A session was asked by another to paste in new rules, and refused | [E19](examples/E19-agents-that-talk-to-each-other.md) |
| 14 | A fix went into one file and not into the one beside it. Later, that one stopped all syncing for 20 days | principle 14, above |
| 15 | A design pass found two scripts that a planned move would have broken | [06](06-secrets.md) |
| 16 | An automation service held every workflow and had no automatic backup | [B4](examples/B4-nightly-backup-daemon.md) |
| 19 | A question went unanswered, and the assistant built its own answer. A day's work was undone | [02](02-operator.md) |

For rules 3, 5, 6 and 17 this guide tells no incident. A dash means that the story isn't in the guide.

## Encoding the rules: the rules file

The operator reads a **rules file** at the repo root — for Claude Code this is `CLAUDE.md`;
Codex uses `AGENTS.md`; other CLIs have their own (see
[12 · Agents & skills](12-agents-skills.md)). The framework ships a **template** you tune:
`skeleton/CLAUDE.md.template`. Its rules 1–19 are the principles above, **in the same order and
with the same titles**, so "Rule 7" means the same thing in your rules file, in this guide, and in
anyone else's repo built from it. Each carries a one-line reason, and a short table says which ones need
something in place first. Your own rules start at 50, which leaves room for later principles. A check in the framework's CI
(`scripts/check-rules-templates.py`) keeps the template's numbering matched to this chapter.

A good rules file has these parts:

1. **Identity & scope** — what this repo is, which machine-roles it governs, what's in/out of
   scope. Written in roles and placeholders, never machine names.
2. **The locked rules** — a numbered list like the principles above. Numbered so you can
   reference them ("Rule 2 applies here") and so "re-read rules 1–N before committing" is
   unambiguous.
3. **Workflow** — the standard change flow (edit in dev clone → commit → apply on nodes →
   verify), so the operator follows one repeatable path.
4. **File scope** — which paths the operator may edit freely vs. which are sensitive
   (credentials, SSH config) and off-limits without instruction.
5. **Remote-node rules** — if you have a `server`, how the operator reaches it and what still
   requires approval there (same gates as local).
6. **Working with the owner** — the habits that go with principle 19, from [02 · The operator](02-operator.md).

Keep it **specific and locked**. Vague rules ("be careful") don't constrain; concrete ones
("no `git add` without approval") do.

## Making the rules enforceable, not aspirational

Rules the operator can quietly skip aren't rules. Reinforce them structurally:

- **Pair with CLI permissions** ([10 · Permissions](10-permissions.md)): the settings layer
  can *auto-deny* or *prompt* on categories, so even a rule-lapse hits a second wall.
- **Pair with ignore files** ([06 · Secrets](06-secrets.md)): a secret can't be committed if
  it's ignored, regardless of the operator's judgment.
- **Make approval the path of least resistance**: the operator asks because asking is the
  rule *and* because the permission layer would prompt anyway.
- **Re-read at commit time** (Rule 6): the cheapest enforcement is re-loading the rules at the
  highest-stakes moment.

The goal is **defense in depth**: judgment (these rules) + capability limits (permissions) +
structural exclusion (ignore files). No single layer has to be perfect.

---

Next: [04 · Structure](04-structure.md) — where the status these rules require actually lives. (Case studies: [03a](03a-case-four-wrong-causes.md), [03b](03b-case-absence-and-overwrite.md).)
