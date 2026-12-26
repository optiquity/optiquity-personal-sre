# Reporting a problem privately

Use this for two things:

- **a weakness** in a starter file or a script here, for example one that would let someone in, leak a secret or delete
  something it shouldn't;
- **a private detail** that shouldn't be public: a name, an address, a key, anything that points to a person or a machine.

**Please don't open an issue for either.** An issue is public at once.

**How:** fill in [GitHub's private report form](https://github.com/optiquity/optiquity-personal-sre/security/advisories/new) (you
need to be signed in to GitHub). Only the maintainer can read it. If you can't use GitHub, write through [optiquity.com/contact](https://optiquity.com/contact/), and leave the details out until
someone answers.

**What helps:** which file, what could happen, and how you found it. Don't test it on machines that aren't yours.

**What to expect:** one person maintains this, with an AI assistant. Every report is read. No answer time is promised. When a
fix is published, the [changelog](CHANGELOG.md) says what to check in your own copy, and thanks you by name if you want.

**Not covered:** the programs the starter files use, such as rclone, chezmoi, Gatus or the AI assistants. Report those to
the people who make them.

Everything else, such as a mistake in the guide, belongs in a normal
[issue](https://github.com/optiquity/optiquity-personal-sre/issues).
