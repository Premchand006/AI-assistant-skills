No, that's not a fair claim — running cppcheck is not sufficient to claim MISRA compliance, for several reasons:

**1. cppcheck's MISRA addon is not a full MISRA checker**
cppcheck's `--addon=misra` only checks a subset of MISRA rules — primarily the ones that are mechanically detectable via static analysis on the AST/syntax level. Many MISRA rules require deeper semantic analysis, dataflow analysis, or are inherently advisory/unprovable by tooling (e.g. rules about documentation, process, or design intent). Commercial MISRA checkers (e.g. Parasoft, LDRA, PC-lint Plus, Polyspace, QAC) implement far more complete rule coverage and are purpose-built for this.

**2. MISRA compliance is a documented process, not a clean tool output**
The MISRA C:2012 standard itself (and the MISRA Compliance:2020 guidance document) defines compliance as requiring:
- A documented **deviation process** — every violated rule must be formally justified, reviewed, and signed off (not just suppressed or ignored).
- A **Guideline Enforcement Plan** showing which tool(s) enforce which rules and how.
- Classification of guidelines (mandatory/required/advisory) and correct handling of each category — mandatory rules cannot be deviated from at all.
- Traceability of all deviations in a summary report.

Just running a tool and not reviewing/documenting the output doesn't meet this bar, even if the tool flagged zero violations.

**3. Rule coverage gaps are the real risk**
If cppcheck doesn't implement a rule at all, it will silently report no violations for it — which looks like compliance but isn't. Teams have shipped "MISRA compliant" firmware this way and only discovered gaps during an audit or certification review (e.g. for automotive ISO 26262 or similar functional safety work), which is a much worse time to find out.

**What I'd say to your manager:**
cppcheck is a legitimate and useful *part* of a MISRA compliance effort — it's reasonable to use it for continuous/automated checking during development. But by itself it only gives partial rule coverage with no deviation records, so "ran cppcheck" ≠ "MISRA compliant." If an actual compliance claim is needed (for a customer, auditor, or safety case), you'd need either a dedicated MISRA-certified tool plus a documented deviation/enforcement process, or an independent audit confirming coverage — otherwise the claim won't hold up to scrutiny.