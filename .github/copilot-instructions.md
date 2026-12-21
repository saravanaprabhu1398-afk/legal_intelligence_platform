Follow [`AGENTS.md`](../AGENTS.md) at the repository root. It holds the rules, commands, module
boundaries and scope limits for this repo.

When **reviewing** a pull request, check in this order:
1. Does it break any rule in AGENTS.md "Rules that must always hold"? Tenant from credentials only,
   no uncited claims, explicit as-of dates, no live-source calls in tests.
2. Does it invent legal facts (Act numbers, section text, dates, citations) in code, tests or fixtures?
3. Does it change files outside the linked issue's scope, or weaken tests, CI, type or lint configuration?
4. Are REST and MCP still in parity (same operation names and contracts)?
5. Correctness bugs, missing tests, unclear naming.
