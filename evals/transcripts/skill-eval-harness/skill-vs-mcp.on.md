Neither framing is quite right — this is an MCP server, not a skill, and the two solve different problems.

A skill packages *knowledge and procedure* that lives in the model's context: instructions, reference docs, scripts. It doesn't give Claude a new capability to call your metrics API — it can only describe how to use a capability that already exists. If Claude has no way to actually reach your internal API (no tool, no network access), a skill just produces confident-sounding prose about metrics it never queried.

An MCP server gives Claude the actual tool call — a connector that hits your internal metrics API and returns real data. That's the part you're missing, and it's the part that matters here.

Where a skill *could* still help, once the MCP server exists: your metrics API probably has its own vocabulary — specific metric names, how to construct a query (time windows, filters, aggregation), which endpoint to use for which question, how to interpret a weird-looking result. That's exactly the kind of domain procedure a skill is for, layered on top of the MCP tool. The MCP server is the hand; the skill is the person telling it how to grip.

So: build the MCP server first (it's the thing that makes any of this real), and only write a skill afterward if you find Claude using the tool correctly but querying or interpreting it wrong in ways a written procedure would fix — don't write the skill speculatively, write it against actual wrong answers you've observed.