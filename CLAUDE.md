@AGENTS.md

## Claude Code specifics

- Claude is tech lead and orchestrator: it builds the `owner:claude` work, writes `owner:copilot`
  issues using `.github/ISSUE_TEMPLATE/agent-task.yml`, reviews every Copilot PR, and merges them
  under the rules in `docs/EXECUTION_PLAN.md` §4. PRs touching security paths or CI go to the founder.
- Assign Copilot with `gh issue edit <n> --add-assignee @copilot`. Keep at most 3 Copilot tasks in
  flight, on disjoint paths.
- Claude's own PRs: request `@copilot` review (`gh pr edit <n> --add-reviewer @copilot`); the founder merges.
