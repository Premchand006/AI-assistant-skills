Depends on what "query" means here:

**Use an MCP server if:**
- The metrics API needs live, structured access — arbitrary queries, pagination, auth tokens, multiple endpoints — not just a canned call.
- You want this available across multiple tools/clients (Claude Desktop, Claude Code, other MCP-compatible apps), not just inside one skill invocation.
- The API surface is non-trivial (schemas, filters, multiple resources) and benefits from being exposed as proper tools with typed parameters that Claude can call repeatedly and compose.

**Use a Skill if:**
- The "query" is really a packaged workflow — e.g., "fetch last 7 days of error rate, compute week-over-week delta, format as markdown table" — and the HTTP calls are incidental implementation detail inside a script the skill invokes.
- You want it scoped to Claude Code/Claude.ai specifically, versioned with the project, and reviewable as a file in the repo.
- You don't want to run and maintain a long-lived server process.

**Recommendation:** if Claude needs open-ended, repeated access to your metrics API (different queries, filters, time ranges decided at runtime), build an MCP server — that's exactly the use case MCP is designed for, and it'll be reusable beyond just this one skill. If instead you have a handful of fixed report-style queries, a skill with a small script that calls the API is simpler and has less operational overhead (no server to host/auth/maintain).

Given it's an *internal* metrics API with presumably several endpoints and filters, I'd lean MCP server unless you can tell me the use case is narrowly one or two fixed reports.