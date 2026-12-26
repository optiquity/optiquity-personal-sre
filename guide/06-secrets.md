# 06 · Secrets — the never-in-git discipline

Secrets are the one thing that must **never** enter version control — not once, not "just
temporarily," not in history. This section defines the discipline that makes "zero secrets in
git" a structural guarantee rather than a hope, and how the operator and config manager get the
credentials they need at runtime without ever storing them.

This is governance [Rule 3](03-governance-rules.md) made concrete.

## Why zero, and why structural

A secret committed to git is **compromised permanently**. Deleting it in a later commit doesn't
help — it's in the history, in every clone, in every fork, and (if the repo is ever public) in
every scraper's cache. There is no "unpublish."

So the target isn't "few" secrets in git — it's **zero**, enforced by structure, not memory. A
human who has to *remember* not to commit a secret will eventually forget. The framework makes
the safe path the default: secrets are **excluded by the ignore files** and **supplied at
runtime from a vault**, so committing one requires actively defeating the setup rather than
simply slipping.

## What counts as a secret

Treat all of these as never-in-git:

- API keys, tokens, OAuth credentials, refresh tokens
- Passwords, passphrases, PINs
- Private SSH keys, TLS private keys, signing keys
- Cloud credential files, service-account JSON
- Container-registry / package-registry auth
- Session state that embeds any of the above
- `.env` files (they almost always contain the above)
- **SMTP / app passwords** — the credential your alerting uses to send mail. Easy to overlook
  because it feels like "just notifications", but it can send mail *as you*.

**Not** secrets (safe to version): public keys, non-sensitive config, *references* to secrets
(a variable name like `${GITHUB_TOKEN}`, not its value), and the *names* of vault entries.

## The two mechanisms

Zero-in-git rests on two independent mechanisms. Use **both** — defense in depth.

### 1. Structural exclusion (ignore files)

Your ignore files (`.gitignore` for git, plus the config manager's own ignore file) are the
**wall**. The robust pattern is **allowlist, not denylist**: for sensitive directories, ignore
everything and then explicitly un-ignore only the specific non-secret files you intend to
track.

```gitignore
# Deny-all a sensitive area, then allow only known-safe files back in:
secrets-adjacent-dir/*
# A safe file, explicitly allowed. Comments get their own line: git reads one after a pattern as part of it.
!secrets-adjacent-dir/README.md
# never add the .env, the .kdbx, the *token* files
```

Why allowlist beats denylist: a denylist (`ignore *.env`) misses the file you didn't
anticipate; an allowlist (`ignore everything, allow these three known-safe files`) fails
*closed* — a new file is excluded until you deliberately allow it. For anything near secrets,
fail closed.

Hard-exclude, everywhere and permanently:
- `**/.env`, `**/*.pem`, `**/*.key`, `**/id_*` (SSH keys), `**/*.kdbx` (vault files)
- sign-in files in your home folder (`.netrc`, `.git-credentials`, `auth.json`), and any name with
  *credential*, *token* or *secret* in it
- **the same files under your config manager's names:** chezmoi stores `~/.netrc` as `private_dot_netrc`,
  which a pattern for `.netrc` doesn't match
- credential/auth directories for your tools
- anything a tool writes that embeds a token

### 2. Runtime supply (a vault / keychain)

Config that *needs* a secret references it **by name**; the real value lives in a **secret
store** and is fetched at the moment of use:

- **Runtime secrets** (an app needs a token to run): stored in your OS keychain or a vault; the
  service reads them from there at start, or from an untracked local `.env` the app loads but
  git ignores.
- **Interactive/automation secrets** (the operator needs to log into a site): stored in a
  vault (e.g. KeePassXC, 1Password, `pass`, or the OS keychain), read **just-in-time** by a
  small helper, used, and never written to disk or logs.

In tracked config you write a **reference** — `${VAR}` or a vault-entry title — never a value.
The config manager renders the reference; the value is resolved locally, on the node, from the
store. The repo stays clean by construction.

Per-platform secret stores (Keychain, Credential Manager, libsecret/`pass`, cloud secret
managers) are covered in the spokes; the **pattern** is identical everywhere: *reference in
git, value in the store, resolve at runtime.*

### The ignore-file policy (spelled out)

The ignore files are the wall, and the policy is **allowlist / fail-closed** for anything near
secrets. Two rules:

1. **Deny broadly, allow narrowly.** For a sensitive directory, ignore everything (`dir/*`),
   then explicitly un-ignore (`!dir/known-safe-file`) only the specific files you *intend* to
   track. A file you didn't anticipate is excluded until you deliberately allow it.
2. **Hard-exclude secret shapes globally**, everywhere, permanently: `**/.env`, `**/*.pem`,
   `**/*.key`, `**/id_*`, `**/*.kdbx`, credential/auth dirs.

You maintain this in **two** ignore files — `.gitignore` (what git tracks) and your config
manager's ignore file (what it renders onto nodes). The skeleton ships both as templates
(`gitignore.template`, `chezmoiignore.template`) with the allowlist pattern and heavy inline
comments — copy and adapt. Verify the policy holds with a secret-scan before committing (below).

### Recipe: a runtime secrets file (`.env` + shell env)

For secrets a service or your shell needs at runtime (as opposed to a vault-read at the moment
of use), the concrete setup:

1. **Create a git-ignored env file.** Copy the skeleton's [`env.example`](../skeleton/env.example)
   to a real file — either
   `~/.env` (outside any repo) or a repo-local `.env` (the ignore templates already exclude
   `**/.env`). Fill in real values. **The filled file is never committed; the `env.example`
   with placeholders may be.**
2. **Load it from your shell** so tools inherit the vars. In `~/.zshenv` (zsh) or `~/.bashrc`:
   ```sh
   if [ -f "$HOME/.env" ]; then set -a; . "$HOME/.env"; set +a; fi
   ```
   (`set -a` exports everything the file defines; `set +a` turns that off again.)
3. **Reference, never inline.** In tracked config, write `${GITHUB_TOKEN}` — the config manager
   renders the reference; the value comes from the loaded env or the store at runtime.

### Recipe: a secret a *daemon* reads (not your shell)

A background service — a health checker, a scheduled job — has no shell and no session, so the
recipe above doesn't reach it. The shape that does:

1. **A dedicated env file next to the service's config**, `chmod 600` and root-owned. Not in any
   repo.
2. **Hand it to a systemd service as a credential:** `LoadCredential=<name>:<path>` makes it appear,
   read-only, at `$CREDENTIALS_DIRECTORY/<name>` for that service alone. No second copy of the secret
   exists. Pair it with `DynamicUser=yes`, so the service runs as a throwaway user that owns no files
   and can write nowhere. This needs systemd 247 or later. **Fallback:** an `EnvironmentFile=`
   drop-in, for older systemd or a program that only reads its environment. Use a drop-in rather
   than editing the shipped unit, so it survives package upgrades. Remember that an environment is
   readable by more than a file is.
3. **Commit the `.template`, never the filled file.** Ship `<placeholder>` values so the shape is
   documented and reviewable; the real one is created on the node and stays there.
4. **Split secret from non-secret.** Only the credential needs the locked file — sender and
   recipient addresses aren't secrets and can live in the versioned config as plain values.

Worked example: the alert relay in [`../skeleton/monitoring/`](../skeleton/monitoring/).
`gatus-mail-relay.service` gets the SMTP settings from `gatus.env.template` through
`LoadCredential` + `DynamicUser`. `gatus-smtp.dropin.conf` is the `EnvironmentFile=` fallback, needed
only if you use Gatus's built-in email. Narrated in [E16](examples/E16-fleet-health-and-alerting.md).

### Recipe: a secret a *container* reads

Values under a compose file's `environment:` show in `docker inspect`, and in the process's
environment, which every child process inherits and which ends up pasted into diagnostics.

**First, find everything that reads the secret where it is now.** Scripts often take a database
password straight from the container's environment with `docker exec`. Move the secret to a file and
those scripts break, a nightly backup among them, and silently if nothing checks its result: a
command run with `docker exec` gets the container's configured environment, not what its start
script exported from a file (step 3). Search every script, unit and scheduled job for the variable's
name before the move, and change them in the same step. In the source fleet the design pass
(principle 15 in [03 · Governance rules](03-governance-rules.md)) found two such scripts, the
nightly backup and the new-site generator, and the generator also wrote each new site with its
secrets in the environment.
Then:

1. **Mount the secret as a read-only file.** Bind a host file to `/run/secrets/<name>`
   (`- ./secrets/<name>:/run/secrets/<name>:ro`), or use compose's own `secrets:` section, which
   outside Swarm mounts the same way. The application reads the file. ⚠ **Check who can read it, with
   a real read, not a listing.** On Linux a bind-mounted file keeps its host owner and mode, so a
   `chmod 600` file is readable only by a container process running as that owner, usually root.
   Many images start as root and then switch to their own user (databases' first-start scripts, most
   Node apps). For those, `600` fails with a permission error. Give the file to the user the app runs
   as (`chown <its uid>`, still `600`) or to its group (`640`), rather than making it world-readable
   (standard Linux behaviour, not exercised in the source fleet). **A desktop runtime that runs
   containers inside a VM can behave differently.** On one macOS runtime, every non-root user tested
   inside the container (`nobody` included) could read a `600` host file. Compose's `uid` setting for
   a secret had no effect there either: the file showed owner `0`, not the uid asked for, so check
   whether your compose version honours it at all. A limit taken from a listing is easy to design
   around without noticing it isn't there. In that case, world-readable `644` files had been chosen to
   get past a limit that didn't exist. So test on yours: `docker exec -u <the app's user> <container>
   cat /run/secrets/<name>`. A listing shows owner and mode, not whether the read succeeds. On the
   host, keep the files in an owner-only folder (`700`), whose permissions are what protect them.

   **A health check's command line shows in `inspect` too.** A database ping that passes the root
   password with `-p` publishes it. Use a check that needs no password: `mysqladmin ping` exits 0
   against a running server even when the login is refused.
2. **Use the image's `*_FILE` variables where it has them** (for example, set `DB_PASSWORD_FILE` to `/run/secrets/db`).
   Some tools take a `file:` prefix on the variable itself instead (for example, a mesh client's auth
   key as `file:/run/secrets/authkey`). Where an image reads only environment variables, wrap its
   start: an entrypoint that reads the files into those variables, then `exec`s the image's own
   command. That keeps the values out of `inspect`, though not out of the process environment. If
   you can't wrap it, record it as a known exception rather than pretend.
3. **Know the scope.** This keeps the secret out of `inspect` output and pasted diagnostics. Whether
   it also leaves the **process environment** depends on the image: most official images implement
   `*_FILE` in their start script by reading the file and **exporting** the value before the server
   starts, so the server and its child processes still have it. Only an app that reads a file itself
   keeps it out. It is not access control: anyone who can run the container runtime's commands is
   effectively root on the host.
4. **Mounting a config file over the image's own replaces all of it.** If the app reads a config
   *file*, that file is a better home for a secret than the environment. But don't write a minimal
   one and mount it over the path the image ships. The mount replaces that file whole. The app may
   still fill in defaults it keeps elsewhere, but whatever the image's file set (its URL, server,
   mail, logging, paths) is gone without a word. Generate yours from the image's copy (`docker run
   --rm --entrypoint cat <image> <path>`, then add the secret) with a script, so the secret stays
   out of tracked files and a newer image's settings come along the next time you generate it. Seen
   in the source fleet: with its config generated from the image's copy, a blog kept logging to a
   file, a setting only the image's file carried.
5. **Keep one source and derive the files.** Write the values once (the git-ignored env file) and
   have a script render the per-container files with their modes. A second hand-kept copy is a
   rotation that updates one place and not the other. Rotate by editing the source, re-rendering
   and recreating the container, and say in the script's header that hand edits to the output are
   overwritten.
6. **Make leaking back loud.** A scheduled check that scans every container's configuration by
   *name* turns a regression into an alert: a secret-shaped variable (`PASS`, `SECRET`, `TOKEN`,
   `KEY`, any case) that carries a value, or a `-p…` argument in a health check. Exempt the `*_FILE`
   names and `file:` values. The alert names the container and the variable, **never the value**.
   Prove the check by starting a throwaway container with a planted `TEST_PASSWORD=x` and watching
   it go red.

**Seen working, with one part not yet exercised.** In the source fleet this recipe now covers a
whole website stack of about a dozen containers: a database, the apps that use it, and their mesh
sidecars. Each container was moved one at a time and checked by function, after a fresh backup
whose restore was tested. That backup came first because the database is recreated under every app
that uses it. Since the move:
- a names-only scan of `docker inspect` finds no secret in any container;
- the database's health check carries no password;
- the leak check went red on a planted container, named the variable without its value, and then
  sent the all-clear;
- the backup reads the password from its file: run by hand first, then on its own schedule, every
  part logging success.

**Not yet exercised:** a mesh sidecar reading its auth key from the file. A sidecar with saved state
never reads its key, so this is proven only when one loses that state.

> `~/.zshenv` itself is a dotfile you may config-manage — but it should only ever *load* the
> secrets file, never *contain* secrets. Keep the split: env file = values (git-ignored);
> shell rc = the one line that loads it (trackable).

High-value or interactive secrets still belong in the **vault/keychain** (read just-in-time via
the helper pattern below), not a flat env file — an env file is for convenience vars and things
a service reads at startup.

## Credentials that live on a node

Vaults cover secrets *you* fetch. A different problem is the credential a **node** needs to hold — the
token its config manager uses to pull, the key a backup job authenticates with. Nobody is at the
keyboard when those are used, so "prompt the human" is not an option.

**Where it goes matters more than people assume.** Most guides reach for the credential helper that
writes a **plaintext file**, because it is the one that always works. Prefer a store that encrypts
against the user account — but expect the *good* option to be the one that breaks first in automation:
an OS credential vault typically needs an **interactive logon session**, so it fails outright when
reached over SSH or from a service context. The usual middle ground is a file-backed store that still
uses OS-level encryption. Reach for plaintext last, deliberately, and write down why.

**Getting the secret onto the node without spreading it.** Type it at a **hidden prompt on the machine
itself** and pipe it into the credential store on **stdin** — never as a command-line argument, where
any process listing can read it, and never pasted into a chat, ticket or terminal that is being
recorded. An assistant helping you set this up should never need to see the value.

**Scope it to the job.** A node that only ever *pulls* needs read-only access to one repository. If
that machine is later compromised, the blast radius is a token that can read one repo — not one that
can push to everything.

### Assume it will expire, and make that loud

This is the part that bites, because the failure is **silent by construction**. When a config-pull
token expires:

- the node still has its last-fetched copy;
- it keeps applying that copy perfectly;
- every health check stays green;
- and it quietly stops receiving changes — for months, if nothing is watching.

Nothing breaks. The node simply stops moving, which looks identical to a node with nothing to do.
Per-node credentials **will** expire; treat that as a scheduled certainty rather than an incident, and
have each node report **two** things into your digest: whether it can still authenticate, and **how
old its fetched source is**. The second matters independently — auth can succeed while a sync job has
been failing for other reasons.

The same shape applies to any long-lived credential an unattended job depends on: a backup target, a
registry, an API key. If its expiry produces no signal, you have built a clock that stops silently.

## The vault-read helper pattern

For automation that needs credentials (the operator logging into a service, a skill fetching a
token), the framework's pattern is a small **read-only helper** that:

- Unlocks the vault **non-interactively** (its master key comes from the OS keychain, so no
  human prompt is needed for automation), and
- Fetches **only the one field requested**, at the moment it's needed, and
- **Never** writes, edits, or deletes the vault, and **never** prints the secret to logs, chat,
  or files.

Read-only-ness is deliberate: automation reads credentials, it never manages them. You add and
edit vault entries yourself, in the vault app. This keeps the blast radius of the automation
tiny — the worst it can do is *read* a secret it was already entitled to.

A concrete example skill using this pattern ships in the skeleton
([12 · Agents & skills](12-agents-skills.md)).

### Signing in to a website without the assistant seeing the password

Whatever a helper prints goes to the assistant, and so to its provider (next section). For websites, the source fleet
now has one helper that does the whole step: it reads the login from the vault, types it, submits, and prints only
*done* or *failed*. Building it showed that hiding the typing is not enough:

- **The browser tool gives the password away twice.** It repeats the text it types, and every later snapshot of the
  page shows a filled password box in plain text. So the helper passes on nothing the tool prints, and never ends with
  a box still filled: it opens the page again, or closes it.
- **Look more than once.** A page can redraw its form and put the password back.
- **Don't hand the password to the page to search for.** Parts of a page can belong to other sites. Read the boxes out,
  and compare outside the page.
- **Type only into the entry's own site,** over https, and a password only into a password box. A page that lures the
  assistant elsewhere then gets nothing.
- **If the browser tool itself fails or hangs, close the session.**
- **Have the vault reader refuse to print a secret** unless a program asks for it with an option of its own. That stops
  the accident, not intent: an assistant with your rights could use the option too.

*Tested with a real browser and made-up values. Not used on a real site yet.*

## What the assistant's provider sees

Keeping secrets out of git doesn't keep them from the assistant. **Whatever it reads goes to its provider:** files,
the output of commands, error messages. So:

- **Don't have it print secrets.** Ask a program whether a key works, or whether two values are equal, not what the
  value is. Many *show the settings* commands print passwords with the rest.
- **Deny it the folders that hold them** ([10 · Permissions](10-permissions.md)). The presets block a few common file
  names, under the current folder only. Add yours, for example `Read(~/.ssh/**)` in Claude Code. Then test it with a
  dummy file, once with the file tool and once with `cat`: a rule for one may not cover the other.
- **Know your provider's terms:** how long it keeps what it receives, and whether it trains on it.

If a secret does end up in a conversation, replace it, as you would one that reached git.

## Verifying the discipline holds

Trust, but verify — make "no secrets in git" checkable, not assumed:

- **A scan before every commit, in a private repo too.** `bootstrap.sh` puts one in your repo and has git run
  it: a commit is stopped if it has a private key in it, one of the common kinds of token, a login inside an
  address, or a setting whose name ends in password, secret or token, or in the usual kinds of key (API,
  access, private), with a value in quotes, or one with a digit in it. A value that only points to a secret
  (`${TOKEN}`, `password_command`, a template, a 1Password address) passes. To read the whole repo at any
  time: `bash scripts/grep-guard.sh --secrets`. It prints the file and line, never the secret. In a repo that
  has none, copy [`grep-guard.sh`](../scripts/grep-guard.sh) and
  [`pre-commit.hook`](../scripts/pre-commit.hook) into its `scripts/`, set `SCOPE="--secrets"` in the hook,
  run the scan once, then `ln -s ../../scripts/pre-commit.hook .git/hooks/pre-commit`. Each clone needs that
  last line.
  ⚠ It knows shapes, not secrets. A random password with nothing around it passes, and so does one with neither
  quotes nor a digit (`password: CorrectHorse`), one shorter than eight characters after `PASSWORD=`, one with
  spaces and no quotes, one on a command line (`curl -u name:password`, `mysql -p…`), one in a Mac's `.plist`, and
  a token of a service it doesn't know. The ignore list and your own eyes come first.
  A line that only looks like a secret can end with the comment `# grep-guard:allow`, once its owner has read it. (JSON
  has no comments: there, put `"//": "grep-guard:allow",` on the same line.) Every scan lists the lines that carry it.
- **More for a repo others can read.** If it is or may become public, run the same guard without
  `--secrets`, in the hook and in CI, so it also stops addresses, emails and your own names
  ([19 · Public/shared repos](19-sharing.md)).
- **Periodic history audit.** Occasionally scan the *history*, not just the working tree — a
  secret committed months ago won't show in `status`.

If a secret does reach git: treat it as **compromised** — rotate/revoke it immediately, then
scrub history (filter-repo/BFG) as cleanup. Rotation is the real fix; history-scrubbing is
hygiene, not absolution.

## The payoff

This discipline is what makes everything else safe to version and to share:

- Your private repo can hold your entire configuration **because** it holds no secrets.
- The operator can freely commit, and even a public derivative of your setup carries no risk —
  the secrets were never there to leak.
- "Is it safe to push this?" has a boring, reliable answer: **yes, there are no secrets here,
  by construction.**

That boring reliability is the whole point.

Next: [07 · Tools & requirements](07-tools-requirements.md) — the idempotent, role-aware
installer pattern that ensures each node has the tools it needs.
