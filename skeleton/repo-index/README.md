# skeleton/repo-index — enabling a repo index

Starter files for giving your AI operator a **queryable model of a repo** instead of making it
grep. The concepts, the trade-offs, and the failure modes are in
[13 · Repo comprehension](../../guide/13-repo-comprehension.md); this folder is the parts.

**Tool-agnostic on purpose.** The framework doesn't pick your indexer — this ships the *committed
footprint* every indexer needs, plus the operational lessons that cost real debugging. Substitute
your tool's filenames and verbs.

| File | What it is |
|---|---|
| `indexignore.template` | The exclusion list — annotated with matcher rules, the `.gitignore` interaction, and a secrets-first default set |
| `enable-repo-index.sh` | Idempotent per-repo enablement: drops the ignore file, adds the output dir to `.gitignore`, prints the remaining manual steps |

## The committed footprint is tiny

That's what makes this cheap to roll out. Per repo, you commit exactly two things:

1. **The ignore file** (`indexignore.template` → your tool's name, e.g. `.graphifyignore`)
2. **One `.gitignore` line** for the index output directory

Everything else — the tool, the built index — is per-machine and per-clone. **Never commit the
index**: it's large, it churns on every build, and it's derivable.

## Then two things the files can't do for you

**Tell the operator it exists.** Add a line to your rules file (`CLAUDE.md` / `AGENTS.md`) saying
the index is there and to prefer querying it over grepping. Without this you've built something
nobody uses — the operator has no way to know.

**Install the refresh hook — per clone.** Git hooks live in `.git/hooks/`, which is **per-clone and
never committed**, so a repo *cannot ship a working hook*. Every clone on every machine installs it
once. That's why a committed installer script (like `enable-repo-index.sh`) is the right pattern:
the repo carries the *instructions*, each clone runs them.

## The failure mode that will actually bite you

**Staleness is silent.** A stale index doesn't look broken — the operator answers confidently from
last month's structure. Worse, refresh hooks are usually written to be *non-blocking* (so they
never fail a commit or push), which means a failing refresh is invisible by design.

Three habits that catch it:

- **Check the hook's own status**, not just that the hook file exists. If your tool writes a status
  file, read it. A hook that runs and fails looks identical to one that works.
- **Compare index age to repo age** — e.g. `git log --oneline --since="$(date -r <index-file>)" | wc -l`.
  A number that keeps growing means the refresh is dead.
- **Check which commit the index says it was built from**, not the last step's exit code. A build
  can fail while a later step succeeds: in one real refresh the extraction refused to save and
  exited non-zero, then the clustering step re-wrote the old index and exited zero, so the files on
  disk were new and their content was weeks old. If your tool records the commit (graphify's report
  has a *Built from commit* line), check that nothing the index reads has changed since that commit
  (`git diff --stat <commit> HEAD -- <indexed paths>`). And run the later step only if the build
  succeeded (graphify: `graphify extract … && graphify cluster-only …`), so a refused build stops there.
  graphify takes that commit when the build writes, at the end, not when it starts reading, so build
  from a checkout that nothing moves until the build is done.

**After upgrading your indexer, re-baseline once.** Indexers commonly ship a *shrink guard* that
refuses to overwrite when the new index has fewer nodes than the old — a good safety net against a
half-built index. But an upgrade that changes ignore semantics legitimately shrinks the index, so
the guard blocks the write **forever**, and (being non-blocking) tells no one. Symptom: the index
never updates again after an upgrade. Fix: one forced rebuild to reset the baseline, then normal
operation resumes. Check your tool's force flag/env var.

**But check before forcing: the guard can be right.** graphify's guard also works per file. In one
refresh it refused because twenty files came back with fewer nodes than before, although the text of
nineteen of them had grown. Most likely the model had been given too many files at once to read each one fully: smaller batches (graphify:
`--token-budget`, which caps the estimated text sent in one batch) passed on the third try without
forcing anything. graphify marks the files it flags, so a plain re-run reads them again rather than
reusing the poor result. Before overriding the guard (graphify: `--allow-partial`), check that a
file it calls smaller really lost content.

## Choosing the model for the semantic pass

If your indexer's semantic pass runs through an AI CLI, **it probably defaults to the biggest
model available** — which is usually overkill for what this work actually is: structured extraction
into a fixed JSON shape, not open-ended reasoning. Find the knob and turn it down.

**Default to a mid-tier model** (e.g. Sonnet-class). Reserve the top-tier one for a prose-heavy
repo where the *quality of the concepts* is the whole point, and use the cheapest tier for bulk
re-runs on code-heavy repos. The difference compounds fast when you index several repos.

Five things worth knowing before you need them:

- **Model selection is the escape hatch when a usage limit bites.** A build that dies with
  "you've reached your <model> limit" is a *usage* failure, not a tool failure. Indexers cache
  per-file, so switching model and re-running **resumes** rather than starting over.
- **Selecting a model is not the same as selecting a backend.** Some subcommands need the backend
  named explicitly and will otherwise skip their LLM step *quietly* — you get a heuristic fallback
  and a line of output that's easy to miss. Read the output, don't assume the expensive step ran.
- **Each call loads the folder's MCP servers.** The indexer starts a new CLI session for every
  batch, in the folder you run it from. A server whose key is not set fails its sign-in on every
  call, and a service that blocks after repeated failures will lock the machine out
  ([11 · MCP](../../guide/11-mcp.md)). Start the CLI without them for this work: graphify, for one,
  passes `GRAPHIFY_CLAUDE_CLI_ARGS` to every call, so set it to `--strict-mcp-config`, which makes
  Claude Code use no MCP configuration but one you pass (none, here).
- **It may run one batch at a time.** graphify does by default with the Claude CLI, because its code
  says parallel CLI sessions conflict. A first build of a repo with a few hundred documents can take
  most of a working day, longer than CI runners and many agent tools let one command run. Thanks to
  the per-file cache a stopped build resumes, losing only the batch it was on.
- **Some files are not read at all.** Check how many files the tool could not classify, and which.
  graphify prints the count on every build but warns only when they are many (20 or more, and a
  fifth of the files seen), and it skips files ending in `.template` or `.tmpl`, which in a
  framework like this one are the rules templates themselves. Read those files directly; the index
  is silent about them.

**Community naming is a good place to spend nothing.** Many indexers name clusters by their
most-connected node before falling back to an LLM. On a well-structured repo those hub-derived
names are often *better* than generated ones — a community whose hub is "06 · Secrets" is exactly
"the secrets cluster". Look at the free output before paying to relabel it.

## Not every repo should get a hook

The advice above assumes a code repo, where refreshing the index is a cheap structural rebuild.
**On a prose-heavy repo it can be destructive**: if your index carries a semantic layer (concepts
derived by a model, not just symbols scraped from files), the cheap refresh may overwrite it with
heading-level nodes and silently discard the interpretation. A real case: 154 curated concept nodes
replaced by 638 structural ones by a single routine refresh.

So before automating anything, answer one question: **does the refresh path I'm about to put in a
hook preserve the layer I care about?** If it doesn't, the correct configuration is **no hook** —
refresh deliberately instead, and write the exception down in that repo's rules file so the next
person (or operator) doesn't "fix" the missing hook.

## Privacy

An index is a derived artifact that an assistant reads and that may be fed to a hosted service.
Exclude secrets-adjacent paths **even when they're already gitignored** — the ignore file's default
set leads with exactly that. Treat the index like any other output: know where it lives, know it's
gitignored, and know what went into it.
