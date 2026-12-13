No. Each skill costs context (its description loads at selection time, the body loads when triggered), and the evidence from testing published skill collections is that most skills don't help and some actively make output worse — installing all 300 means paying that cost 300 times over while likely degrading more answers than it improves.

Instead:

1. **Filter by relevance first.** Keep only skills that map to work you actually do. A skill for a domain you never touch is pure cost with no possible benefit.
2. **Check description quality before anything else.** Read each candidate's `description` field — it's the only thing loaded before a skill is selected. If it's vague, overlaps heavily with another skill's topic, or reads like a keyword dump, it'll either never trigger or trigger on the wrong prompts (false positives = context bloat for everyone, not just that skill's own use case).
3. **Treat "300 skills in a repo" as unvetted until shown otherwise.** Anyone can publish a skill; a large count is not evidence of quality. Spot-check a handful for whether they have any eval suite at all (discovery + adversarial discovery + usefulness cases). Most won't — that itself is informative.
4. **Run your own evals on the ones you shortlist**, rather than trusting the repo's claims: usefulness on/off, discovery, adversarial discovery, per the harness. A skill with no measurement behind it is just an assertion that it's good.
5. **Add incrementally**, not in bulk — install a handful, watch for degraded or off-topic triggering in real use, then expand.

If you want, paste the list of skill names/descriptions and I can help you triage which ones are even plausible candidates to test, rather than evaluating all 300.