#!/usr/bin/env bash
# grep-guard — fail if any personal/secret pattern appears in the tree.
#
# The backstop for a public/shared repo (guide/19-sharing.md). Runs as a pre-commit
# hook and as a CI check. FAILS CLOSED: a hit is a non-zero exit, and so is any
# error while scanning (an error that read as "clean" would be a silent pass). Bias
# toward noise — a false positive costs an annotation; a false negative is a
# permanent leak.
#
# Two layers:
#   1. GENERIC patterns (below) — paths, private IPs, emails, secret shapes. They
#      apply to everyone, so they live here, in public.
#   2. YOUR names — machine names, usernames, tailnet ID, repo names — one literal
#      per line, matched case-insensitively, in a LOCAL, gitignored file:
#      .grep-guard.local at the repo root, or the path in $GREP_GUARD_LOCAL. Never in
#      this script: listing your names in a public file would publish exactly what the
#      guard exists to protect.
#      Make the list mandatory in your own clone with:
#          git config --local grepguard.requireLocal true
#
# ⚠ PORTABILITY. The patterns are POSIX ERE and deliberately use NO `\b`: on macOS,
# `git grep -E` does not honour `\b`, so every pattern using it silently never
# matched there (found 2026-09-23 — IPs, emails and secrets all passed). Boundaries
# are written as `(^|[^0-9.])` etc. --self-test proves every shape on YOUR platform.
#
# Usage:
#   scripts/grep-guard.sh [--secrets] [--staged] [ROOT]   # default ROOT: the current directory
#       (default)  scan the working tree, including untracked files
#       --staged   scan the INDEX — what the commit will actually contain (the hook)
#       --secrets  only the SECRET shapes (keys, tokens, passwords): for a PRIVATE repo, which may hold
#                  your addresses and names, and must never hold a secret. bootstrap.sh sets this up.
#                  A line that only looks like a secret may carry the comment  # grep-guard:allow ; every
#                  scan lists the lines that do. Without --secrets the comment counts for nothing.
#   scripts/grep-guard.sh [--secrets] [--staged] --self-test    # plant one leak per file, prove each is caught
#   PATTERNS_ONLY=1 scripts/grep-guard.sh     # print the effective patterns and exit
#
# Exit: 0 clean · 1 forbidden pattern found · 2 could not scan (fails closed)
set -euo pipefail

# ── Files/dirs the GENERIC patterns skip ────────────────────────────────────
#   - .git internals
#   - the guard itself, which must contain the patterns it looks for.
#     (The secrets chapter was skipped whole until 2026-10-04, for ONE example line; that line was
#     reworded and the chapter is scanned like any other.)
#     Add your own allowlist entries — sparingly; every exclusion is a blind spot, and
#     guide/19-sharing.md lists them all, so a clean result says what it did not read.
#   ⚠ YOUR NAMES are never excluded: they are scanned in every file (NAME_EXCLUDES below).
#     A chapter that documents a pattern has a reason to contain it; nothing has a reason to
#     contain your name. (Until 2026-09-25 whole files were skipped for both, names included.)
EXCLUDES=(
  ':(exclude).git/**'
  ':(exclude)**/grep-guard.sh'
)
NAME_EXCLUDES=(
  ':(exclude).git/**'
)

# ── Generic pattern classes (apply to everyone) ─────────────────────────────
# Parallel arrays (bash 3.2 has no associative arrays): label | flags | ERE.
# flags: E = extended regex, Ei = extended + case-insensitive.
# `pat` adds a pattern that only a public repo needs, `secret` one for both, and `private` one for --secrets alone,
# where a line that is no secret can be marked as such.
PAT_LABEL=(); PAT_FLAGS=(); PAT_RE=(); PAT_SECRET=()
pat()    { PAT_LABEL+=("$1"); PAT_FLAGS+=("$2"); PAT_RE+=("$3"); PAT_SECRET+=(0); }
secret() { pat "$@"; PAT_SECRET[${#PAT_SECRET[@]}-1]=1; }
private() { pat "$@"; PAT_SECRET[${#PAT_SECRET[@]}-1]=2; }
in_scope() { if [ "$SECRETS_ONLY" = 1 ]; then [ "${PAT_SECRET[$1]}" != 0 ]; else [ "${PAT_SECRET[$1]}" != 2 ]; fi; }

pat "home path (macOS)"   E  '/Users/[a-z]'
pat "home path (linux)"   E  '/home/[a-z]'
pat "private IP 192.168"  E  '(^|[^0-9.])192\.168\.[0-9]{1,3}\.[0-9]{1,3}'
pat "private IP 10/8"     E  '(^|[^0-9.])10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}'
pat "private IP 172.16/12" E '(^|[^0-9.])172\.(1[6-9]|2[0-9]|3[01])\.[0-9]{1,3}\.[0-9]{1,3}'
pat "CGNAT/tailnet IP"    E  '(^|[^0-9.])100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.[0-9]{1,3}\.[0-9]{1,3}'
pat "tailnet hostname"    Ei '[a-z0-9-]+\.tail[0-9a-f]{4,}\.ts\.net'
pat "email address"       E  '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}'
secret "private key"      E  '-----BEGIN [A-Z ]*PRIVATE KEY( BLOCK)?-----'
secret "quoted secret"    Ei '(secret|token|passwd|password|api[_-]?key)[a-z0-9_-]*["'"'"']?[[:space:]]*[:=][[:space:]]*["'"'"'][^"'"'"'<${[:space:]][^"'"'"']{5,}'
secret "unquoted secret"  E  '[A-Z0-9_]*(SECRET|TOKEN|PASSWORD|PASSWD|_PASS|API_KEY|APIKEY|PRIVATE_KEY|ACCESS_KEY)[A-Z0-9_]*=[^[:space:]"'"'"'<${][^[:space:]]{7,}'
# `password: value` (YAML) and `api_key = value`: the name ENDS in the word, and the value is one word at the end of
# the line, or before a comment, with a digit in it: `password = var.db_password` is code, not a password. So `secretName: grafana-login` and a sentence about a password pass.
secret "unquoted setting" Ei '(password|passwd|secret|token|(api|auth|secret|access|private)[_-]?key)[[:space:]]*[:=][[:space:]]*[^[:space:]"'"'"'<$({/~|>][^[:space:]"'"'"'(){}]{3,}[0-9][^[:space:]"'"'"'(){}]*["'"'"',;[:space:]]*(#.*)?$'
private "unquoted key"    E  '(^|[^A-Za-z0-9])[A-Z0-9]+_KEY=[^[:space:]"'"'"'<$({/~][^[:space:]]{7,}[0-9][^[:space:]]*'
# The same in the middle of a line, as in a command or a connection string: no space around the = there.
secret "unquoted setting inside a line" Ei '(password|passwd|secret|token|(api|auth|secret|access|private)[_-]?key)=[^][[:space:]"'"'"'<$({/~|>%][^][[:space:]"'"'"'(){};&,]{3,}[0-9]'
secret "Bearer token"     Ei 'bearer[[:space:]]+[A-Za-z0-9._~+/=-]{4,}[0-9][A-Za-z0-9._~+/=-]{8,}'
secret "login in an address" E '[a-z][a-z0-9+.-]*://[^/:@[:space:]"'"'"'<${]*:[^/@[:space:]"'"'"'<${][^/@[:space:]"'"'"']*[0-9][^/@[:space:]"'"'"']*@'
# A bare `sk-` counts only where a word starts (after \n or %3D too), or every "disk-usage-report-weekly" is a hit.
secret "token: OpenAI/Anthropic" E '(sk-(ant|proj)-|(^|[^A-Za-z0-9]|\\[nrt]|%[0-9A-Fa-f]{2})sk-)[A-Za-z0-9_-]{20,}'
secret "token: GitHub"    E  '(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,})'
secret "token: AWS key id" E  'AKIA[0-9A-Z]{16}'
secret "token: Slack"     E  'xox[abprs]-[A-Za-z0-9-]{10,}'
secret "token: Google API" E  'AIza[0-9A-Za-z_-]{35}'
secret "age private key"  E  'AGE-SECRET-KEY-1[A-Z0-9]{50,}'
secret "token: npm, GitLab, Tailscale, Stripe, Hugging Face, Telegram, Slack webhook" E '(npm_[A-Za-z0-9]{36}|glpat-[A-Za-z0-9_-]{20,}|tskey-[a-z]+-[A-Za-z0-9-]{10,}|[rs]k_live_[A-Za-z0-9]{16,}|(^|[^A-Za-z0-9])hf_[A-Za-z0-9]{30,}|[0-9]{8,10}:AA[A-Za-z0-9_-]{32,}|hooks\.slack\.com/services/T[A-Z0-9]+/)'

# With --secrets, a line is judged again without what only POINTS to a secret: the NAME of a setting that ends in _file,
# _command and so on (its value stays, and is judged: a password can hide in a command or an address), a 1Password
# address, a chezmoi template, a count of tokens.
REFERENCES=(
  -e "s/[A-Za-z0-9_-]*[_-](env_var|env|command|cmd|file|path|name|url|uri|helper|ENV_VAR|ENV|COMMAND|CMD|FILE|PATH|NAME|URL|URI|HELPER)[\"']?[[:space:]]*[:=][[:space:]]*/ /g"
  -e "s/[A-Za-z0-9_-]*([Tt]okeniz|TOKENIZ)[A-Za-z0-9_-]*[\"']?[[:space:]]*[:=][[:space:]]*/ /g"
  -e "s/[A-Za-z0-9_-]*([Tt]okens|TOKENS)[\"']?[[:space:]]*[:=][[:space:]]*[\"']?[0-9]+([^A-Za-z0-9_.+\/=-]|$)/\2/g"
  -e "s/\"op:\/\/[^\"]*\"//g" -e "s/'op:\/\/[^']*'//g" -e "s/op:\/\/[^][:space:]\"',;|&{}]*//g" -e "s/[\"']?\{\{[^}]*\}\}[\"']?//g"
)

# Test hook only: an extra pattern, used by --self-test to prove a scan ERROR fails closed.
[ -n "${GREP_GUARD_EXTRA_PATTERN:-}" ] && secret "extra (test)" E "$GREP_GUARD_EXTRA_PATTERN"

note() { printf '%s\n' "$*" >&2; }

# ── YOUR names: one literal per line in the local file ─────────────────────
FORBIDDEN_LITERALS=()
load_local() {
  local root="$1" file line
  file="${GREP_GUARD_LOCAL:-$root/.grep-guard.local}"
  if [ -f "$file" ]; then
    while IFS= read -r line || [ -n "$line" ]; do
      line="${line%%#*}"                                   # strip comments
      line="$(printf '%s' "$line" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
      [ -n "$line" ] && FORBIDDEN_LITERALS+=("$line")
    done < "$file"
    note "grep-guard: ${#FORBIDDEN_LITERALS[@]} personal name(s) from $file"
  else
    if [ "$(git -C "$root" config --bool grepguard.requireLocal 2>/dev/null || true)" = "true" ]; then
      note "grep-guard: FAILED — grepguard.requireLocal is set but $file does not exist."
      note "  Your personal names are NOT being checked. Restore the file; do not unset the flag."
      exit 2
    fi
    note "grep-guard: no local names list ($file) — generic patterns only. See guide/19-sharing.md."
  fi
}

fail=0
MODE=tree
SECRETS_ONLY=0
YOUR_LOCALE="${LC_ALL:-${LC_CTYPE:-${LANG:-C}}}"
ALLOW="grep-guard:allow"      # on a line that is no secret, in a PRIVATE repo; a public repo's scan ignores it
ALLOWED=""

# marked 1|0 — of the hits on stdin, those whose TEXT carries the mark, or those without it (a file's name never counts)
marked() { awk -v m="$ALLOW" -v want="$1" '{ match($0, /:[0-9]+:/); t = substr($0, RSTART + RLENGTH); if ((index(t, m) > 0) == want) print }'; }

# still_a_secret FLAGS PATTERN — of the hits on stdin (file:line:text), those that still match without their references
still_a_secret() {
  local flags=-qE file line text; [ "$1" = Ei ] && flags=-qiE
  while IFS=: read -r file line text; do
    if printf '%s\n' "$text" | sed -E "${REFERENCES[@]}" | grep "$flags" -e "$2"; then printf '%s:%s:%s\n' "$file" "$line" "$text"; fi
  done
}

# scan LABEL FLAGS PATTERN ROOT [names] — records hits; exits 2 on a scan error.
# With a 5th argument "names", only NAME_EXCLUDES apply.
scan() {
  local label="$1" flags_kind="$2" pattern="$3" root="$4" rc=0 hits
  local ex=("${EXCLUDES[@]}") plain_ex=(--exclude=grep-guard.sh)
  if [ "${5:-}" = names ]; then ex=("${NAME_EXCLUDES[@]}"); plain_ex=(); fi
  local flags=(-nI --color=never)
  case "$flags_kind" in
    E)  flags+=(-E) ;;
    Ei) flags+=(-E -i) ;;
    F)  flags+=(-F) ;;
    Fi) flags+=(-F -i) ;;
  esac
  # Bytes, not letters: in a UTF-8 setting macOS's grep gives up on a line at its first broken character, and a secret
  # after it passed. Only a name of yours with an accent needs the letters, to be found in capitals too.
  local LC_ALL=C
  if printf '%s' "$pattern" | grep -q '[^ -~]'; then LC_ALL="$YOUR_LOCALE"; fi
  export LC_ALL
  if git -C "$root" rev-parse >/dev/null 2>&1; then
    if [ "$MODE" = staged ]; then
      hits="$(git -C "$root" grep "${flags[@]}" --cached -e "$pattern" -- . "${ex[@]}" 2>&1)" || rc=$?
    else
      # --untracked: a leak is most likely in a NOT-yet-committed file. But with it git grep leaves out every file
      # the ignore list names, committed or not: a committed .env read as clean. So the tracked files again, alone.
      local more="" rc2=0
      hits="$(git -C "$root" grep "${flags[@]}" --untracked -e "$pattern" -- . "${ex[@]}" 2>&1)" || rc=$?
      more="$(git -C "$root" grep "${flags[@]}" -e "$pattern" -- . "${ex[@]}" 2>&1)" || rc2=$?
      case "$rc:$rc2" in
        [01]:[01]) hits="$(printf '%s\n%s\n' "$hits" "$more" | sed '/^$/d' | sort -u)"; rc=$((rc & rc2)) ;;
        [01]:*)    hits="$more"; rc=$rc2 ;;
      esac
    fi
    # git says "no match" (1) even when it could not open a file, and only prints the error
    if [ "$rc" -eq 1 ] && [ -n "$hits" ]; then rc=2; fi
  else
    hits="$(grep "${flags[@]}" -r --exclude-dir=.git ${plain_ex[@]+"${plain_ex[@]}"} \
      --exclude=.grep-guard.local -e "$pattern" "$root" 2>&1)" || rc=$?
  fi
  case "$rc" in
    0) if [ "$SECRETS_ONLY" = 1 ]; then
         case "$label" in *quoted*) hits="$(still_a_secret "$flags_kind" "$pattern" <<<"$hits")" ;; esac
         # a line the owner marked is not judged, but it is counted: a pass that hides what it skipped is no pass
         ALLOWED="$ALLOWED$(printf '%s\n' "$hits" | marked 1 | cut -d: -f1,2)
"
         # WHERE, never what: whoever reads this output, an AI session included, must not get the key
         hits="$(printf '%s\n' "$hits" | marked 0 | cut -d: -f1,2 | sort -u)"
         [ -n "$hits" ] || return 0
       fi
       note "✗ [$label] forbidden pattern found:"; note "$hits"; note ""; fail=1
       [ -z "${GREP_GUARD_FIRST_HIT:-}" ] || exit 1 ;;      # --self-test needs one hit, not the full list
    1) : ;;                                                # no match
    *) note "grep-guard: FAILED — could not scan for [$label] (grep exit $rc):"; note "$hits"
       note "  An unscanned tree is not a clean tree."; exit 2 ;;
  esac
}

run_guard() {
  local root="$1" i
  # your names are no secret in your own private repo, so --secrets does not read the list
  [ "$SECRETS_ONLY" = 1 ] || load_local "$root"
  for i in "${!PAT_RE[@]}"; do
    in_scope "$i" || continue
    scan "${PAT_LABEL[$i]}" "${PAT_FLAGS[$i]}" "${PAT_RE[$i]}" "$root"
  done
  if [ "${#FORBIDDEN_LITERALS[@]}" -gt 0 ]; then
    for i in "${!FORBIDDEN_LITERALS[@]}"; do scan "your name #$((i + 1))" Fi "${FORBIDDEN_LITERALS[$i]}" "$root" names; done
  fi
  if [ "$fail" -ne 0 ] && [ "$SECRETS_ONLY" = 1 ]; then
    note "grep-guard: FAILED — that looks like a secret, and git keeps what you commit for good."
    note "  Above is the file and the line number; the line itself is not shown, so the secret goes no further."
    note "  A real one: take it out, keep it in your secret store, and replace it if it was ever committed."
    note "  Not one: reword the line, or end it with a comment, # $ALLOW, once its owner has read it."
    exit 1
  fi
  if [ "$fail" -ne 0 ]; then
    note "grep-guard: FAILED — generalize the above before committing. Do NOT suppress the guard."
    exit 1
  fi
  if [ "$SECRETS_ONLY" = 1 ]; then
    ALLOWED="$(printf '%s' "$ALLOWED" | sed '/^$/d' | sort -u)"
    [ -z "$ALLOWED" ] || note "grep-guard: marked $ALLOW, so not judged: $(printf '%s' "$ALLOWED" | tr '\n' ' ')"
    note "grep-guard: no secret found ✅ ($MODE, secrets only)"
  else note "grep-guard: clean ✅ ($MODE)"; fi
}

# ── --self-test: one planted leak per file, each must be caught on its own ──
# Leaks are assembled at runtime so this script never contains one literally.
# One leak PER FILE matters: a line holding two leaks is caught by whichever
# pattern works, which is how a broken IP pattern once passed as "proven".
SELFTEST_TMP=""
self_test() {
  local self tmp ok=0 bad=0 i name content have_git=1 modes
  self="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
  # Run as a git hook, this process inherits the REAL repository's GIT_DIR (from a linked worktree) and
  # GIT_INDEX_FILE (an absolute .git/index.lock under `git commit -a`). Left set, the throwaway repos below
  # would re-initialise the real git dir (writing core.bare = true into the shared config, which breaks
  # every checkout) and stage the planted leaks into the real commit's index. Clear every variable git
  # names as local to a repository, so each throwaway repo is only itself. The scan of the real commit
  # runs in a separate process (pre-commit.hook) and keeps them.
  if command -v git >/dev/null 2>&1; then
    # shellcheck disable=SC2046
    unset $(git rev-parse --local-env-vars)
  fi
  # global, not local: the EXIT trap runs after the function's scope is gone on some bash versions
  export GREP_GUARD_FIRST_HIT=1
  SELFTEST_TMP="$(mktemp -d "${TMPDIR:-/tmp}/grep-guard-selftest.XXXXXX")"
  trap 'rm -rf "${SELFTEST_TMP:-}"' EXIT
  tmp="$SELFTEST_TMP"
  command -v git >/dev/null 2>&1 || have_git=0
  if [ "$have_git" -eq 1 ]; then modes="tree staged plain"; [ "$MODE" = tree ] || modes="$MODE"; else
    modes="plain"; note "grep-guard self-test: git not found — testing the plain-directory path only"
  fi
  local D="." A="@" U="/Us""ers/" H="/ho""me/" K="-----BEGIN"
  # `leak` is a secret shape: caught in both scopes. `add` is caught in a public repo, and must PASS in a
  # private one (--secrets), where an address or a name is ordinary content.
  local names=() contents=() secrets=() scope=()
  [ "$SECRETS_ONLY" = 1 ] && scope=(--secrets)
  add()  { names+=("$1"); contents+=("$2"); secrets+=(0); }
  leak() { names+=("$1"); contents+=("$2"); secrets+=(1); }
  add "home path (macOS)"    "path ${U}someone/project"
  add "home path (linux)"    "path ${H}someone/project"
  add "192.168 address"      "host 192${D}168${D}1${D}5 here"
  add "10.x address"         "net 10${D}0${D}0${D}1 here"
  add "172.16/12 address"    "net 172${D}20${D}3${D}4 here"
  add "CGNAT address"        "node 100${D}101${D}102${D}103 here"
  add "tailnet hostname"     "url https://box${D}tail1a2b${D}ts${D}net/"
  add "email address"        "contact someone${A}example${D}org"
  leak "private key"         "${K} OPENSSH PRIVATE KEY-----"
  leak "quoted secret"       "password = \"hunter2hunter2\""
  leak "unquoted secret"     "export API_KEY=abcd1234efgh5678"
  leak "secret in JSON"         "{\"api_key\": \"abcd1234efgh5678\"}"
  leak "secret in YAML"         "  password: hunter2hunter2"
  leak "secret before a comment" "client_secret: hunter2hunter2  # production"
  [ "$SECRETS_ONLY" = 0 ] || leak "another service's key"  "export WEATHER_KEY=abcd1234efgh5678ijkl"
  leak "Bearer token"           "{\"Authorization\": \"Bearer abcd1234efgh5678ijkl\"}"
  leak "secret, lower case"     "aws_secret_access_key = abcd1234efgh5678"
  leak "secret, short name"     "DB_PASS=hunter2hunter2"
  leak "secret beside a reference" "{\"token_file\": \"/run/x\", \"password\": \"hunter2hunter2\"}"
  leak "secret in one-line JSON" "{\"user_name\":\"ada\",\"api_url\":\"https://example.com\",\"password\":\"hunter2hunter2\"}"
  leak "secret in an address"   "WEBHOOK_URL=https://hooks.example.com/in?api_key=hunter2hunter2"
  leak "secret in a connection string" "DATABASE_URL=\"Server=db;User=app;Password=hunter2hunter2\""
  leak "secret in a command"    "login_command = \"tool --user me --password=hunter2hunter2\""
  leak "secret in the middle of a line" "login_command = \"tool --password=hunter2hunter2 --user me\""
  leak "tokens that start with a digit" "API_TOKENS='9f8a7b6c5d4e3f2a1b0c'"
  leak "the same, in JSON"      "  \"webhook_url\": \"https://hooks.example.com/in?token=hunter2hunter2\","
  leak "secret after a reference" "A_TOKEN=op://Private/a/b DB_NAME=app;DB_PASSWORD=hunter2hunter2 npm start"
  leak "secret after a broken character" "$(printf '\351') password = \"hunter2hunter2\""
  leak "login in an address"    "url postgres://app:hunter2hunter2${A}db/app"
  leak "PGP private key"        "${K} PGP PRIVATE KEY BLOCK-----"
  leak "OpenAI-style key"    "KEY=sk-$(printf 'x%.0s' $(seq 1 24))"
  leak "key after an escape"    "\"A\\nsk-$(printf 'x%.0s' $(seq 1 24))\""
  leak "age private key"        "AGE-SECRET-KEY-1$(printf 'Q%.0s' $(seq 1 58))"
  leak "Anthropic-style key" "key sk-ant-$(printf 'x%.0s' $(seq 1 24))"
  leak "GitHub token"        "tok ghp_$(printf 'A%.0s' $(seq 1 36))"
  leak "AWS key id"          "id AKIA$(printf 'Z%.0s' $(seq 1 16))"
  leak "Slack token"         "tok xoxb-1234567890-abcdefghij"
  leak "Google API key"      "key AIza$(printf 'b%.0s' $(seq 1 35))"
  leak "npm token"            "tok npm_$(printf 'c%.0s' $(seq 1 36))"
  leak "GitLab token"         "tok glpat-$(printf 'd%.0s' $(seq 1 20))"
  leak "Tailscale key"        "tok tskey-auth-$(printf 'e%.0s' $(seq 1 20))"
  leak "Stripe key"           "tok sk_live_$(printf 'f%.0s' $(seq 1 24))"
  leak "Hugging Face token"   "tok hf_$(printf 'g%.0s' $(seq 1 34))"
  leak "Telegram bot token"   "tok 123456789:AA$(printf 'h%.0s' $(seq 1 33))"
  leak "Slack webhook"        "url https://hooks.slack.com/services/T0000/B0000/iiii"
  add "your name (any case)" "the machine SelfTestBox9 is private"

  # A leak must be caught in every mode (tree, index, plain folder); a clean file must pass in each.
  for i in "${!names[@]}"; do
    name="${names[$i]}"; content="${contents[$i]}"
    for mode in $modes; do
      rm -rf "$tmp/r"; mkdir -p "$tmp/r"
      printf '%s\n' "$content" > "$tmp/r/planted.txt"
      printf 'selftestbox9\n' > "$tmp/r/.grep-guard.local"
      if [ "$mode" != plain ]; then
        git -C "$tmp/r" init -q
        printf '.grep-guard.local\n' > "$tmp/r/.git/info/exclude"
        git -C "$tmp/r" add planted.txt
      fi
      local args=(${scope[@]+"${scope[@]}"}) got=0 want=1; [ "$mode" = staged ] && args+=(--staged)
      [ "$SECRETS_ONLY" = 1 ] && [ "${secrets[$i]}" = 0 ] && want=0
      ( cd "$tmp/r" && "$self" ${args[@]+"${args[@]}"} . ) >/dev/null 2>&1 || got=$?
      if [ "$got" -eq "$want" ]; then ok=$((ok + 1))
      elif [ "$want" -eq 1 ]; then note "  FAIL  $name ($mode) — NOT caught (exit $got)"; bad=$((bad + 1))
      else note "  FAIL  $name ($mode) — flagged, and it is no secret (exit $got)"; bad=$((bad + 1)); fi
    done
  done
  if [ "$SECRETS_ONLY" = 0 ]; then
  # Former whole-file skips are scanned now: a NAME and a secret shape in the secrets chapter (skipped
  # for generic patterns until 2026-10-04), and a home path in the sharing chapter (skipped whole until
  # 2026-09-25). Whole-file skips once hid names, and shapes, from every scan.
  for mode in $modes; do
    for case_ in name-in-excluded shape-in-excluded shape-in-sharing; do
      rm -rf "$tmp/r"; mkdir -p "$tmp/r/guide"
      local f=06-secrets.md
      case "$case_" in
        name-in-excluded)  printf 'written by SelfTestBox9\n' > "$tmp/r/guide/$f" ;;
        shape-in-excluded) printf 'export API_KEY=abcd1234efgh5678\n' > "$tmp/r/guide/$f" ;;   # now caught
        shape-in-sharing)  f=19-sharing.md; printf 'path %ssomeone/project\n' "$U" > "$tmp/r/guide/$f" ;;
      esac
      printf 'selftestbox9\n' > "$tmp/r/.grep-guard.local"
      if [ "$mode" != plain ]; then
        git -C "$tmp/r" init -q; printf '.grep-guard.local\n' > "$tmp/r/.git/info/exclude"
        git -C "$tmp/r" add "guide/$f"
      fi
      local args=(); [ "$mode" = staged ] && args+=(--staged)
      local passed=0; ( cd "$tmp/r" && "$self" ${args[@]+"${args[@]}"} . ) >/dev/null 2>&1 && passed=1
      if [ "$passed" -eq 0 ]; then ok=$((ok + 1))
      else note "  FAIL  $case_ ($mode)"; bad=$((bad + 1)); fi
    done
  done
  fi
  # clean fixture: must pass (proves the patterns are not simply matching everything)
  for mode in $modes; do
    rm -rf "$tmp/r"; mkdir -p "$tmp/r"
    # ordinary lines of a settings repo that look like one: references to a secret, names, prose
    cat > "$tmp/r/clean.txt" <<'CLEAN'
Use $HOME/project, <your-host>, 127.0.0.1 and version 10.4 of the tool.
SMTP_PASSWORD=
API_KEY=<your-key>
Run disk-usage-report-every-monday-morning.
password = "{{ keyring "smtp" "me" }}"
"token": "${GITHUB_TOKEN}"
password: {{ .smtp.password }}
api_key: ${API_KEY}
token = $(security find-generic-password -w -s tool)
secretName: grafana-login-settings
Authorization: Bearer ${API_TOKEN}
SORT_KEY=created_at_timestamp
self.password = password
  apiKey: process.env.SEARCH_API_KEY,
this.token = options.token;
password = var.db_password
api_key: OPENAI_API_KEY
postgres://user:password@localhost:5432/app
The password: ask whoever set up the mail account, or look in the vault.
private_key: ~/.ssh/work_key
git clone https://example.com:8443/team/app.git
CLEAN
    # and pointers to a secret, which only the private scope tells from the real thing
    [ "$SECRETS_ONLY" = 0 ] || cat >> "$tmp/r/clean.txt" <<'POINTERS'
bearer_token_env_var = "GITHUB_PAT"
password_command = "security find-generic-password -w -s mail"
export GITHUB_TOKEN_FILE=/run/secrets/github
GITHUB_TOKEN=op://Private/github/token
password = "op://Private/mail/password"
TOKEN_URL=https://login.example.com/oauth2/token
{"token_file": "/run/secrets/token2", "secret_path": "kv/data/app2"}
{"token": "{{ onepasswordRead "op://Private/x/y" }}", "max_tokens": "120000"}
tokenizer = "cl100k_base"
MAX_THINKING_TOKENS=31999000
POINTERS
    printf 'selftestbox9\n' > "$tmp/r/.grep-guard.local"      # the names file itself is never a hit
    if [ "$mode" != plain ]; then
      git -C "$tmp/r" init -q; printf '.grep-guard.local\n' > "$tmp/r/.git/info/exclude"
      git -C "$tmp/r" add clean.txt
    fi
    local args=(${scope[@]+"${scope[@]}"}); [ "$mode" = staged ] && args+=(--staged)
    if ( cd "$tmp/r" && "$self" ${args[@]+"${args[@]}"} . ) >/dev/null 2>&1; then ok=$((ok + 1))
    else note "  FAIL  clean fixture ($mode) — flagged"; bad=$((bad + 1)); fi
  done
  if [ "$have_git" -eq 1 ]; then
  # a committed file that the ignore list names is still committed: the tree scan must read it
  rm -rf "$tmp/r"; mkdir -p "$tmp/r"; git -C "$tmp/r" init -q; printf '.grep-guard.local\ndot_env\n' > "$tmp/r/.gitignore"
  printf 'export API_KEY=abcd1234efgh5678\n' > "$tmp/r/dot_env"; git -C "$tmp/r" add -f dot_env
  if ( cd "$tmp/r" && "$self" ${scope[@]+"${scope[@]}"} . ) >/dev/null 2>&1; then
    note "  FAIL  a leak in a committed file that .gitignore names"; bad=$((bad + 1))
  else ok=$((ok + 1)); fi
  # a line marked as no secret passes a private repo's scan and is listed; a public repo's scan ignores the mark
  rm -rf "$tmp/r"; mkdir -p "$tmp/r"; git -C "$tmp/r" init -q
  printf 'TOKEN_LABEL=weekly-report   # %s\n' "$ALLOW" > "$tmp/r/a.txt"
  # …and a file NAMED with the mark is no excuse
  printf 'export API_KEY=abcd1234efgh5678\n' > "$tmp/r/b grep-guard:allow.txt"
  if ( cd "$tmp/r" && "$self" ${scope[@]+"${scope[@]}"} . ) >/dev/null 2>&1; then
    note "  FAIL  a secret in a file named $ALLOW"; bad=$((bad + 1))
  else ok=$((ok + 1)); fi
  rm "$tmp/r/b grep-guard:allow.txt"
  local out="" want=1 got=0; [ "$SECRETS_ONLY" = 1 ] && want=0
  out="$( cd "$tmp/r" && "$self" ${scope[@]+"${scope[@]}"} . 2>&1 )" || got=$?
  if [ "$got" -eq "$want" ] && [[ "$out" == *a.txt:1* ]]; then ok=$((ok + 1))
  else note "  FAIL  a line marked $ALLOW (exit $got, wanted $want)"; bad=$((bad + 1)); fi
  # --staged must read the INDEX: a leak staged and then cleaned in the working copy is
  # still in the commit, so the tree scan passes it but the staged scan must not
  rm -rf "$tmp/r"; mkdir -p "$tmp/r"; git -C "$tmp/r" init -q
  printf 'export API_KEY=abcd1234efgh5678\n' > "$tmp/r/a.txt"; git -C "$tmp/r" add a.txt
  printf 'clean now\n' > "$tmp/r/a.txt"
  if ( cd "$tmp/r" && "$self" ${scope[@]+"${scope[@]}"} --staged . ) >/dev/null 2>&1; then
    note "  FAIL  a leak in the index but not the working copy passed --staged"; bad=$((bad + 1))
  else ok=$((ok + 1)); fi
  # a file it cannot open is not a clean file (skipped for root, who can open anything)
  if [ "$(id -u)" -ne 0 ]; then
    rm -rf "$tmp/r"; mkdir -p "$tmp/r"; git -C "$tmp/r" init -q; printf 'x\n' > "$tmp/r/a.txt"; chmod 000 "$tmp/r/a.txt"
    got=0; ( cd "$tmp/r" && "$self" ${scope[@]+"${scope[@]}"} . ) >/dev/null 2>&1 || got=$?
    if [ "$got" -eq 2 ]; then ok=$((ok + 1)); else note "  FAIL  a file it cannot open (exit $got, not 2)"; bad=$((bad + 1)); fi
  fi
  # a scan ERROR must fail closed (exit 2), never read as clean
  rm -rf "$tmp/r"; mkdir -p "$tmp/r"; git -C "$tmp/r" init -q; printf 'x\n' > "$tmp/r/a.txt"
  local rc=0
  ( cd "$tmp/r" && GREP_GUARD_EXTRA_PATTERN='(' "$self" ${scope[@]+"${scope[@]}"} . ) >/dev/null 2>&1 || rc=$?
  if [ "$rc" -eq 2 ]; then ok=$((ok + 1)); else note "  FAIL  scan error exited $rc, not 2 (fail closed)"; bad=$((bad + 1)); fi
  if [ "$SECRETS_ONLY" = 0 ]; then
  # requireLocal set + list missing must fail (exit 2)
  rm -rf "$tmp/r"; mkdir -p "$tmp/r"; git -C "$tmp/r" init -q; git -C "$tmp/r" config grepguard.requireLocal true
  printf 'x\n' > "$tmp/r/a.txt"; rc=0
  ( cd "$tmp/r" && "$self" . ) >/dev/null 2>&1 || rc=$?
  if [ "$rc" -eq 2 ]; then ok=$((ok + 1)); else note "  FAIL  requireLocal without a list exited $rc, not 2"; bad=$((bad + 1)); fi
  fi
  fi

  if [ "$bad" -eq 0 ]; then note "grep-guard self-test: ALL $ok PASS"; exit 0; fi
  note "grep-guard self-test: $bad FAILED, $ok passed — the guard is NOT protecting this repo."
  exit 1
}

# ── main ────────────────────────────────────────────────────────────────────
ROOT="."
SELF_TEST=0
while [ $# -gt 0 ]; do
  case "$1" in
    --self-test) SELF_TEST=1 ;;
    --staged)    MODE=staged ;;
    --secrets)   SECRETS_ONLY=1 ;;
    -h|--help)   sed -n '2,38p' "$0"; exit 0 ;;
    -*)          note "grep-guard: unknown option $1 (see --help) — nothing was scanned"; exit 2 ;;
    *)           ROOT="$1" ;;
  esac
  shift
done
[ "$SELF_TEST" = 0 ] || self_test

if [ "${PATTERNS_ONLY:-0}" = "1" ]; then
  note "== generic patterns =="
  for i in "${!PAT_RE[@]}"; do
    in_scope "$i" || continue
    note "  [${PAT_LABEL[$i]}] ${PAT_RE[$i]}"
  done
  [ "$SECRETS_ONLY" = 0 ] || exit 0
  load_local "$ROOT"
  exit 0
fi

run_guard "$ROOT"
