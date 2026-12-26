#!/usr/bin/env bash
# bootstrap-monitoring.sh — the health and update tools, with this computer's own row filled in.
#
# Three uses. None overwrites a config you've filled in, and every tool only reads and reports, except
# fleet-backup, which writes the archives you ask it for.
#
#   ./bootstrap-monitoring.sh --repo <your repo> [--role <role>]
#       Puts them in YOUR REPO, under home/, uncommitted: chezmoi installs them at your next apply, and a
#       change to them goes through git like any other. bootstrap.sh runs this for a new repo. It writes
#       nothing outside that repo, and keeps every file already there.
#   ./bootstrap-monitoring.sh [--role <role>] [--with-timer]
#       Installs them straight onto THIS computer, without a repo: the tools (replaced at each run, so this
#       is also how you update them), and config and secret stubs (kept once they exist).
#   ./bootstrap-monitoring.sh --timers-only
#       Only the schedules, for tools that are installed already (by chezmoi, say).
#
# The schedules (macOS; --with-timer or --timers-only): the weekly update digest, the daily security-only
# check, the 15-minute health check, the audit after each install, and, once fleet-backup.conf names a
# folder, the daily backup. Your own label:
#   FLEET_LABEL=com.you.fleet-update-check ./bootstrap-monitoring.sh --timers-only
#
# With several computers, run the schedules on the ALWAYS-ON one, which reaches the rest over SSH. Gatus is a
# separate step on another computer (README.md § Gatus).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin"
CFG="$HOME/.config/fleet-monitoring"
LABEL="${FLEET_LABEL:-com.example.fleet-update-check}"
LOCAL_LABEL="${FLEET_LOCAL_LABEL:-com.example.fleet-local-check}"
AUDIT_LABEL="${FLEET_AUDIT_LABEL:-com.example.fleet-install-audit}"
SEC_LABEL="${FLEET_SECURITY_LABEL:-com.example.fleet-security-check}"
BACKUP_LABEL="${FLEET_BACKUP_LABEL:-com.example.fleet-backup}"
TOOLS=(fleet-mail fleet-update-check fleet-local-check fleet-install-audit fleet-container-check fleet-backup)
CONFS=(fleet-nodes local-checks fleet-binaries fleet-update-decisions fleet-composes managed-settings fleet-backup)
REPO=""; ROLE=""; DO_TOOLS=1; DO_TIMER=0; FAILED=0

usage_error() { echo "bootstrap-monitoring.sh: $1 (the uses are at the top of this file)" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --repo|--role) [ -n "${2:-}" ] || usage_error "$1 needs a value"
                   if [ "$1" = --repo ]; then REPO="$2"; else ROLE="$2"; fi; shift ;;
    --with-timer)  DO_TIMER=1 ;;
    --timers-only) DO_TIMER=1; DO_TOOLS=0 ;;
    -h|--help)     sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *)             usage_error "unknown option $1" ;;
  esac
  shift
done
[ -z "$REPO" ] || [ "$DO_TIMER" = 0 ] || usage_error "--repo writes files only: load the timers once chezmoi has applied them"
if [ -n "$REPO" ]; then
  [ -d "$REPO/.git" ] || [ -f "$REPO/.git" ] || usage_error "$REPO is not a git repo"
  [ "$(head -n 1 "$REPO/.chezmoiroot" 2>/dev/null)" = home ] \
    || usage_error "$REPO has no .chezmoiroot saying home, so chezmoi would not read what this adds (guide/05-chezmoi.md)"
  # chezmoi's names: dot_ for a leading dot, executable_ for a program
  # and private_ for a folder closed to others: one that is so on this computer stays so, instead of being opened by
  # the first apply. A folder the repo has already is used under the name it has.
  source_folder() {  # parent-in-the-repo chezmoi-name real-folder
    local d; for d in "$1/$2" "$1/private_$2"; do [ ! -d "$d" ] || { printf '%s' "$d"; return 0; }; done
    case "$(ls -ld "$3" 2>/dev/null || true)" in d???------*) printf '%s' "$1/private_$2" ;; *) printf '%s' "$1/$2" ;; esac
  }
  BIN="$(source_folder "$(source_folder "$REPO/home" dot_local "$HOME/.local")" bin "$HOME/.local/bin")"
  CFG="$(source_folder "$REPO/home" dot_config "$HOME/.config")/fleet-monitoring"
fi
: "${ROLE:=always-on}"
case "$ROLE" in *[!A-Za-z0-9._-]*) usage_error "role '$ROLE': use letters, digits, dots, dashes and underscores" ;; esac

# This computer's row in fleet-nodes.conf: what it is, and every update method found on it that the checker knows.
this_computer() {
  local os methods="" m
  has() { command -v "$1" >/dev/null 2>&1; }
  case "$(uname -s)" in
    Darwin) os=macos; methods="softwareupdate"; ! has brew || methods="brew,$methods" ;;
    Linux)  os=linux; ! has apt-get || methods="apt" ;;
    *)      return 0 ;;                               # not a computer the checker can read as `local`
  esac
  # a Mac's own Ruby brings gems that only a macOS update changes: left out on purpose, and still counted
  [ "$os" != macos ] || [ "$(command -v gem || true)" != /usr/bin/gem ] || methods="$methods,!gem"
  for m in npm:npm uv:uvtool pipx:pipx; do ! has "${m%%:*}" || methods="${methods:+$methods,}${m#*:}"; done
  printf '%s | local | %s | %s\n' "$ROLE" "$os" "${methods:-not-audited}"
}

put_conf() {  # template dest — never overwrite a file you may have filled in
  if [ -e "$2" ]; then echo "kept existing: $2"; return 0; fi
  cat "$1" > "$2"
  case "$2" in */fleet-nodes.conf) this_computer >> "$2" ;; esac
  echo "seeded:  $2"
}

if [ "$DO_TOOLS" = 1 ]; then
  mkdir -p "$BIN" "$CFG"
  for t in "${TOOLS[@]}"; do
    if [ -z "$REPO" ]; then install -m 755 "$HERE/$t" "$BIN/$t"
    elif [ -e "$BIN/executable_$t" ]; then echo "kept existing: $BIN/executable_$t"
    else install -m 755 "$HERE/$t" "$BIN/executable_$t"; echo "seeded:  $BIN/executable_$t"; fi
  done
  for c in "${CONFS[@]}"; do put_conf "$HERE/$c.conf.template" "$CFG/$c.conf"; done
  if [ -n "$REPO" ]; then exit 0; fi                   # a secret stub never goes into a repo
  install -m 755 "$HERE/backup-compare" "$BIN/backup-compare"      # configured and scheduled by hand: README § Backups
  echo "installed: ${TOOLS[*]} backup-compare (in $BIN)"
  if [ -e "$CFG/mail.env" ]; then echo "kept existing: $CFG/mail.env"
  else install -m 600 "$HERE/mail.env.template" "$CFG/mail.env"; echo "seeded:  $CFG/mail.env  (fill it in)"; fi
fi

if [ "$DO_TIMER" = 1 ]; then
  for t in fleet-mail fleet-update-check fleet-local-check fleet-install-audit; do
    [ -x "$BIN/$t" ] || usage_error "$BIN/$t is not installed, so there is nothing to schedule: apply your repo first"
  done
  case "$(uname -s)" in
    Darwin)
      LA="$HOME/Library/LaunchAgents"; mkdir -p "$LA"
      load_timer() {  # label template desc
        local pl="$LA/$1.plist" out
        sed -e "s#__HOME__#$HOME#g" -e "s#__LABEL__#$1#g" "$HERE/$2" > "$pl"; chmod 644 "$pl"
        # Ask first whether it is loaded: a failed bootstrap is not "already loaded", and reading every
        # failure as that left jobs unloaded behind a success message.
        if launchctl print "gui/$(id -u)/$1" >/dev/null 2>&1; then
          echo "  (already loaded — 'launchctl bootout gui/$(id -u) $pl', then re-run, to reload)"
        elif ! out=$(launchctl bootstrap "gui/$(id -u)" "$pl" 2>&1); then
          echo "  ✗ $1 NOT loaded — launchctl bootstrap failed: $out"
          FAILED=$((FAILED + 1)); return 0
        fi
        echo "timer: $pl  ($3)"
      }
      load_timer "$LABEL"       fleet-update-check.plist.template "weekly Mon 09:00"
      load_timer "$SEC_LABEL"   fleet-security-check.plist.template "daily 09:30, security only"
      load_timer "$LOCAL_LABEL" fleet-local-check.plist.template  "every 15 min"
      load_timer "$AUDIT_LABEL" fleet-install-audit.plist.template "WatchPaths, after any install"
      if [ -x "$BIN/fleet-backup" ] && grep -q '^[[:space:]]*include[[:space:]]*|' "$CFG/fleet-backup.conf" 2>/dev/null; then
        load_timer "$BACKUP_LABEL" fleet-backup.plist.template "daily 12:30, or at the next wake"
        echo "  ⚠ run the backup once from its timer NOW, while you can see this screen: macOS may ask whether it may read"
        echo "    a folder, and an unanswered question stops every later run:  launchctl kickstart gui/$(id -u)/$BACKUP_LABEL"
      else
        echo "fleet-backup is not scheduled: $CFG/fleet-backup.conf names no folder yet"
      fi
      ;;
    *)
      echo "timer: on Linux, wrap fleet-update-check (weekly), fleet-update-check --security (daily), fleet-local-check (~15 min) + fleet-backup (daily) in systemd timers or cron, and fleet-install-audit --local in a systemd .path unit watching your install dirs (see README)."
      ;;
  esac
fi

if [ "$DO_TOOLS" = 1 ]; then cat <<EOF2

next steps:
  1) first digest:  fleet-update-check --dry-run     # prints what is out of date; $BIN must be on your PATH
  2) first check:   fleet-local-check  --dry-run     # a new config has one check on, disk space. Add yours in $CFG/local-checks.conf
  3) a backup:      \$EDITOR $CFG/fleet-backup.conf   # name the folders and the disk; then: fleet-backup
  4) mail:          \$EDITOR $CFG/mail.env           # SMTP_PASSWORD + from/to; keep it chmod 600
                    fleet-mail --kind Report --source Test --text "hello" --body "from \$(hostname)"
  5) more nodes:    \$EDITOR $CFG/fleet-nodes.conf    # one row each, reached over SSH
  6) schedule:      re-run with --with-timer (macOS) or add systemd timers/cron (Linux)
  7) Gatus health + alerts: separate node-specific deploy — see README.md § Gatus.
EOF2
fi

if [ "$FAILED" -gt 0 ]; then
  echo ""
  echo "✗ $FAILED scheduled job(s) did NOT load — see the ✗ lines above."
  exit 1
fi
