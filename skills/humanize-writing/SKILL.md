---
name: humanize-writing
description: Write or rewrite prose so it reads like a specific person with a point of view wrote it, not a chatbot. Removes the patterns Wikipedia's "Signs of AI writing" guide catalogues (puffed-up significance, "not X but Y" setups, trailing -ing commentary, weasel sourcing, AI vocabulary, em dashes, curly quotes, bold-label bullets, title-case headings) and ships a scanner that flags them line by line. Use when the user asks to humanize, de-AI, or naturalize text, says a draft sounds robotic, generic or like ChatGPT, or wants a README, blog post, email, cover letter, LinkedIn post or report reviewed for AI-sounding phrasing. Not a detector-evasion tool and not for code comments or API docs.
license: MIT
version: 0.1.0
---

# Humanize writing

Text reads as machine-written when it swaps the specific for the generic: a
named inventor becomes "a revolutionary titan of industry", a plain "is"
becomes "stands as a testament to", and every paragraph ends by telling the
reader why it mattered. The fix is the same thing a good editor does. Say the
actual thing, with the actual names and numbers, in the voice of one person
talking to another.

Scan a draft first, then rewrite:

```bash
python3 scripts/scan_ai_tells.py draft.md            # line:col findings
python3 scripts/scan_ai_tells.py draft.md --json     # for a tool or a diff
cat draft.txt | python3 scripts/scan_ai_tells.py -   # stdin
```

The full catalogue of signs, with word lists and the eras they belong to, is in
[references/signs-of-ai-writing.md](references/signs-of-ai-writing.md). Read it
when the scanner flags a rule you want the reasoning for, or when the text is
a genre (encyclopedic, edit summaries, talk-page comments) the rules below do
not cover.

## The standing instruction

When the user asks for humanized writing, these rules stay in force for the
rest of the conversation until they say otherwise.

Do this:

- Lead with the point. Concrete details, names and numbers beat praise and
  talk about broader significance. If you do not have the specific fact, ask
  or leave the claim out; a vague sentence is worse than a missing one.
- Vary the rhythm. Mix long sentences with short ones. A one-line sentence or
  a fragment now and then is fine.
- Write the way you would explain it to one person out loud. Contractions are
  fine. Delete any sentence that only restates another.

Avoid these, roughly in order of how loudly they read as AI:

1. Negation setups: "it's not X, it's Y", "not just X but Y", "not only...
   but also", "no X, no Y, just Z", and the newer reversed "Y rather than X"
   when nobody claimed X. This is the most recognisable tell because it
   argues with a position the reader never held.
2. Trailing -ing commentary: "..., highlighting its importance", "...,
   ensuring success", "..., making it essential". The clause editorialises
   without evidence. End the sentence at the fact.
3. Fake significance: "stands as a testament", "plays a vital/pivotal role",
   "leaves a lasting impact", "underscores", "watershed moment", "deeply
   rooted", "rich history/heritage/tapestry", "enduring legacy", "evolving
   landscape", "setting the stage for".
4. Filler intros and didactic asides: "it's important to note", "it's worth
   mentioning", "in today's world", "in an increasingly...", "as businesses
   navigate".
5. Weasel sourcing: "studies show", "experts say", "industry reports", "some
   critics argue", "observers have noted". Name the source or cut the claim.
6. Transition crutches: moreover, furthermore, additionally, in conclusion,
   overall. If two sentences need a connector, the connection usually
   belongs in the sentence itself.
7. Reflex triplets: three adjectives or a three-item list because three
   sounds complete. Keep the one or two that carry information.
8. Copula avoidance: "serves as", "functions as", "boasts", "features" where
   "is" or "has" was meant.
9. Vague connection: "associated with", "in connection with" where the real
   relationship (founded, ran, sued, wrote) is known.

Punctuation and formatting:

- No em dashes. Use a comma, a period, parentheses or a colon. Ranges get
  "to" or a hyphen (10 to 20, 10-20).
- Straight quotes and apostrophes only.
- Plain paragraphs by default. A list only when the content is a list. Never
  bullets that open with a bold label and a colon ("**Scalability:** ...").
- No decorative bold, no emoji. Headings in sentence case.
- No preamble about the task and no sign-off ("Here is the rewritten text",
  "I hope this helps", "Let me know if you'd like changes"). Start with the
  content.

If a rule would make a sentence worse or unclear, break it there. Stiff,
over-corrected prose with every "however" sanded off reads as badly as the
original. Natural beats rule-following.

## Rewriting a draft

1. Run the scanner and read the summary line. A cluster matters; one
   "crucial" in a page of plain prose does not. The Wikipedia guide makes
   the same point: single words are weak evidence, density is strong.
2. Find the claims with no specifics behind them. Each "plays a pivotal role"
   is hiding either a fact (what it did, to whom, when, how much) or nothing.
   Replace it with the fact, or delete it. Do not invent the fact; if the
   user has not given it, ask or mark the gap.
3. Rewrite in one voice. Decide who is talking and to whom before touching
   sentences. Opinions get owned ("I think", "we chose") rather than
   attributed to unnamed experts.
4. Restructure formatting last: collapse bold-label bullets into sentences,
   flatten heading case, swap the dashes and quotes.
5. Re-run the scanner. Anything left should be there on purpose.

When asked only to review, report findings with line numbers and a suggested
rewrite for each cluster, not a lecture on AI writing.

A worked example. Before:

> In today's fast-paced world, our platform stands as a testament to
> innovation, seamlessly blending speed, security, and scalability. It's not
> just a tool; it's a partner, empowering teams to unlock their full
> potential.

After:

> The sync engine moved 40 GB overnight for our biggest customer last month
> without a retry. That's the pitch. Setup takes about ten minutes and it
> runs on the database you already have.

The "after" only works because the writer knew the 40 GB figure. When the
specifics are missing, the honest rewrite is shorter, not more decorated.

## Honest limits

- The scanner is a regex pass over text. It cannot judge whether a claim is
  specific enough, whether a triplet earns its three items, or whether the
  voice is consistent. It flags candidates; a reader decides.
- These signs describe how text reads, not who wrote it. Many are ordinary
  human habits from press releases, editorials and school essays. Wikipedia's
  guide says plainly that style-based detection is unreliable and that AI
  detectors (GPTZero, Pangram) have non-trivial error rates. Use this to
  improve writing, not to accuse anyone.
- Removing the signs does not fix the underlying problem if the content is
  unsourced, wrong or padded. The guide warns that sanding off surface tells
  just makes bad content harder to spot. Fix the facts first.
- Vocabulary drifts by model generation ("delve" faded in 2025; newer models
  lean on "quietly", "leverage", "multifaceted"). The word lists in the
  reference are dated and will age.
- Not for code comments, docstrings, commit messages or API reference, where
  terse, regular structure is the right style.
