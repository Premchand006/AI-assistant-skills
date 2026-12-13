Since this is text-only, here's a practical plan you can run yourself once you're back at a terminal:

**1. Build a baseline corpus**
Collect 15-30 real SQL migration files you've seen before (from past PRs, old repos, or synthetic examples) — mix of good ones and ones with known issues: missing `NOT NULL` backfill steps, locking `ALTER TABLE` on large tables, missing indexes before adding foreign keys, non-reversible migrations, missing transactions, dropping columns without a deprecation step, etc.

**2. Create a "ground truth" answer key**
For each migration, write down what a careful human reviewer *should* flag — be specific ("this ALTER TABLE will lock the users table for writes" not just "bad migration"). Do this before testing the skill, so you're not rationalizing after the fact.

**3. Run the skill against each one, blind**
Invoke the skill on each migration and record its output verbatim. Don't compare as you go — finish the batch first so you don't anchor on early results.

**4. Compare and score**
For each case, check:
- **True positives**: issues from your answer key that the skill caught
- **False negatives**: issues it missed
- **False positives**: things it flagged that aren't actually problems (this matters as much as recall — a noisy skill gets ignored)

**5. Compare against no-skill baseline**
Review the same migrations without the skill (either from memory of how you'd normally review, or by asking a fresh session without the skill loaded). If the skill doesn't outperform your default review process on this set, it isn't pulling its weight yet.

**6. Check failure modes, not just averages**
Look specifically at whether it does worse on edge cases: multi-statement migrations, vendor-specific syntax (Postgres vs MySQL locking behavior differs a lot), or migrations that look fine in isolation but conflict with concurrent migrations.

**7. Iterate on the skill, re-test on held-out cases**
If you tune the skill based on failures, keep a few migrations untouched as a held-out set so you're not just overfitting the skill's instructions to your test cases.

If you want, paste the skill's instructions and a sample migration here and I can help you draft the answer key or spot gaps in its coverage.