# 19 · Public/shared repos — publishing without leaking

Most adopters never need this section: your setup lives in your **private repo** and stays
there. But if you want to **publish a generalized version of your framework** — as *this*
framework is published — this section is how you do it without leaking a single personal
detail. It's also the reference for how this repo's own public edition is produced.

## The two-repo split, restated

From [01 · Concepts](01-concepts.md): keep **what's private** and **what's shareable** in
**separate repos**.

- **Private repo** — your real configs, machine references, project status. Never public.
- **Public/shared repo** — a **derived, scrubbed** edition containing only the generic patterns,
  templates, and guides. No names, no paths, no accounts, no anything-yours.

The public repo is **not a filtered view** of the private one and **not a fork** — it's a
separate repo, populated by *deriving* generic content from your private patterns. Deriving (not
copying) is the safe default; the guard below is the backstop.

## Who maintains the public repo

The public repo is derived from the private one, so whoever writes it needs to read both: every
guide section and worked example is a generalisation of something that happened on the private
side. **One owner across the pair is the normal case**, not a breach of "each session owns exactly
one repo" (principle 12 in [03 · Governance rules](03-governance-rules.md)). Splitting them would
turn every guide update into a hand-off to a session that has none of the evidence.

Two things make that safe, and both have to be written down:

- **The control is the guard, not the separation.** What keeps private detail out is the
  fail-closed [grep-guard](#the-grep-guard-mechanical-enforcement), running in the pre-commit hook
  and in CI and proving itself with a self-test on every commit. Keeping two sessions apart would not
  catch a single leak the guard misses.
- **The exception is in the rules, by name.** Left unwritten, a later session re-derives the default
  from principle 12 and refuses to maintain a repo it has in fact been writing all along.

**Give it one standing maintainer, and a queue for everyone else.** When several sessions work in
the private repo, each on its own project, "each publishes its own part" sounds fair and does not
work: publishing is the last step of every project, and the last step is the one that slips. Under
that arrangement the source fleet's public repo barely moved for weeks. Now one session maintains
it. Any other session adds a row to a publish queue kept in the private repo: what is ready to
publish, and where its private record is. The maintainer derives the public text and, before
publishing, sends each live source session ([16 · Several sessions in one
repo](16-multinode.md#several-sessions-in-one-repo)) the exact claims drawn from its work, to narrow
or correct ([E19](examples/E19-agents-that-talk-to-each-other.md)). *In the first two weeks of that
arrangement the public repo took about fifty commits, against five in all of November. A count shows work,
not that nothing is missing.*

⚠ **Say plainly what the guard cannot catch.** It matches patterns: names, home paths, addresses,
emails, secret and token shapes. It cannot see **identifying context**: a distinctive figure, a date,
an unusual phrasing or a recognisable sequence of events can point at one person's setup with no
name, address or secret in it. That half is covered by deriving rather than copying (next section)
and by the stranger review in [the publish workflow](#the-publish-workflow). Present the guard as the
whole control and those two get skipped.

## The cardinal rule: derive, don't copy

**Never `cp` a file from private to public.** Copying carries personal detail by default and
relies on you to remember to scrub — which is exactly the failure mode. Instead:

- **Rewrite** each artifact into placeholders and roles as you move it. A config becomes a
  *template*; a machine name becomes a *role*; `/Users/<you>` becomes `$HOME`; your email becomes
  `<your-email>`.
- The scrub is the **act of moving**, not a cleanup pass afterward. If you find yourself
  "scrubbing a copied file," stop and rewrite it instead.

## What must never appear in the public repo

The non-negotiable exclusion list:

- **Personal identifiers** — real names, usernames, emails, account IDs, handles.
- **Machine names** — use roles (`server`, `workstation`, …), never actual hostnames.
- **Paths that reveal you** — `/Users/<name>`, `/home/<name>`; use `$HOME` or placeholders.
- **Network specifics** — real IPs, LAN subnets, tailnet names/IDs, MagicDNS names.
- **Any secret** — the entire [06 · Secrets](06-secrets.md) list, obviously; but also
  *references* that happen to embed a real value.
- **Personal skills/projects** — anything tied to *your* specific accounts or services stays
  private. Only *generic* example skills ([12](12-agents-skills.md)) go public.
- **Vault paths, backup locations, service URLs** — anything that describes *your* actual
  infrastructure.
- **Monitoring config**, which is quietly full of your topology: node inventories (SSH targets and
  hostnames), local-check configs (mount paths, service labels), and health-check configs (service
  URLs, mesh names). Publish the `.template` with `<placeholders>`; never the filled file. The
  alerting credential and the recipient address are secrets in the ordinary sense.

If you're unsure whether something is personal: it's personal. Leave it out.

## The grep-guard (mechanical enforcement)

Human diligence isn't enough for a public repo — one slip is permanent
([06 · Secrets](06-secrets.md)). So enforce the exclusion list **mechanically** with a
**grep-guard**: a script that scans the tree and **fails** if any forbidden pattern appears.

The framework ships one ([`scripts/grep-guard.sh`](../scripts/grep-guard.sh) — it guards this
repo, so it lives at the root rather than in the skeleton). It has two layers.

**Generic patterns, in the script** — they apply to everyone:

- Home paths: `/Users/<name>`, `/home/<name>`
- Private addresses: `192.168.x.x`, `10.x.x.x`, `172.16–31.x.x`, and the CGNAT range
  `100.64–127.x.x` that mesh VPNs use; tailnet hostnames (`<host>.tail<hex>.ts.net`)
- Email addresses
- Secret shapes: private keys (SSH, PGP, age), `password = "…"`-style settings in shell, TOML, JSON and YAML,
  unquoted values for names containing `API_KEY`, `SECRET`, `TOKEN` or `PASSWORD` (a generic `*_KEY=`, such as
  `SIGNING_KEY=`, is **not** caught — add a pattern if your stack uses them), `Bearer` tokens, a login inside
  an address (`postgres://<name>:<password>@<host>`) whose password has a digit in it, and the tokens of
  common services (OpenAI/Anthropic `sk-`, GitHub `ghp_`/`github_pat_`, AWS `AKIA`, Slack, Google `AIza`, npm,
  GitLab, Tailscale, Stripe, Hugging Face, Telegram)

**In a private repo, only the last group applies.** Your addresses and names belong there; a key never does.
`--secrets` keeps the secret shapes, adds `*_KEY=`, and drops the rest. It prints where a hit is and never
what it says. `bootstrap.sh` sets a new repo up that way ([06 ·
Secrets](06-secrets.md#verifying-the-discipline-holds)).

It does **not** detect arbitrary high-entropy strings. A random secret with no recognisable
shape passes, which is one more reason secrets never enter a repo in the first place
([06 · Secrets](06-secrets.md)).

**Your names, in a local file** — the machine names, usernames, tailnet ID and repo names you are
scrubbing away. One literal per line in `.grep-guard.local` at the repo root (gitignored), or at
the path in `$GREP_GUARD_LOCAL`. **Never put them in the script:** a public list of your names
publishes exactly what the guard protects. Keep the master copy in your *private* repo, where
those names already live. Make the list mandatory in your clone, so a lost file blocks commits
instead of silently weakening the guard:

```sh
git config --local grepguard.requireLocal true
```

Wire it in two places:

1. **Pre-commit hook** ([`scripts/pre-commit.hook`](../scripts/pre-commit.hook)) — scans the
   **index** (`--staged`), exactly what the commit will contain. A hit **blocks the commit**.
2. **CI check** (a GitHub Action — see [`skeleton/github/`](../skeleton/github/)) — every push/PR
   is scanned server-side, so a bypassed local hook is still caught **for the generic patterns**.
   ⚠ CI has no names list: that file is local and untracked by design, so it never reaches the server,
   and the names are checked only where the list exists — the maintainer's own clone, through the hook.

Both run **`--self-test` first.** It plants one leak of each shape — **one per file** — and
proves each is caught on that machine's git and grep. This is not ceremony. On macOS,
`git grep -E` silently ignores `\b`, and an earlier version of this guard used it in most of its
patterns. For weeks it caught only home paths, while a hand test "proved" it worked: the planted
line held a home path *and* an IP, and the home-path pattern alone flagged it. **A test with two
defects on one line proves only that one of your patterns works.**

The guard **fails closed**: a hit exits 1, and a *scan error* exits 2. An unscanned tree is not
a clean tree.

**What a clean result did not read** — every exclusion is a blind spot, so here is the whole list:
- `.git/` internals, and **the guard script itself** (it must contain the patterns it looks for) —
  skipped for the generic patterns only. **Your names are scanned in every file.**
- **The local names file** (`.grep-guard.local`), which contains the names by definition.
- **Uncommitted files that your ignore files exclude** (a committed one is read whatever `.gitignore` says), and
  **binary files**.

A whole-file exclusion for one awkward line hides every other line of that file too. When a
document needs an example that looks like a secret, reword the example — that is what this repo did
with the one line that used to keep its secrets chapter unscanned. A false positive costs you a `git` annotation; a false negative costs you a
permanent leak — so bias it toward noise.

## The publish workflow

Putting it together, publishing (or updating) the public repo:

1. **Derive/scrub** the content you're publishing — rewrite to templates, roles, placeholders.
   Never copy.
2. **Run the grep-guard** over the whole tree. **Must be clean.** Fix any hit by
   generalizing further — never by suppressing the guard.
3. **Review the diff** as if you were a stranger reading it. Would anything here identify you or
   your infrastructure? If yes, generalize it.
4. **Commit + push** — gated on your approval like any VC action ([Rule 2](03-governance-rules.md)),
   with the guard running as a pre-commit hook.
5. **Keep it private until you're satisfied.** A new public-intended repo can start **private**;
   flip it to public only once the content is complete and the guard is clean. Flipping to
   public is a deliberate, human action — not something automated.

## If something leaks anyway

Treat it like a secret leak ([06 · Secrets](06-secrets.md)):

- **A personal identifier** — it's in history now. Scrub the working tree, and for anything
  sensitive (not just a stray name), rewrite history (filter-repo/BFG) and force-push. For a
  low-sensitivity slip, a forward fix + a note may suffice — your call on the risk.
- **An actual secret** — rotate/revoke it immediately (the real fix), then scrub history.
- **Tighten the guard** so that class of leak can't recur — every incident should teach the
  guard a new pattern.

## Why this is worth the discipline

A public framework repo is only valuable if it's **trustworthy** — if adopters can read it
knowing it contains patterns, not a stranger's private life. The derive-don't-copy rule plus a
fail-closed guard makes "this repo has nothing personal in it" a **structural guarantee**, the
same way [06 · Secrets](06-secrets.md) makes "no secrets in git" structural. That guarantee is
what lets you share the work at all.

---

*This is the last chapter of the guide's main sequence; [20](20-example-projects.md) catalogues the worked examples. For platform-specific commands, see the spokes
(`platforms/`); for starter files, see `skeleton/`; to begin, see [18 · Setup](18-setup.md).*

---

Next: [20 · Example projects](20-example-projects.md) — the catalogue of worked examples.
