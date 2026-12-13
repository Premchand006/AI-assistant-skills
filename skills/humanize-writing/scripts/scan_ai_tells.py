#!/usr/bin/env python3
"""Flag phrasing that reads as chatbot-written, line by line.

Rules follow Wikipedia's "Signs of AI writing" guide plus the house rules in
this skill's SKILL.md. Fenced code blocks and inline code spans are skipped,
so a document can quote the patterns it is arguing against.

Severities:
  error  chatbot residue that should never ship (pasted replies, placeholders,
         tracking parameters, knowledge-cutoff lines)
  warn   strong stylistic tells (negation setups, trailing -ing commentary,
         significance puffery, weasel sourcing, filler intros, em dashes,
         curly quotes, bold-label bullets, emoji)
  info   weaker signals that matter in clusters (AI vocabulary, transition
         crutches, copula avoidance, title-case headings, triplets)

Usage:
  scan_ai_tells.py draft.md [more files]      # human-readable
  scan_ai_tells.py draft.md --json            # list of findings
  scan_ai_tells.py - < draft.txt              # stdin
  scan_ai_tells.py draft.md --fail-on warn    # exit 1 if any warn or error

Exit codes: 0 nothing at or above --fail-on, 1 findings at or above it,
2 usage error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SEVERITIES = ("error", "warn", "info")


@dataclass
class Finding:
    sev: str
    rule: str
    file: str
    line: int
    col: int
    match: str
    hint: str

    def as_dict(self) -> dict:
        return {"severity": self.sev, "rule": self.rule, "file": self.file,
                "line": self.line, "col": self.col, "match": self.match,
                "hint": self.hint}

    def render(self) -> str:
        return "%s:%d:%d: %s [%s] %r -- %s" % (
            self.file, self.line, self.col, self.sev, self.rule, self.match, self.hint)


def words(*items: str) -> str:
    return r"\b(?:" + "|".join(items) + r")\b"


I = re.IGNORECASE
# (rule, severity, compiled pattern, hint)
RULES = [
    # --- error: residue ----------------------------------------------------
    ("chatbot-reply", "error", re.compile(words(
        r"I hope this helps", r"great question", r"let me know if", r"would you like me to",
        r"here is (?:a|an|the) (?:revised|rewritten|updated|draft)", r"as an AI(?: language model)?",
        r"I'?d be happy to", r"feel free to (?:ask|reach out)") + r"|^\s*Certainly!", I),
     "pasted chatbot conversation; delete it"),
    ("knowledge-cutoff", "error", re.compile(words(
        r"as of my (?:last|latest) (?:knowledge |training )?(?:update|cutoff)",
        r"my training data", r"not widely documented", r"maintains? a low profile"), I),
     "model disclaimer; state what is known or cut the sentence"),
    ("placeholder", "error", re.compile(
        r"\[(?:insert|add|describe|your|placeholder)[^\]]*\]|\b20\d\d-[xX]{2}-[xX]{2}\b"
        r"|INSERT_[A-Z_]+|PASTE_[A-Z_]+_HERE|example\.com/source\d", I),
     "template placeholder left in the text"),
    ("tracking-param", "error", re.compile(
        r"utm_source=(?:chatgpt\.com|openai|copilot\.com)|referrer=grok\.com|oaicite", I),
     "chatbot citation residue in a link"),
    # --- warn: strong tells ------------------------------------------------
    ("negative-parallelism", "warn", re.compile(
        r"\bnot (?:just|only|merely|simply)\b[^.!?\n]{1,80}?\bbut(?: also)?\b"
        r"|\b(?:it|this|that)(?:'s| is) not (?:about )?[^.!?\n;,]{1,60}[;,:-]\s*(?:it|this|that)(?:'s| is)\b"
        r"|\b(?:isn't|aren't|wasn't) (?:just |about )?[^.!?\n;,]{1,60}[;,:-]\s*(?:it|they|this)(?:'s|'re| is| are| was)\b"
        r"|\bno \w+, no \w+, just\b", I),
     "argues with a claim nobody made; state the point directly"),
    ("trailing-ing", "warn", re.compile(
        r",\s+(?:thereby\s+)?(?:highlighting|underscoring|emphasi[sz]ing|ensuring|reflecting|symboli[sz]ing"
        r"|contributing to|fostering|cultivating|showcasing|solidifying|cementing|paving the way"
        r"|making it (?:a |an )?(?:essential|crucial|vital|key|invaluable|indispensable)"
        r"|further (?:enhancing|cementing|solidifying))\b", I),
     "trailing clause that editorialises; end the sentence at the fact"),
    ("significance-puffery", "warn", re.compile(words(
        r"(?:stands|serves) as a (?:testament|reminder)", r"is a testament", r"testament to",
        r"(?:plays?|played) an? (?:crucial|pivotal|vital|key|significant|important) role",
        r"(?:pivotal|crucial|vital) (?:moment|role)", r"lasting (?:impact|legacy)", r"enduring legacy",
        r"indelible mark", r"watershed moment", r"deeply rooted", r"rich (?:history|heritage|tapestry|cultural)",
        r"tapestry of", r"evolving landscape", r"setting the stage for", r"key turning point",
        r"underscores? (?:its|the|their) (?:importance|significance|role)", r"breathtaking",
        r"reflects broader", r"focal point", r"shaped (?:the )?(?:conversations?|discussions?|debates?)"), I),
     "inflated significance; replace with what actually happened"),
    ("filler-intro", "warn", re.compile(words(
        r"it'?s (?:important|worth|crucial) (?:to note|noting|mentioning|to mention|to remember)",
        r"in today'?s (?:world|fast-paced|digital|ever-changing|rapidly)", r"in an increasingly",
        r"as (?:businesses|organi[sz]ations|companies) navigate", r"let'?s dive", r"dive into",
        r"in the realm of", r"when it comes to"), I),
     "filler; start with the content"),
    ("weasel-sourcing", "warn", re.compile(words(
        r"studies (?:show|suggest|have shown)", r"research (?:shows|suggests)",
        r"experts (?:say|agree|argue|believe|suggest)", r"industry reports", r"some critics (?:argue|say)",
        r"observers have (?:noted|cited)", r"many believe", r"it is widely (?:believed|accepted)"), I),
     "unnamed authority; name the source or cut the claim"),
    ("em-dash", "warn", re.compile(r"—|\s–\s|\s--\s"),
     "use a comma, period, colon or parentheses"),
    ("curly-quote", "warn", re.compile(r"[‘’“”]"),
     "use straight quotes and apostrophes"),
    ("bold-label-bullet", "warn", re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\*\*[^*\n]{1,60}?(?::\*\*|\*\*\s*:)"),
     "bullet with a bold lead-in label; write it as a sentence or a plain list"),
    ("emoji", "warn", re.compile(
        "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF⭐✅❌]"),
     "decorative emoji"),
    # --- info: weaker, matter in clusters ----------------------------------
    ("ai-vocabulary", "info", re.compile(words(
        r"delve[sd]?", r"delving", r"tapestry", r"pivotal", r"vibrant", r"intricate", r"intricacies",
        r"meticulous(?:ly)?", r"boasts?", r"garner(?:ed|s)?", r"interplay", r"bolster(?:ed|s)?",
        r"showcas(?:e|es|ed|ing)", r"seamless(?:ly)?", r"multifaceted", r"leverag(?:e|es|ed|ing)",
        r"realm", r"embark(?:ed|s)?", r"unlock(?:s|ed)? (?:the|your|their) (?:full )?potential",
        r"navigate the complexities", r"ever-evolving", r"game[- ]changer", r"nestled",
        r"crucial", r"enhanc(?:e|es|ed|ing)", r"foster(?:s|ed|ing)?", r"empower(?:s|ed|ing)?",
        r"robust", r"holistic", r"synergy", r"elevate[sd]?", r"resonate[sd]?"), I),
     "word that spiked in model output; fine alone, suspect in clusters"),
    ("transition-crutch", "info", re.compile(
        r"(?:^|(?<=[.!?]\s))(?:Moreover|Furthermore|Additionally|In conclusion|In summary|Overall"
        r"|On the other hand|Ultimately|Notably|Importantly),"),
     "connector doing no work; try deleting it"),
    ("copula-avoidance", "info", re.compile(words(
        r"serves as", r"stands as", r"functions as", r"acts as a testament", r"boasts a"), I),
     "probably means 'is' or 'has'"),
    ("vague-connection", "info", re.compile(words(
        r"in connection with", r"(?:closely |widely |particularly )?associated with", r"connected to"), I),
     "name the real relationship if you know it"),
    ("triplet", "info", re.compile(
        r"\b[A-Za-z]+(?:ed|ive|ful|ous|al|ic|ent|ant|able|less)\b, \b[A-Za-z]+(?:ed|ive|ful|ous|al|ic|ent|ant|able|less)\b,"
        r"? and \b[A-Za-z]+(?:ed|ive|ful|ous|al|ic|ent|ant|able|less)\b"),
     "three adjectives in a row; keep the ones that carry information"),
]

HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
SMALL_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "in", "of", "on", "or",
               "the", "to", "vs", "via", "with", "from", "into", "is"}
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
FENCE_RE = re.compile(r"^\s{0,3}(```|~~~)")


def is_title_case(heading: str) -> bool:
    toks = [t for t in re.findall(r"[A-Za-z][A-Za-z'-]*", heading)]
    if len(toks) < 3:
        return False
    later = [t for t in toks[1:] if t.lower() not in SMALL_WORDS]
    if len(later) < 2:
        return False
    # Acronyms and code-ish tokens do not count either way.
    later = [t for t in later if not t.isupper()]
    return bool(later) and all(t[0].isupper() for t in later)


def scan_text(text: str, name: str) -> list:
    out = []
    in_fence = False
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        # Blank out inline code with spaces so columns stay right.
        line = INLINE_CODE_RE.sub(lambda m: " " * len(m.group(0)), raw)
        for rule, sev, pat, hint in RULES:
            for m in pat.finditer(line):
                out.append(Finding(sev, rule, name, lineno, m.start() + 1,
                                   m.group(0).strip()[:60], hint))
        h = HEADING_RE.match(line)
        if h and is_title_case(h.group(1)):
            out.append(Finding("info", "title-case-heading", name, lineno, 1,
                               h.group(1)[:60], "use sentence case"))
    return out


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z][A-Za-z'-]*", text))


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="+", help="files to scan, or - for stdin")
    ap.add_argument("--fail-on", choices=("error", "warn", "info", "never"), default="warn")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    # Windows consoles default to a legacy code page that cannot print emoji
    # or curly quotes, which are exactly what this script reports.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")

    findings = []
    total_words = 0
    for target in args.targets:
        if target == "-":
            text, name = sys.stdin.read(), "<stdin>"
        else:
            p = Path(target)
            if not p.is_file():
                print("no such file: %s" % target, file=sys.stderr)
                return 2
            text, name = p.read_text(encoding="utf-8", errors="replace"), target
        total_words += word_count(text)
        findings.extend(scan_text(text, name))

    findings.sort(key=lambda f: (f.file, f.line, f.col, SEVERITIES.index(f.sev)))
    if args.json:
        print(json.dumps([f.as_dict() for f in findings], indent=2))
    else:
        for f in findings:
            print(f.render())
        counts = {s: sum(1 for f in findings if f.sev == s) for s in SEVERITIES}
        per_k = 1000.0 * len(findings) / total_words if total_words else 0.0
        print("\n%d word(s) scanned: %d error, %d warn, %d info (%.1f findings per 1000 words)"
              % (total_words, counts["error"], counts["warn"], counts["info"], per_k))
        print("Pattern matching only. It cannot tell whether a claim is specific, whether "
              "the voice is consistent, or who wrote the text; a reader decides.")

    if args.fail_on == "never":
        return 0
    threshold = SEVERITIES.index(args.fail_on)
    return 1 if any(SEVERITIES.index(f.sev) <= threshold for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
