#!/usr/bin/env python3
"""check-rules-templates — the rules templates must number the principles exactly as chapter 03 does.

bootstrap.sh seeds skeleton/CLAUDE.md.template into every new adopter's repo, so a template that
drifts from guide/03-governance-rules.md teaches every adopter a different rule set. It drifted
once: 12 rules against 18 principles, numbered differently, so "Rule 7" meant symmetry in the guide
and deferral in the template (fixed 2026-09-23).

The check: for every `### N. Title` in chapter 03, each template's rule N must open with that same
title in bold, in order. The adopter's own rules come after them under their own heading, from 50, so that
a new principle never takes a number someone already uses (principle 19 did, 2026-12-25), and the
introduction says both numbers. In the full template every principle also carries a one-line reason,
"*Why: ...*". Not checked, so read them: whether a reason, or a row of the table of rules that need
something first, is right for its rule; the wording of any rule but 13; the lines on who the owner is;
numbered lists under other headings.

And the peer-messaging rule (13) must carry the standard's own rules block — PEER-MESSAGING.md §5,
from "(a)" on — word for word, at the standard's version. It drifted once: both templates stamped
"v4" while missing two clauses of the v4 block (fixed 2026-10-04).

    python3 scripts/check-rules-templates.py      # exit 0 in sync · 1 drift (each mismatch listed)
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAPTER = os.path.join(ROOT, "guide", "03-governance-rules.md")
TEMPLATES = [os.path.join(ROOT, "skeleton", "CLAUDE.md.template"),
             os.path.join(ROOT, "skeleton", "AGENTS.md.template")]
STANDARD = os.path.join(ROOT, "skeleton", "peer-messaging", "PEER-MESSAGING.md")
PEER_RULE = 13
OWN_RULES_FROM = 50
WITH_REASONS = TEMPLATES[0]


def flat(text):
    """Markdown text with blockquote markers and line breaks removed: one line, single spaces."""
    return " ".join(l.lstrip("> ").strip() for l in text.splitlines()).replace("  ", " ").strip()


def standard_block():
    """(version, the §5 rules block from "(a)" to its end), from the standard itself."""
    with open(STANDARD) as f:
        s = f.read()
    ver = re.search(r"^\*\*Version: (\d+)\*\*", s, re.M)
    block = re.search(r"^> \*\*Peer messaging\*\*.*?(?=\n\n)", s, re.M | re.S)
    if not ver or not block:
        return None, None
    text = flat(block.group(0))
    return ver.group(1), text[text.index("(a)"):]


def template_peer_rule(path):
    """(version stamped in rule 13, its text from "(a)" to the rule's end)."""
    with open(path) as f:
        s = f.read()
    m = re.search(rf"^{PEER_RULE}\. \*\*.*?(?=^\d+\. \*\*)", s, re.M | re.S)
    if not m:
        return None, None
    text = flat(m.group(0))
    ver = re.search(r"\*\*v(\d+)\*\*", text)
    return (ver.group(1) if ver else None), (text[text.index("(a)"):] if "(a)" in text else "")


def norm(title):
    return " ".join(title.replace("**", "").split()).rstrip(".").strip()


def principles(path):
    with open(path) as f:
        return {int(m.group(1)): norm(m.group(2))
                for m in re.finditer(r"^### (\d+)\. (.+)$", f.read(), re.M)}


def template_rules(path):
    with open(path) as f:
        return {int(m.group(1)): norm(m.group(2))
                for m in re.finditer(r"^(\d+)\. \*\*(.+?)\*\*", f.read(), re.M)}


def rules_section(path):
    """The template from its "## Rules" heading to the next "## " heading."""
    with open(path) as f:
        m = re.search(r"^## Rules.*?(?=^## )", f.read(), re.M | re.S)
    return m.group(0) if m else ""


def structure_faults(path, last):
    """What is wrong with the numbering, the introduction or the headings, one line each."""
    text, bad = rules_section(path), []
    head, _, own = text.partition("\n### Your own rules\n")
    if not own:
        bad.append('has no "### Your own rules" heading (without it, a Markdown viewer renumbers the rules after it)')
    number = r"^ {0,3}(\d+)[.)] "                       # a list number, however it is written
    ours, theirs = ([int(n) for n in re.findall(number, part, re.M)] for part in (head, own))
    if ours != list(range(1, last + 1)):
        bad.append(f"numbers its principles {ours}, not 1 to {last} in order")
    if own and theirs != list(range(OWN_RULES_FROM, OWN_RULES_FROM + len(theirs))) or own and not theirs:
        bad.append(f"numbers an adopter's own rules {theirs}, not from {OWN_RULES_FROM} in order")
    intro = head.split("\n1. ")[0]
    if f"Rules 1–{last} " not in intro or re.findall(r"start at (\d+)", intro) != [str(OWN_RULES_FROM)]:
        bad.append(f'does not introduce its rules as "Rules 1–{last}" with an adopter\'s own from {OWN_RULES_FROM}')
    cited = {int(n) for row in re.findall(r"^\| ([\d, ]+) \|", head, re.M) for n in row.split(",")}
    if cited - set(ours + theirs):
        bad.append(f"has a table row for a rule that doesn't exist: {sorted(cited - set(ours + theirs))}")
    with open(path) as f:
        habits = re.search(r"^## Working with the owner\n(.*?)(?=^## |\Z)", f.read(), re.M | re.S)
    if not habits or len(habits.group(1).split()) < 50:
        bad.append('has no "## Working with the owner" section, or an empty one')
    return bad


def rule_text(path, n):
    """The whole text of rule n: up to the next rule or heading."""
    m = re.search(rf"^{n}\. .*?(?=^\d+\. |^#|\Z)", rules_section(path), re.M | re.S)
    return m.group(0) if m else ""


def main():
    want = principles(CHAPTER)
    if not want or sorted(want) != list(range(1, max(want) + 1)):
        print(f"FAIL: could not read a consecutive list of principles from {CHAPTER}: {sorted(want)}")
        return 1
    bad = 0
    for t in TEMPLATES:
        have = template_rules(t)
        for n, title in sorted(want.items()):
            if have.get(n) != title:
                print(f"FAIL: {os.path.relpath(t, ROOT)} rule {n} is {have.get(n)!r}; chapter 03 says {title!r}")
                bad += 1
    for t in TEMPLATES:
        for fault in structure_faults(t, max(want)):
            print(f"FAIL: {os.path.relpath(t, ROOT)} {fault}")
            bad += 1
    for n in sorted(want):
        if not re.search(r"\*Why: \w|\*Why: \"\w", rule_text(WITH_REASONS, n)):
            print(f"FAIL: {os.path.relpath(WITH_REASONS, ROOT)} rule {n} has no one-line reason (\"*Why: ...*\")")
            bad += 1
        said = re.sub(r"^\d+\. \*\*.+?\*\*|\*Why: .*?\*(?=\s|\Z)", "", rule_text(WITH_REASONS, n), flags=re.S)
        if len(said.split()) < 8:
            print(f"FAIL: {os.path.relpath(WITH_REASONS, ROOT)} rule {n} has a title and no text")
            bad += 1
    ver, block = standard_block()
    if not block:
        print(f"FAIL: could not read the version and the §5 rules block from {os.path.relpath(STANDARD, ROOT)}")
        bad += 1
    for t in TEMPLATES if block else []:
        tver, ttext = template_peer_rule(t)
        if tver != ver:
            print(f"FAIL: {os.path.relpath(t, ROOT)} rule {PEER_RULE} is stamped v{tver}; the standard is v{ver}")
            bad += 1
        if ttext != block:
            print(f"FAIL: {os.path.relpath(t, ROOT)} rule {PEER_RULE} is not the standard's §5 block, word for word")
            bad += 1
    if bad:
        print(f"\n{bad} mismatch(es). Keep rules 1–{max(want)} in chapter 03's order and titles; "
              f"put repo-specific rules from {OWN_RULES_FROM}; rule 13 carries the peer-messaging standard's §5 block.")
        return 1
    print(f"rules templates in sync with chapter 03 ({max(want)} principles, {len(TEMPLATES)} templates) "
          f"and with the peer-messaging standard (v{ver} block)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
