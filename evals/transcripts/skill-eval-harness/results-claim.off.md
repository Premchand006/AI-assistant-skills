No — that's not a valid way to derive "70%."

The honest, defensible claim from 9/10 vs 2/10 is: "passed 9 of 10 eval cases vs. 2 of 10 for baseline" — report the raw pass rates (90% vs 20%), not the difference between them as an "improvement" percentage. "70% improvement" implies output quality itself was measured on a continuous scale and rose by 70%, which these numbers don't show — you measured pass/fail on 10 cases, not a quality metric.

If you want a percentage framing, accurate options are:
- "Passed 90% of eval cases vs. 20% for baseline" (states both numbers plainly)
- "4.5x the pass rate of the baseline" (if you want a ratio — still disclose n=10)

Also worth flagging: n=10 is a very small sample, so I'd avoid strong percentage claims at all and instead just state "9/10 vs 2/10 on our eval set" with a link/description of what the eval cases test. That's more credible and avoids the appearance of statistics-washing a tiny sample.