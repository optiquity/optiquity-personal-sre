# 10 · Permissions — bounding what the operator can do

The governance rules ([03](03-governance-rules.md)) are the operator's *judgment* layer — it
reads them and chooses to pause. This section covers the **capability** layer: the CLI's own
permission settings, which mechanically decide what runs without a prompt, what prompts, and
what's denied outright. You want **both** layers; this explains the second and how they
compose.

This is a first-class part of the framework: **permissions must be documented, explicit, and
deliberate** — never left at a tool's defaults and never silently broadened.

## Two layers, two different jobs

| Layer | What it is | Enforced by | Failure mode it prevents |
|---|---|---|---|
| **Session rules** ([03](03-governance-rules.md)) | The operator's judgment: "pause before material/VC/destructive actions." | The model reading + honoring the rules file. | The operator *choosing* to do something risky. |
| **CLI permissions** (this section) | Capability grants: which tool-calls auto-run, prompt, or are denied. | The CLI harness itself, mechanically. | A rule lapse *reaching* execution — the harness stops it. |

They are complementary. Rules can be reasoned around; permissions cannot. Permissions are
coarse (they don't understand *why*); rules supply the judgment. Together: the operator intends
to pause (rules), **and** the harness would stop it anyway if it didn't (permissions). Neither
layer has to be perfect because the other backstops it — **defense in depth**.

## The CLI permission model

Most AI coding CLIs expose a permission config (for Claude Code, a `settings.json` with a
`permissions` block of `allow` / `deny` / (ask) entries scoped to tool-calls). The framework
uses it to encode capability tiers:

- **allow** — runs with **no prompt**. Reserve for genuinely safe, reversible, local actions.
- **ask** (the default for anything not listed) — the harness **prompts** you before running.
- **deny** — **never** runs, even if asked. For categories you want structurally impossible.

Scope entries as narrowly as the CLI allows. "Allow reading files" and "allow running *any*
shell command" are worlds apart — grant the former freely, the latter almost never.

### What belongs in each bucket

**Safe to `allow` (auto-run):**
- Read-only inspection: reading files, listing, searching (`grep`/`find`-class), viewing diffs
  and status.
- Scoped writes to a throwaway area (a temp/scratch directory only).
- Read-only queries against remote nodes and services.

**Keep as `ask` (prompt):**
- Editing or writing real files (outside scratch).
- Any shell command that isn't a known read-only tool.
- Anything network-mutating, install-related, or service-related.

**Consider `deny` (never):**
- Whole-disk or credential-path access the operator should never need.
- Categories your governance rules forbid anyway (belt-and-suspenders): you can *deny* the
  capability so a rule-lapse can't reach it.
- Anything that starts a machine in the real world ([below](#anything-that-starts-a-machine-in-the-real-world)).

### Auto-approve, honestly

The appeal of "just auto-approve everything" is real — prompts are friction. But **auto-approve
is exactly where people give away safety without noticing.** The framework's guidance:

- **Auto-approve reads freely.** They change nothing, and frictionless reading makes the operator's proposals better.
  Two things to know: what is read goes to the provider ([06](06-secrets.md#what-the-assistants-provider-sees)), and
  it can hold text that gives orders ([11](11-mcp.md#what-it-reads-can-try-to-give-it-orders)).
- **Auto-approve writes only in scratch.** A scratch grant is safe, and a blanket `Write` grant
  means the operator can silently overwrite anything. ⚠ Mind the path syntax. In Claude Code rules,
  `//tmp/**` is the absolute `/tmp`, while a single leading slash (`/tmp/*`) anchors at the
  *settings file's* directory, so in your user settings it silently means `~/.claude/tmp/*`.
- **Be wary of shell allow rules.** A Bash allow rule matches everything after its prefix:
  `Bash(find *)` also allows `find . -delete`, `Bash(sed *)` allows `sed -i`, and
  `Bash(git branch *)` allows `git branch -D`, a version-control change. Claude Code already runs a
  built-in set of read-only commands without prompting, and still prompts for their write-capable
  forms. An explicit allow rule removes that protection, so the presets add almost none.
- **Never auto-approve the outward-facing/material set** — pushes, deploys, deletes, service
  bootstraps — *at the permission layer*, even if you trust the operator. These stay `ask` (or
  are gated by the rules, ideally both). The cost of one wrong auto-approved push outweighs the
  saved prompts.
- **There is usually a "dangerous mode" / skip-all-prompts flag.** Understand exactly what it
  disables before enabling it, and prefer enabling it only on a low-stakes role (e.g. a
  `workstation` where you're present) rather than an always-on `server`. Document the choice.

### Anything that starts a machine in the real world

The source fleet's assistant helps with 3D printing. It can read the printer's state, look through its camera and prepare a
file. It can't print: the owner starts every print, by hand, from the app that prepares it.

- **Every tool of its printer connection that sends something is blocked, not only the start.** Blocking just the
  starts, and letting the other controls ask first, was turned down. Heating, moving and changing settings are
  real-world actions too, and a question that comes up often gets a yes without a look.
- **Why a person:** a picture from the camera doesn't prove that the printer is clear and ready. And an assistant that has
  been misled, by a file or a web page, still can't use that connection to move anything.
- **Files on the computer ask, and reading is free.** So it stays useful.
- **To allow one more thing later,** move that one tool from *blocked* to *asks*, as a change in the repo that the owner
  approves.

As settings, with the names that your own connector's tools have:

```json
{"permissions": {"deny": ["mcp__<printer>__start_print", "mcp__<printer>__set_temperature", "mcp__<printer>__upload_file"],
                 "ask":  ["mcp__<printer>__slice_file"],
                 "allow": ["mcp__<printer>__get_status"]}}
```

A new version of a connector can bring new tools. So compare its list of tools with yours at each update, or use the
[check before each call](#a-check-before-each-call), where a tool on no list asks. The same holds for a door lock, a heater,
a pump or a robot.

## Three presets to start from

The framework ships **three permission presets** (`skeleton/settings/`) so you pick a posture
instead of hand-building one:

| Preset | Auto-runs | Prompts | Best for |
|---|---|---|---|
| **cautious** | reads only (plus the CLI's built-in read-only shell commands) | everything else (all writes, all other shell, all network) | Building trust; a new setup; a sensitive `server`. |
| **standard** | the above + scratch writes under `/tmp` | real writes, other shell, network, installs, VC, material actions | The default day-to-day posture. |
| **trusting** | the above + edits and new files **inside the working directory** | anything outside the repo, VC changes, deletes, pushes, deploys, service bootstraps | An interactive `workstation` where you're present and want flow. |

**Every preset still prompts (or denies) the outward-facing/material set.** "Trusting" trims
friction on *low-risk* actions; it never hands over the dangerous ones. That invariant is the
point — presets differ in convenience, not in whether a push can happen silently (it can't).

Pick per role: a `server` that runs unattended deserves **cautious**; a `workstation` you sit
at can run **standard** or **trusting**. Because permissions are per-machine config, the config
manager can render the right preset per role ([05 · chezmoi](05-chezmoi.md)).

**Scheduled checks live outside this model entirely.** A timer-driven health probe or update
inventory runs under launchd/systemd with no session and no CLI, so neither preset nor session
rules apply to it. That is only acceptable because such jobs are strictly **read-only and
notify-only** — they report, they never change a node. Two consequences worth stating: anything
that *would* change a node must come back through a session and Rule 1; and the credential such a
job needs (e.g. SMTP) is a host-local `chmod 600` file, not a permission grant
([06](06-secrets.md), [E16](examples/E16-fleet-health-and-alerting.md)).

## MCP servers are a permission grant too

An MCP server ([11 · MCP](11-mcp.md)) gives the operator a **new capability** — reaching GitHub,
a filesystem path, a browser, an external API. Treat enabling one exactly like a permission
grant:

- Only enable the servers a project needs; each is attack surface + capability.
- Scope them (a filesystem MCP should be limited to specific paths, not all of `$HOME`).
- Know what a server can *do* before enabling it — some are read-only, some can mutate external
  state. A GitHub MCP that can *merge PRs* is a very different grant from one that can only
  *read issues*.

The permission mindset carries over: least privilege, scoped, deliberate, documented.

## A check before each call

Settings are lists of patterns. A small program of your own can do more: give the assistant a reason, and judge what a
call would do by rules that no pattern can express. Some AI CLIs run such a program before each call and obey its
answer (in Claude Code, a `PreToolUse` hook). A short one, which looks only at the name:

```python
#!/usr/bin/env python3
"""check.py - allow, ask or refuse one tool call. Reads the call as JSON; the lists are examples."""
import json, sys

REFUSE = {"mcp__device__start": "a device must not start by itself", "mcp__device__delete": "nothing deletes files on the device"}
ALLOW = {"mcp__device__status", "mcp__device__list_files"}

try:
    tool = json.load(sys.stdin)["tool_name"]
    if tool in REFUSE:
        answer, why = "deny", REFUSE[tool]
    elif tool in ALLOW:
        answer, why = "allow", "read-only"
    else:
        answer, why = "ask", "on no list"
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                      "permissionDecision": answer, "permissionDecisionReason": f"check.py: {why}"}}))
except Exception as error:
    print(f"check.py failed, so the call is refused: {error}", file=sys.stderr)
    sys.exit(2)                                  # 2 blocks the call
```

It goes into the CLI's settings file (`settings.json`):

```json
{"hooks": {"PreToolUse": [{"matcher": "mcp__device__.*",
  "hooks": [{"type": "command", "command": "python3 <path>/check.py || exit 2"}]}]}}
```

Try it by hand first, with one name from each list and one from neither:

```sh
echo '{"tool_name": "mcp__device__start"}' | python3 check.py
```

- **A tool on no list asks.** A new tool shouldn't be free because nobody has thought of it yet. If your version also
  looks at the call's arguments (`tool_input`), let refuse beat ask, and ask beat allow.
- **A broken check must refuse everything.** In Claude Code only exit code 2 blocks a call; any other error lets it go
  on to the usual rules. A typo makes Python itself stop with 1, before the program can choose its answer. That is
  what `|| exit 2` is for. Test it: delete a closing bracket, run the whole command, and see even a read refused.
- **Keep the lists, and any on/off switch, where the assistant can't write.** One switch first sat in a folder it could
  write to. A review caught it within minutes.

⚠ **A polite refusal proves nothing.** To test one of these checks, an assistant was asked to call a forbidden tool. It
declined by itself, because its notes said the tool was off limits, so the check never ran. **Put a fake device behind
the tool that only writes down the calls it gets, tell the assistant so, and ask again.** Then look at two things: the
reason in the refusal, which should be the check's own words, and the fake device's log, which should show that no call
arrived. And run it once with the check off, to see that the call would have gone through.

*A longer version of this runs in the source fleet in front of one set of tools, with a planted defect for each of its
rules. The short one above has been tested only by feeding it calls.*

## Documenting the choice

Permissions are only trustworthy if they're **legible**. The framework requires:

- The permission preset (and any deviations) live in **tracked config**, per role — not tweaked
  ad hoc on a machine and forgotten.
- Any **broadening** (moving something from `ask` to `allow`, enabling dangerous mode, adding a
  powerful MCP) is a deliberate, noted change — ideally in a project doc explaining why.
- A periodic review: does each `allow` entry still deserve to be there? Permissions tend to
  accrete; prune them like you prune SSH edges ([08 · Networking](08-networking.md)).

The through-line with governance ([03](03-governance-rules.md)): **the rules say pause; the
permissions make sure it pauses.** Document both, and the operator is powerful *and* bounded.

Next: [11 · MCP](11-mcp.md) — configuring the external capabilities (GitHub, filesystem, and
more) the operator can use, and their trust implications.
