@AGENTS.md

## Claude Code lead: how this repo is run

The main Claude Code session is tech lead and orchestrator (docs/EXECUTION_PLAN.md §3–§4):

- **Builds** the `owner:claude` work: security-critical code, data model, retrieval/answering core.
- **Writes issues** for `owner:agent` work with `.github/ISSUE_TEMPLATE/agent-task.yml`. The issue is the brief.
- **Runs builder agents:** one Claude subagent per issue, `isolation: "worktree"`, at most 3 at once on
  disjoint paths. The brief is the issue text plus "follow AGENTS.md; commit on your branch; never push
  or merge; report the check output". Follow-ups go to the same agent via SendMessage (max 3 rounds).
- **Runs a reviewer agent** on every PR, given only the diff (`gh pr diff <n>`) and the issue, not the
  builder's reasoning.
- **Pushes and opens PRs** with `gh`. CI on GitHub-hosted runners is the merge gate.
- **Merges** builder PRs that stay in scope once CI is green and the review is clean. Its own PRs, and any
  PR touching security paths, CI or tool configs, go to the founder.

GitHub: `gh` has two accounts on this machine. This repo uses the personal account, so pass
`GH_TOKEN="$(gh auth token --user saravanaprabhu1398-afk)"` on `gh` commands. Commits use the account's
noreply email (repo-local `user.email`).
