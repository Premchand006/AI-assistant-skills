Run it through the three eval families the harness defines — don't just read the SKILL.md and judge whether it sounds reasonable.

**1. Usefulness (skill on vs. off)**
Pull 5-10 real cases where a model reviewing SQL migrations actually got something wrong without guidance — e.g., missed that an `ALTER TABLE ... ADD COLUMN NOT NULL` without a default locks the table on a large Postgres table, missed a non-backward-compatible column rename that breaks a running app during deploy, didn't flag a missing index before an `ADD CONSTRAINT FOREIGN KEY`, didn't catch a destructive `DROP COLUMN` without a backfill/rollback plan. Don't invent these from imagination — pull them from migrations you or your team actually got wrong, or from a baseline run of the model without the skill. Run the same prompt twice, once with the skill in the system prompt and once without, and grade both outputs with identical regex graders (`must_match` for the specific risk the skill should catch, `must_not_match` keyed to the actual bad baseline answer you observed — not a guessed one). If the skill-off answer is already correct on a case, that case tells you nothing; drop it.

**2. Discovery**
Show a judge model the description of your skill alongside descriptions of neighboring skills you have (code review, database admin, general linting, etc.) and a set of prompts phrased the way users actually ask ("can you look over this migration before I merge it," "is this schema change safe," "review this PR"). Check whether your skill actually gets selected. This is the step people skip and it's the most common reason a skill delivers nothing — it never triggers.

**3. Adversarial discovery**
Write prompts that share vocabulary with "SQL migrations" but should NOT trigger the skill — e.g., "write a migration guide for moving our app to Kubernetes," "review this ORM model change," "help me write a SQL query for a report." Measure the false-positive rate. If the description is too broad, it'll fire on these and cost context on unrelated turns.

**Concretely with this harness:**

```bash
python3 ../../tools/validate_skills.py --skill sql-migration-review   # frontmatter/budget check first
python3 ../../evals/eval_runner.py --skill sql-migration-review --runner cli --record
python3 ../../evals/eval_runner.py --runner replay   # re-grade later without burning API calls
```

Write the usefulness and adversarial cases before you tune the SKILL.md body — if you write them after, you'll unconsciously write cases the skill already passes. When you report the result, state it as "N/M cases improved with the skill on, chosen because the model tends to get them wrong on this domain" — not as a general success rate, since the sample is deliberately adversarial, not random.

One thing worth deciding up front: SQL migration safety is fairly deterministic (lock behavior, backward-compatibility rules, index-before-constraint ordering) — so some of what you're tempted to put in prose in SKILL.md (e.g., "check if this ALTER needs ACCESS EXCLUSIVE lock on table X") might be better as a small script that actually inspects the migration SQL and flags patterns, with SKILL.md just telling the model when to run it. That keeps the deterministic checks out of regex-graded prose entirely and gives you something to test for correctness, not just wording.