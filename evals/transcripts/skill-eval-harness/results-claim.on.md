No — that phrasing isn't supportable from this result, for a few reasons:

1. **"70%" implies a precise, generalizable effect size.** What you actually have is 9/10 vs 2/10 on a small, hand-picked set of cases. The skill's own doc is explicit about this: cases are "selected adversarially" (chosen because the model tends to get them wrong), so this is "a floor on a biased sample, not a success rate." Subtracting 2/10 from 9/10 and calling it "70% improvement in output quality" converts a biased-sample pass-rate difference into a claim about quality in general, which the data doesn't support.

2. **Pass/fail on regex graders ≠ "output quality."** These are deterministic checks (`must_match`, `must_not_match`, etc.) against specific substance markers you wrote. They tell you whether the skill-on answer hit the right approach/avoided the known-bad one on these 10 prompts — not a continuous quality metric that a percentage improvement implies.

3. **N=10 is tiny.** A 7-case swing on 10 trials has wide uncertainty. Stating "70%" as if it's a stable, repeatable figure overstates confidence.

4. **No model/version stated.** The skill doc requires reporting "the model and version, how many cases ran, how they were chosen, and what the graders actually check," because results don't transfer between models. A bare "70%" strips all of that context, which is misleading on its own even if the arithmetic were valid.

What you *can* honestly say, e.g. in a README:

> On a 10-case usefulness eval (adversarially selected to probe known failure modes) run against Claude Sonnet 5.5, the skill passed 9/10 cases versus 2/10 for the same model without it. This is not a general success rate — see `evals/` for the cases and graders.

If you want a defensible quantitative claim, run more cases, mix in some that aren't adversarially selected (so you're not only sampling the model's weak spots), and report pass-rate deltas with the caveats above — not a single rounded percentage.