# Signs of AI writing: the catalogue

Paraphrased and condensed from Wikipedia's
[Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing),
an advice page maintained by WikiProject AI Cleanup (text CC BY-SA 4.0).
The page describes patterns seen in real chatbot-written Wikipedia edits. It
is descriptive, not a style guide, and several of its signs are specific to
wikitext. Only the ones that carry over to ordinary prose are kept here, with
the page's section names so you can look up the originals.

Read this for the reasoning behind a scanner rule, or for the dated word
lists. The rules a writer follows are in `SKILL.md`.

## Why the patterns exist

Language models predict likely text, so they drift toward the statistically
common statement and away from the specific, rarer fact. Preference tuning
then pushes output toward broadly agreeable prose. The page's example: a
particular inventor of the first train-coupling device becomes "a
revolutionary titan of industry". Most of the signs below are that same move
showing up in a different place.

## Content

**Undue emphasis on significance, legacy and broader trends.** Arbitrary
details get tied to a larger theme, sometimes after a hedge admitting the
subject is minor. Words to watch: stands/serves as; is a testament/reminder;
a crucial/pivotal/vital/significant/key role or moment; underscores or
highlights its importance; reflects broader; symbolizing its enduring/lasting;
contributing to the; setting the stage for; marking/shaping the; represents a
shift; key turning point; evolving landscape; focal point; indelible mark;
deeply rooted; forms part of the wider. A related form claims the subject "has
shaped conversations/debate about" something.

**Undue emphasis on notability and media coverage.** Lists where a subject was
covered and classifies the outlets ("independent coverage", "regional media
outlets", "trade publications", "featured in") instead of saying what the
coverage said. Common in output from mid-2025 to mid-2026.

**Undue emphasis on records and online presence.** Stilted lines about what
databases or profiles "identify" the subject as, and "maintains an active
digital/social media presence". The page notes the latter was rare before 2024.

**Superficial analyses.** A present-participle clause bolted to the end of a
sentence that editorialises: highlighting / underscoring / emphasizing...,
ensuring..., reflecting / symbolizing..., contributing to..., fostering /
cultivating..., encompassing..., enhancing..., "valuable insights", "align /
resonate with". Retrieval-enabled models attach these to a named source even
when the source says nothing of the kind.

**Vague connection or association.** "Associated with", "in connection with",
"connected to" in place of the real relationship. Listed by the page as one of
the most common signs as of late 2026.

**Vague attributions and overgeneralisation (weasel words).** "Industry
reports", "observers have cited", "experts argue", "some critics argue",
"several sources" when one is cited, or "such as" in front of a complete list.

**Formulaic challenges and outlook sections.** "Despite its [praise],
[subject] faces several challenges..." followed by a vague hopeful ending. The
sign is the rigid formula, not mentioning problems. Headers like "Challenges
and Legacy", "Future Outlook" and "Awards and recognition" are common in AI
drafts, though humans write them too.

## Language and grammar

**AI vocabulary.** Certain words spiked after 2022 and tend to cluster. One
is weak evidence; many in one passage are strong. The page dates them
roughly:

- 2023 to mid-2024: additionally, boasts, bolstered, crucial, delve,
  emphasizing, enduring, garner, intricate/intricacies, interplay, key,
  landscape, meticulously, pivotal, underscore, tapestry, testament,
  valuable, vibrant.
- Mid-2024 to mid-2025: align with, bolstered, crucial, emphasizing, enhance,
  enduring, fostering, highlighting, pivotal, showcasing, underscore, vibrant.
- Mid-2025 to mid-2026: emphasizing, enhance, highlighting, showcasing, plus
  the notability terms above.
- Mid-2026 onward (the page marks its source for this list as weak):
  challenge, clearer, dependable, echoed, foster, leverage, matters,
  multifaceted, practical, prioritize, quietly, steady, universally, with
  shorter 8 to 20 word sentences.

Context matters: "underscore" in a film-music article is literal.

**Avoiding basic copulas.** "Serves as", "stands as", "functions as",
"boasts", "features", "offers" where "is" or "has" was meant. The page marks
its examples as dated, so treat it as a weaker sign for recent models.

**Negative parallelisms.** "Not just X, but also Y"; "it's not X, it's Y"; "no
X, no Y, just Z"; and the reversed "Y rather than X", which the page says is
more common in recent output. The construction refutes a claim nobody made.
Human listicles use it too, but it is stereotypically AI.

**Rule of three.** Triads of adjectives or short phrases that make a shallow
point look thorough ("started discussions about X, Y, and Z").

## Style and formatting

- Title Case Section Headings instead of sentence case.
- Bold scattered through prose, sometimes as stray asterisks.
- Vertical lists whose items open with a bold inline header and a colon.
- Emoji at the start of headings or list items.
- Curly quotes and apostrophes where the surrounding text uses straight ones.
- Markdown in places that do not render it.
- Em dashes. The page now files heavy em-dash use under historical
  indicators (2022 to September 2026): newer models avoid them, so they are
  useful only alongside other signs. Readers still notice them, which is why
  `SKILL.md` keeps the rule.

## Communication meant for the user

Chatbot replies pasted straight into the text: "Certainly!", "Great
question", "I hope this helps", "Let me know if...", "Would you like me
to...", "Here is a...". Hedging disclaimers about sources ("not widely
documented", "maintains a low profile", and in 2026 "should be treated as
speculative rather than verified"). Older didactic asides: "it's important to
note". Leftover placeholders such as "[Insert source]", "2026-xx-xx" or
"INSERT_SOURCE_URL", and tracking parameters like `utm_source=chatgpt.com`
or `utm_source=openai` on links.

## Historical indicators (older models)

Promotional words such as vibrant, rich, nestled, breathtaking (2023 to
2025); knowledge-cutoff statements ("as of my last knowledge update");
"In summary" or "In conclusion" sections; refusals ("as an AI language
model"); and elegant variation, where the subject gets a new synonym in every
sentence.

## Signs of human writing

Plain "is" and "has", plain verbs ("wrote" over "authored"), definite
statements, a stated opinion, an awkward but specific phrase, and the ability
to explain why a word was chosen.

## What the page says does not work

Perfect grammar, mixed registers, "bland" or "fancy" prose, and transition
words on their own are not reliable indicators. Humans in controlled studies
cited by the page did little better than chance at telling AI text from human
text; trained annotators did much better but still made false calls. AI
detectors beat chance with non-trivial error rates and are easy to fool, and a
detector score alone is not grounds for action. False accusations drive away
real contributors.

The page's last word applies here too: the signs are symptoms. Text that has
had its tells removed but is still unsourced, padded or wrong is still bad
text, and now harder to catch.
