# For companies

**The short answer:** this framework comes from one person running their own machines with an AI assistant. A company can use
its ideas today. It is not ready to be used by a team as it stands, and it has not been tried in one.

This page says what carries over, what is missing, and how you could try it safely.

## What it assumes

**One person owns everything, approves everything and holds every key.** Wherever the rules say *ask the owner*, they mean
that one person. Most of what is missing follows from this.

## What carries over as it is

| Idea | Where |
|---|---|
| The assistant stops and asks before anything that is hard to undo or leaves the machine | [03 · Governance](guide/03-governance-rules.md) |
| Every claim about a system carries its evidence, or the word *unverified* | [03, principle 18](guide/03-governance-rules.md#18-a-claim-about-system-state-carries-its-evidence-or-its-doubt) |
| A design before the work, a postmortem opened with it, and a status file anyone can continue from | [one complete project](guide/examples/B21-offsite-backup/README.md) |
| An alarm counts only once someone has seen it fire, and a test only once it has been seen to fail | [17 · Monitoring](guide/17-monitoring.md) |
| No secrets in version control: a new repo starts with a list that blocks the usual files. A scan for known kinds of key and password runs before each commit, in every clone where it is turned on | [06 · Secrets](guide/06-secrets.md) |
| Limits on what the assistant can do, whatever it decides | [10 · Permissions](guide/10-permissions.md) |

## What a team would have to add

| You need | What there is today | What it would take |
|---|---|---|
| **Several people who approve** | One person says yes in a chat | Decide who may approve what, and let your git host enforce it: protected branches, required reviews |
| **A record of who approved** | The *yes* stays in the chat. A commit message can mention it, which proves little | Approve where it is recorded, such as a pull request |
| **A record of what was run** | Git shows what changed in the repo, not the commands run on machines | Logs of the assistant's commands, kept where it can't change them |
| **Limits people can't loosen** | The permission presets sit in each person's own settings | Settings your company manages, if your AI assistant supports them |
| **Different rights for different people** | The assistant has the rights of the person running it | An account per person and per job, each with only the rights it needs |
| **Shared keys** | One person's password manager | A secrets service for teams, and keys that can be replaced without that person |
| **Protection from outside text** | A web page, a ticket or a log can try to give the assistant orders. The CLI's own prompts still stop it; the rules may not ([11](guide/11-mcp.md#what-it-reads-can-try-to-give-it-orders)) | Decide which sources it may read together with your data |
| **People leaving** | Nothing | Everything one person holds, listed, and handed over or replaced |
| **Many assistants on the same systems** | Locks between sessions, used with up to seven at once, all of them one person's ([16](guide/16-multinode.md)) | The same idea, tested between people |
| **Someone to call** | Nothing is promised ([README](README.md#found-a-mistake-or-a-problem)) | Your own people, or an agreement with someone |

## What to ask before you start

- **What does the assistant's provider see?** Everything the assistant reads: files, the output of commands, error messages.
  The rules keep secrets out of the repo. They can't keep one out of a command's output
  ([06](guide/06-secrets.md#what-the-assistants-provider-sees)). Read your contract with the provider: how long it keeps what it
  receives, whether it trains on it, and where it is processed.
- **What does it cost?** The framework is free. You pay for the assistant, your git host and your machines.
- **May you use it?** Yes, commercially too, under the [Apache License 2.0](LICENSE). It comes without any warranty.

## A safe way to try it

*This is advice. It has not been done in a company.*

1. **One person, one machine that doesn't matter much, a few days.** No customer data on it.
2. Start with the *cautious* preset ([10 · Permissions](guide/10-permissions.md)). It asks before nearly every change. It reads
   without asking. Only a few kinds of secret file, in the current folder, are refused, and what it reads goes to the provider.
3. Give it one real job, such as finding out what is out of date on that machine.
4. At the end, read what it asked, what it did and what it wrote down. Would you have wanted to be asked more often, or less?
5. Then decide who approves, before a second person joins.

## Questions about using it at work

Write to [Optiquity](https://optiquity.com/contact/), the maintainer's company. No answer time is promised.
