#!/usr/bin/env bash
# bootstrap.sh — set up YOUR private personal-SRE repo (guide/18-setup.md, Tier 2).
#
# This framework repo is a READ-ONLY REFERENCE. You do NOT work in it. bootstrap
# creates (or points you at) YOUR OWN private repo, where all your work happens —
# then hands off to an AI CLI session that resumes setup from the seeded state.
#
# What it does:
#   1. Detects your platform + checks hard-core prerequisites (offers to install).
#   2. (optional) Creates your private git repo — only if your `gh` auth can, after
#      a tell-then-ask y/N prompt. Degrades gracefully to manual steps otherwise.
#   3. Seeds your repo (UNCOMMITTED) with an ignore list that keeps secrets out of git, a
#      rules file, a project registry, a playbook, the design + postmortem practice, peer
#      messaging, a home/ folder for the settings chezmoi applies, and an onboarding "resume
#      here" doc — so your next AI CLI session picks up where this left off. It NEVER
#      overwrites a file that already exists; it reports what it kept.
#   4. Tells you to continue in the new repo with the AI CLI of your choice.
#
# Already created and cloned your repo by hand? Point --dir at the clone: bootstrap
# uses it as-is (no create, no clone) and seeds it.
#
# Everything has a default, is overridable by a flag OR an interactive prompt.
# Precedence: command-line flag > interactive prompt > default.  Nothing is
# committed or pushed. Installs and repo creation ask first — except under --yes,
# which answers YES to both (it is for scripted runs whose effect you already know).
set -euo pipefail

# ── Defaults (all overridable) ──────────────────────────────────────────────
REPO_NAME=""                 # default computed below (personal-sre)
TARGET_DIR=""                # default $HOME/Developer/<repo-name>
ROLE=""                      # default workstation
GIT_HOST="github.com"
GIT_USER=""                  # default from gh/git config
CREATE_REPO="ask"            # ask | no  (--no-create-repo => no)
ASSUME_YES=0                 # --yes => accept defaults, skip prompts
FRAMEWORK_DIR="$(cd "$(dirname "$0")" && pwd)"   # where this reference repo lives

usage() {
  cat <<EOF
bootstrap.sh — set up your own private personal-SRE repo from this framework.

USAGE:
  ./bootstrap.sh [options]

OPTIONS (all optional; each has a default and can also be entered when prompted):
  --repo-name <name>   Name of your private repo            (default: personal-sre)
  --dir <path>         Where to create/clone it locally     (default: \$HOME/Developer/<repo-name>)
  --role <role>        This node's role                     (default: workstation)
                       one of: workstation | server | nas | windows-node | <your own>
  --git-host <host>    Git host                             (default: github.com)
  --git-user <user>    Your git username                    (default: from gh/git config)
  --no-create-repo     Don't create a remote repo; print manual steps instead
  --yes                Non-interactive: accept all defaults AND answer yes to the
                       install and repo-creation questions (read what it will do first)
  -h, --help           Show this help and exit

EXAMPLES:
  ./bootstrap.sh
  ./bootstrap.sh --repo-name my-sre --dir ~/code/my-sre --role server
  ./bootstrap.sh --yes            # accept every default; also says yes to installs + repo creation
  ./bootstrap.sh --no-create-repo --dir ~/code/my-sre   # seed a repo you already cloned

NOTE: This framework repo is a read-only reference — you never edit or commit to
it. bootstrap sets up YOUR repo; your work happens there. Nothing is committed by
this script; it seeds files uncommitted and hands off to your AI CLI.
EOF
}

# ── Parse flags ─────────────────────────────────────────────────────────────
while [ $# -gt 0 ]; do
  case "$1" in
    --repo-name) REPO_NAME="$2"; shift 2 ;;
    --dir)       TARGET_DIR="$2"; shift 2 ;;
    --role)      ROLE="$2"; shift 2 ;;
    --git-host)  GIT_HOST="$2"; shift 2 ;;
    --git-user)  GIT_USER="$2"; shift 2 ;;
    --no-create-repo) CREATE_REPO="no"; shift ;;
    --yes|-y)    ASSUME_YES=1; shift ;;
    -h|--help)   usage; exit 0 ;;
    *) echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
done

say()  { printf '\n\033[1m%s\033[0m\n' "$*"; }
info() { printf '  %s\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }
# prompt with default: prompt_default VAR "question" "default"
# If the var is already set (a flag was passed), keep it. Under --yes, take the
# default without prompting. Otherwise prompt, defaulting on empty input.
prompt_default() {
  local __var="$1" q="$2" def="$3" ans
  if [ -n "${!__var}" ]; then
    return 0                                   # already set via flag — keep it
  fi
  if [ "$ASSUME_YES" = 1 ]; then
    printf -v "$__var" '%s' "$def"
    return 0
  fi
  read -r -p "  $q [$def]: " ans
  printf -v "$__var" '%s' "${ans:-$def}"
  return 0
}
ask() {  # yes/no, default No
  local ans; [ "$ASSUME_YES" = 1 ] && return 0
  read -r -p "  $1 [y/N] " ans; [ "$ans" = y ] || [ "$ans" = Y ]
}

# ── Detect platform ─────────────────────────────────────────────────────────
case "$(uname -s 2>/dev/null)" in
  Darwin) PLATFORM=macos; SPOKE="platforms/macos.md" ;;
  Linux)  PLATFORM=linux; SPOKE="platforms/linux.md" ;;
  *)      PLATFORM=unknown; SPOKE="platforms/*.md" ;;
esac

say "Personal-SRE framework · bootstrap"
info "This reference repo: $FRAMEWORK_DIR (read-only — you won't edit it)"
info "Platform: $PLATFORM   ·   platform guide: $SPOKE"
info "Goal: set up YOUR OWN private repo where all your work will happen."

# ── 1. Hard-core prerequisites ──────────────────────────────────────────────
say "1. Checking hard-core requirements (guide/07-tools-requirements.md)…"
MISSING=()
for t in git chezmoi; do have "$t" && info "✓ $t" || { info "✗ $t (missing)"; MISSING+=("$t"); }; done
have gh   && info "✓ gh (GitHub CLI — enables repo creation below)" || info "• gh not found (optional, but needed to auto-create your repo)"
have node && info "✓ node ($(node --version 2>/dev/null))" || info "• node not found — needed by most MCP servers (guide/11); the reference AI CLI installs without it"
have claude && info "✓ claude (AI CLI)" || info "• AI CLI (Claude Code) not on PATH — install per $SPOKE; you'll also need an account/subscription"
info "• Secret store: set up per $SPOKE (Keychain / Credential Manager / libsecret / a vault) — guide/06-secrets.md"

if [ "${#MISSING[@]}" -gt 0 ]; then
  say "Missing core tools: ${MISSING[*]}"
  if [ "$PLATFORM" = macos ] && have brew; then
    ask "Install with 'brew install ${MISSING[*]}'?" && brew install "${MISSING[@]}"
  else
    info "Install ${MISSING[*]} via your package manager (see $SPOKE), then re-run."
  fi
fi

# ── 2. Resolve settings (flag > prompt > default) ───────────────────────────
say "2. Your repo settings"
: "${REPO_NAME:=}"; prompt_default REPO_NAME "Private repo name" "personal-sre"
: "${TARGET_DIR:=}"; prompt_default TARGET_DIR "Local directory for it" "$HOME/Developer/$REPO_NAME"
# Make it absolute, once, here. `read` keeps a typed "~" as it is (only the shell expands it, on a command
# line), so "~/my-sre" named a folder called "~" in the current one; and a relative path would be read
# against wherever each later step happens to run.
case "$TARGET_DIR" in
  "~")    TARGET_DIR="$HOME" ;;
  "~/"*)  TARGET_DIR="$HOME/${TARGET_DIR#"~/"}" ;;
  "~"*)   echo "✗ $TARGET_DIR: a ~user path is not supported — give the full path" >&2; exit 2 ;;
  /*)     ;;
  *)      TARGET_DIR="$PWD/$TARGET_DIR" ;;
esac
[ "$TARGET_DIR" = / ] || TARGET_DIR="${TARGET_DIR%/}"
: "${ROLE:=}"; prompt_default ROLE "This node's role" "workstation"
if [ -z "$GIT_USER" ]; then
  # Only the host's login is a username. `git config user.name` is a DISPLAY name
  # ("Ada Lovelace"), and using it here would build a wrong repo URL.
  GIT_USER="$(gh api user --jq .login 2>/dev/null || echo '')"
fi
: "${GIT_USER:=}"; prompt_default GIT_USER "Your git username" "${GIT_USER:-<your-username>}"
info "→ repo: $GIT_HOST/$GIT_USER/$REPO_NAME   dir: $TARGET_DIR   role: $ROLE"

# ── 3. Create (or point at) YOUR private repo ───────────────────────────────
say "3. Your private repo"
CAN_CREATE=0
REPO_READY=0
if [ -d "$TARGET_DIR/.git" ]; then
  # Created + cloned by hand (or by an earlier run): use it as-is. Never re-clone over it.
  info "Found an existing clone at $TARGET_DIR — using it (no create, no clone)."
  REPO_READY=1
elif [ -e "$TARGET_DIR" ] && [ -n "$(ls -A "$TARGET_DIR" 2>/dev/null)" ]; then
  info "✗ $TARGET_DIR exists, is not empty, and is not a git clone."
  info "  Choose another --dir, or clone your private repo there first, then re-run."
  exit 2
elif [ "$CREATE_REPO" = "no" ]; then
  info "Skipping repo creation (--no-create-repo)."
elif ! have gh; then
  info "gh (GitHub CLI) not installed — can't auto-create. Install it, or create the repo"
  info "manually at https://$GIT_HOST/new (PRIVATE), then re-run or clone it to $TARGET_DIR."
elif ! gh auth status >/dev/null 2>&1; then
  info "gh is installed but not authenticated. Run 'gh auth login' (grant 'repo' scope to let"
  info "bootstrap create your repo), then re-run. Or create it manually at https://$GIT_HOST/new."
else
  # Authed — check whether the token can create a repo (needs 'repo' scope).
  SCOPES="$(gh auth status 2>&1 | grep -i 'Token scopes' || true)"
  if echo "$SCOPES" | grep -qiE "'repo'|\brepo\b"; then
    CAN_CREATE=1
  else
    info "Your gh token is authenticated but may lack the 'repo' scope needed to create a repo."
    info "  Detected: ${SCOPES:-<none reported>}"
    info "  Grant it with:  gh auth refresh -h $GIT_HOST -s repo"
    info "  (More GitHub permission = more the operator can automate without asking you —"
    info "   the convenience/blast-radius trade-off; see guide/10-permissions.md.)"
    info "Falling back to manual: create a PRIVATE repo at https://$GIT_HOST/new, then re-run."
  fi
fi

if [ "$REPO_READY" = 0 ] && [ "$CAN_CREATE" = 1 ]; then
  say "Ready to create your private repo:"
  info "  • create  https://$GIT_HOST/$GIT_USER/$REPO_NAME  (PRIVATE)"
  info "  • clone it to  $TARGET_DIR"
  info "  • seed it (UNCOMMITTED) with an ignore list for secrets, your rules file, project registry"
  info "    and playbook, the open onboarding project (plan, design, postmortem), the design +"
  info "    postmortem practice, the peer-messaging standard, and home/ for the settings chezmoi applies"
  info "  Nothing is committed or pushed; the seed is left for your AI CLI to commit (with your ok)."
  if ask "Proceed?"; then
    if gh repo view "$GIT_USER/$REPO_NAME" >/dev/null 2>&1; then
      info "Repo already exists — cloning it instead of creating."
      gh repo clone "$GIT_USER/$REPO_NAME" "$TARGET_DIR"
    else
      gh repo create "$GIT_USER/$REPO_NAME" --private --clone --description "Personal-SRE (from optiquity-personal-sre framework)"
      # gh clones into ./<name>; move if the user chose a different dir
      [ -d "./$REPO_NAME/.git" ] && [ "$(cd "./$REPO_NAME" && pwd)" != "$TARGET_DIR" ] && { mkdir -p "$(dirname "$TARGET_DIR")"; mv "./$REPO_NAME" "$TARGET_DIR"; }
    fi
    REPO_READY=1
  else
    info "Skipped. You can create it later, or run with --no-create-repo for manual steps."
  fi
fi

# ── 4. Seed the repo (UNCOMMITTED) ──────────────────────────────────────────
# seed <template> <dest> [sed expressions…] — render a template into YOUR repo, but
# NEVER over a file that already exists: an existing repo's rules or registry are
# its owner's work. Anything kept is reported, so you can compare it by hand.
SEEDED=(); KEPT=(); OTHER=()
seed() {
  local src="$1" dest="$2"; shift 2
  [ -f "$src" ] || { info "✗ template missing: $src"; return 1; }
  if [ -e "$dest" ]; then KEPT+=("${dest#$TARGET_DIR/}"); return 0; fi
  mkdir -p "$(dirname "$dest")"
  if [ $# -gt 0 ]; then sed "$@" "$src" > "$dest"; else cp "$src" "$dest"; fi
  SEEDED+=("${dest#$TARGET_DIR/}")
}
if [ "$REPO_READY" = 1 ] && [ -d "$TARGET_DIR/.git" ]; then
  say "4. Seeding your repo (uncommitted; existing files are never overwritten)…"
  S="$FRAMEWORK_DIR/skeleton"
  TODAY="$(date +%Y-%m-%d)"
  FILL=(-e "s|<repo-name>|$REPO_NAME|g" -e "s|<role>|$ROLE|g")
  # The ignore list first: it is what keeps a secret out of the very first commit (guide/06).
  seed "$S/gitignore.template" "$TARGET_DIR/.gitignore"
  # chezmoi applies home/ and nothing else, so this repo's own documents never land in your home folder
  # (guide/04, "Where files live"). Only when the top of the repo holds nothing chezmoi might already be
  # applying: in a repo that is a chezmoi source at its root, the marker would make chezmoi stop seeing every
  # file it manages there (guide/05a). Any name not known to be harmless counts, `bin/` included.
  if [ ! -e "$TARGET_DIR/.chezmoiroot" ]; then
    while IFS= read -r f; do
      case "$f" in
        .chezmoi*) OTHER+=("$f") ;;
        .*) ;;                                    # chezmoi itself skips every other name that starts with a dot
        README*|LICENSE*|CONTRIBUTING*|SECURITY*|CHANGELOG*|CLAUDE.md|AGENTS.md|GEMINI.md|PROJECTS.md|PLAYBOOK.md|docs) ;;
        *) OTHER+=("$f") ;;
      esac
    done < <(ls -A "$TARGET_DIR")
    if [ "${#OTHER[@]}" = 0 ]; then
      printf 'home\n' > "$TARGET_DIR/.chezmoiroot"; SEEDED+=(".chezmoiroot")
    fi
  fi
  if [ -e "$TARGET_DIR/.chezmoiroot" ] && [ "$(head -1 "$TARGET_DIR/.chezmoiroot")" = home ]; then
    seed "$S/chezmoiignore.template" "$TARGET_DIR/home/.chezmoiignore"
  fi
  # Rules file (filled from the template):
  seed "$S/CLAUDE.md.template" "$TARGET_DIR/CLAUDE.md" \
       -e "s|<your-repo-name>|$REPO_NAME|g" -e "s|<git-host>|$GIT_HOST|g" -e "s|<git-user>|$GIT_USER|g"
  # Registry, playbook (the layered entrypoint, at the repo ROOT — guide/04), resume-here doc:
  seed "$S/onboarding/PROJECTS.md"       "$TARGET_DIR/PROJECTS.md"  "${FILL[@]}"
  seed "$S/onboarding/PLAYBOOK.md"       "$TARGET_DIR/PLAYBOOK.md"  "${FILL[@]}"
  seed "$S/onboarding/onboarding-PLAN.md" "$TARGET_DIR/docs/onboarding/PLAN.md" \
       "${FILL[@]}" -e "s|<framework-dir>|$FRAMEWORK_DIR|g" -e "s|<git-host>|$GIT_HOST|g" -e "s|<git-user>|$GIT_USER|g"
  # The design + postmortem practice (principles 14–15) and the status file: the rules and
  # templates, plus the open onboarding project's own design doc, postmortem draft and status
  # file — all three created at open, not close.
  for f in README.md RULES.md TEMPLATE-SHORT.md TEMPLATE-LONG.md; do seed "$S/design/$f" "$TARGET_DIR/docs/design/$f"; done
  for f in README.md RULES.md TEMPLATE.md; do seed "$S/postmortems/$f" "$TARGET_DIR/docs/postmortems/$f"; done
  for f in README.md RULES.md TEMPLATE.md; do seed "$S/status/$f" "$TARGET_DIR/docs/status/$f"; done
  seed "$S/design/TEMPLATE-SHORT.md" "$TARGET_DIR/docs/onboarding/DESIGN.md" \
       -e "1s|<project or thread>|onboarding|" -e "s|^opened:           <YYYY-MM-DD>|opened:           $TODAY|"
  seed "$S/postmortems/TEMPLATE.md" "$TARGET_DIR/docs/onboarding/POSTMORTEM.md" \
       -e "1s|<project or causal thread>|onboarding|" -e "s|^opened:             <YYYY-MM-DD>|opened:             $TODAY|"
  # Its Summary is the registry's onboarding line, word for word (status/RULES.md S2); the note and
  # the template's revision log (from its only line that is exactly "---") are dropped from the copy.
  seed "$S/status/TEMPLATE.md" "$TARGET_DIR/docs/onboarding/STATUS.md" \
       -e "1s|<project>|onboarding|" -e "s|^opened:        <YYYY-MM-DD>|opened:        $TODAY|" \
       -e "s|^last-updated:  <YYYY-MM-DD>|last-updated:  $TODAY|" \
       -e "s|^status:        <.*|status:        open — bootstrapped; the setup checklist is docs/onboarding/PLAN.md|" \
       -e "s|^\*\*Summary:\*\* .*|**Summary:** Finish standing up this repo (node role: <role>): first commit, config manager, secrets, permission preset.|" \
       -e "s|^- \*\*<YYYY-MM-DD>\*\* — <what is true now>.*|- **$TODAY** — seeded by \`bootstrap.sh\`; nothing committed yet (unverified: check with \`git status\`)|" \
       -e "s|^<!-- What a new session does first. One short paragraph. -->|Read \`docs/onboarding/PLAN.md\` — the checklist bootstrap left — and offer the next unchecked step.|" \
       -e "s#^| 1 | <what> | .*#| 1 | The steps in \`docs/onboarding/PLAN.md\`, in order | operator · session | — | — |#" \
       -e $'s#^| `DESIGN.md` | .*#| `PLAN.md` | open — the setup checklist |\\\n| `DESIGN.md` | draft — short form: this setup\'s decisions |#' \
       -e "s#^| \`POSTMORTEM.md\` | .*#| \`POSTMORTEM.md\` | draft |#" \
       -e '/^> \*\*Created when the project opens\*\*/,/^> In the copy, delete this note/{/^> In the copy/N;d;}' \
       -e '/^---$/,$d' "${FILL[@]}"
  # Peer messaging. See skeleton/peer-messaging/PEER-MESSAGING.md §2.
  #   docs/peer-messaging/     the standard -- TRACKED (peers bootstrap from it)
  #   docs/peer-conversations/ the logs -- IGNORED
  seed "$S/peer-messaging/PEER-MESSAGING.md" "$TARGET_DIR/docs/peer-messaging/PEER-MESSAGING.md"
  mkdir -p "$TARGET_DIR/docs/peer-conversations"
  if ! grep -qxF 'docs/peer-conversations/' "$TARGET_DIR/.gitignore" 2>/dev/null; then   # never append twice
    {
      printf '\n# Peer-conversation logs: one file per peer, GITIGNORED BY DEFAULT.\n'
      printf '# A repo can become public and git history keeps what you committed.\n'
      printf '# Track them deliberately (remove this line) or not at all.\n'
      printf '# The STANDARD is not here -- it is tracked at docs/peer-messaging/.\n'
      printf 'docs/peer-conversations/\n'
    } >> "$TARGET_DIR/.gitignore"
    SEEDED+=(".gitignore (peer-conversations line)")
  fi
  if [ "${#SEEDED[@]}" -gt 0 ]; then
    info "✓ Seeded (uncommitted):"; for f in "${SEEDED[@]}"; do info "    $f"; done
  fi
  if [ "${#KEPT[@]}" -gt 0 ]; then
    info "• Kept as-is (already existed — compare with $S by hand if you want the template):"
    for f in "${KEPT[@]}"; do info "    $f"; done
  fi
  if [ "${#OTHER[@]}" -gt 0 ]; then
    info "⚠ home/ and .chezmoiroot were NOT added, because the top of this repo already holds: ${OTHER[*]}"
    info "    If chezmoi applies this repo: leave it so. Adding them would make chezmoi stop managing those files"
    info "    (guide/05a). List this repo's own documents in its .chezmoiignore, or chezmoi copies them into your"
    info "    home folder: CLAUDE.md, PROJECTS.md, PLAYBOOK.md, docs/**"
    info "    If chezmoi does not use it yet: put the one word home in a file named .chezmoiroot, and copy"
    info "    $S/chezmoiignore.template to home/.chezmoiignore"
  fi
  # A .gitignore that was already there is kept, whatever it says: so say what it lets through. And an ignore
  # list never removes what is committed already: so look for that too.
  OPEN=()
  for f in .env .netrc .git-credentials .npmrc .ssh/work_key id_ed25519 auth.json API_TOKEN credentials.json \
           home/dot_env home/private_dot_netrc home/private_dot_ssh/private_id_ed25519 home/dot_codex/private_auth.json; do
    git -C "$TARGET_DIR" check-ignore -q --no-index "$f" || OPEN+=("$f")
  done
  if [ "${#OPEN[@]}" -gt 0 ]; then
    info "⚠ Your .gitignore would let these be committed: ${OPEN[*]}"
    info "    Add the lines you need from $S/gitignore.template BEFORE your first commit."
  else
    info "✓ .gitignore blocks the usual secret files (.env, .netrc, SSH keys, names with token or secret in them)."
    info "    It can't know every tool: add yours in step 3 of docs/onboarding/PLAN.md."
  fi
  COMMITTED="$(git -C "$TARGET_DIR" ls-files -ci --exclude-from="$S/gitignore.template")"
  if [ -n "$COMMITTED" ]; then
    info "⚠ Already committed, although the framework's ignore list blocks them. Open each one: if it holds a secret,"
    info "    replace that secret, since git history keeps the old one (guide/19, 'If something leaks anyway'):"
    printf '%s\n' "$COMMITTED" | sed 's/^/      /'
  fi
  info "  Review + your first commit happen in the next step, under your approval."
fi

# ── 5. Hand off ─────────────────────────────────────────────────────────────
say "Bootstrap done."
if [ "$REPO_READY" = 1 ]; then
  info "Your private repo is ready at:  $TARGET_DIR"
  info "CONTINUE THERE — open your AI CLI of choice IN THAT DIRECTORY:"
  info "    cd \"$TARGET_DIR\" && <your-ai-cli>"
  info "It will read the seeded rules + PROJECTS.md, see the open 'onboarding' project, and"
  info "offer the next steps (referencing GETTING-STARTED.md + guide/). Its first proposed"
  info "action will be your initial commit — approve it to exercise the governed loop."
else
  info "No repo was created. Next: create a PRIVATE repo and clone it, then either re-run"
  info "  ./bootstrap.sh --no-create-repo --dir <your-clone>     (seeds it), or take the"
  info "Tier-3 path (paste the Tier-3 prompt from GETTING-STARTED.md into your AI CLI), or"
  info "Tier 1 by hand (guide/18-setup.md). Full walkthrough: GETTING-STARTED.md."
fi
info "Reminder: never edit THIS framework repo ($FRAMEWORK_DIR) — it's a read-only reference."
