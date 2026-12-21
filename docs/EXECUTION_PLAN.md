# Execution plan: Claude Code lead + Claude agent team

| | |
|---|---|
| Status | v0.3, 2026-12-21 |
| Product plan | `Indian_Legal_Intelligence_Platform_Plan.docx` v1.0 (kept outside the repo) |
| Architecture | [`ARCHITECTURE.md`](ARCHITECTURE.md) |

This file covers **engineering execution**: what gets built, in what order, by whom, and how agent work is managed.
Business, legal and source-rights work stays with the founder and legal reviewers. Those tasks are listed here because engineering depends on them.

---

## 1. Decisions log

| Date | Decision | Source |
|---|---|---|
| 2026-12-21 | Pilot jurisdictions: **Central (`IN`) + Tamil Nadu (`IN-TN`)**. Courts: Supreme Court + Madras High Court. | Founder |
| 2026-12-21 | Pilot = enterprise access through REST + MCP + admin console. Citizen and professional UIs deferred. | Recommended; adopted |
| 2026-12-21 | Postgres-only pilot stack (full-text search + pgvector + Postgres queue). | Recommended; adopted (ADR-0001) |
| 2026-12-21 | **Repo hosted on the founder's personal GitHub account, public.** It moved from a company-managed account whose enterprise policy disables GitHub-hosted Actions runners. | Founder |
| 2026-12-21 | **GitHub Copilot replaced by Claude agents.** The Claude Code lead runs builder and reviewer subagents (§4). | Founder |
| 2026-12-21 | Claude may merge agent-built PRs once CI passes and both reviews pass (rules in §4). This carries over the authority the founder gave for Copilot PRs. | Founder (carried over; confirm) |
| pending | **License.** The repo is public but unlicensed, so the code is visible but not reusable until a license is added. | Founder |
| pending | Vertical. **Assumed: employment and establishment compliance in Tamil Nadu.** | Founder (Architecture D1) |
| pending | LLM provider + inference location; cloud + data region | Founder (Architecture D2, D3) |

---

## 2. Review of the product plan

### Strengths
- **One shared stack.** The rule that REST, MCP and chat share one stack (§4) suits agent-built code: every client reuses one service.
- **The temporal model is treated as essential (§5).** It's the real differentiator from India Code's own AI search.
- **Honest limits are designed in:** abstention, `needs_context`, human-reviewed alerts. The deferred list (§3) is clear, and tenant identity comes from credentials (§6).

### Changes recommended (and reflected in the architecture)
| # | Change | Why |
|---|---|---|
| 1 | Pilot = enterprise API + MCP + thin console. Defer citizen and professional UIs. | Weeks 9–15 overloaded; the commercial milestone (§12) only needs REST + MCP + one reviewed alert |
| 2 | Postgres-only for the pilot | One datastore → simpler RLS isolation and testing, fewer moving parts |
| 3 | The provision-version data model is the first deliverable | As-of queries, citations, alerts and audit all depend on it |
| 4 | Bring the expert question set forward to weeks 1–2 | It's the acceptance test, and no agent can write it |
| 5 | Build against saved fixtures until source rights are cleared | Engineering isn't blocked; tests never touch live sources |
| 6 | Add the missing decisions: LLM provider/inference location, cost per answer, environments, merge policy, query-log retention | Each one blocks a later phase |
| 7 | **For Tamil Nadu specifically:** add the TN Government Gazette to the reference register; make Tamil (not Hindi) the first non-English language | The jurisdiction choice changes both |

---

## 3. Who does what

| Role | What it is | Assigned |
|---|---|---|
| **Claude Code: lead** | The main Claude Code session (tech lead / orchestrator) | Architecture, data model, security-critical code (auth, RLS/isolation, citation verifier, temporal resolution, MCP auth), retrieval and answering core. Also: writing issues, briefing and supervising agents, integration, pushing branches, opening and merging PRs |
| **Builder agents** | Claude Code subagents, each in its own **git worktree** (an isolated working copy on its own branch), up to 3 at once | One issue each: parsers/adapters against fixtures, CRUD endpoints, console pages, webhook dispatcher, test expansion, instrumentation, docs, IaC modules |
| **Reviewer agent** | A fresh Claude subagent that sees **only the diff and the issue**, not the builder's reasoning | An independent review of every PR, including the lead's own |
| **CI** (GitHub-hosted runners) | `.github/workflows/ci.yml` | The merge gate: lint, strict types, module boundaries, tests against Postgres, console build |
| **You + legal reviewers** | | Vertical and scope, source permissions, fixture collection through permitted access, the expert question set, legal QA, approving alerts, cloud accounts and secrets, merging the lead's own PRs and anything security-sensitive |

**Rule of thumb:** if a mistake would leak tenant data, cite the wrong law, or quietly apply today's law to a past date, the lead builds it. If the task is "follow this pattern for N more things," a builder agent builds it.

**How this differs from Copilot:** agents run on the founder's machine while a Claude Code session is open, not as background cloud workers. In exchange, they can run the full test suite against the local Postgres, they get a complete brief, and they use the same tools and rules as the lead. Their cost is token usage on the Claude plan.

---

## 4. Managing the agent team

### Issue contract: every `owner:agent` issue (the builder's brief)
1. Goal in one sentence + a link to the architecture section.
2. **Pattern to copy** (an existing file) and **paths in scope**. Everything else is out of scope.
3. Acceptance criteria as commands, e.g. `uv run pytest backend/tests/ingest -q` must pass.
4. The architecture rules (`AGENTS.md`) that apply.
5. Size: one module, roughly a ≤400-line diff.

Issues are written with `.github/ISSUE_TEMPLATE/agent-task.yml`. Labels: `owner:agent` · `owner:claude` · `owner:human` · `blocked:decision` · `phase:N`.

### Loop
```
plan phase → write issues (GitHub, public record)
  → lead starts a builder agent per issue: own worktree + branch, brief = issue + AGENTS.md
  → builder implements, runs every AGENTS.md check, commits on its branch (never pushes or merges)
  → lead checks the diff stays in scope, pushes the branch, opens the PR → CI runs
  → reviewer agent reviews diff + issue independently
      → findings: lead sends them back to the same builder (max 3 rounds, then the lead takes over)
  → CI green + reviewer clean + lead satisfied → merge per the rules below
  → close the issue, unblock dependents, start the next builder
```

### Merge rules
| PR type | Who merges | Conditions |
|---|---|---|
| Builder PR within its issue scope | **Claude (lead)** | CI green + reviewer agent has no unresolved findings + lead review |
| Any PR touching `tenancy/`, `platform/db.py`, auth, RLS migrations, citation verification, `.github/workflows/`, tool configs in `pyproject.toml`, or anything outside its issue scope | **You** | Lead and reviewer flag it; Claude doesn't merge |
| The lead's own PRs | **You** | CI green + reviewer agent. Claude merges these too only if you extend the authority |

### Guardrails
- **At most 3 builder agents at a time**, on disjoint paths, each in its own worktree. An issue isn't started until what it depends on is merged.
- Builders never push, merge, change CI or tool configs, or add dependencies without saying so.
- Parallel DB tests are safe: each test session creates and drops its own throwaway database on the shared local Postgres.
- No secrets in briefs, worktrees, fixtures or logs.
- Token usage is reported at the end of each phase. Tasks that need many review rounds get split or taken over by the lead.

---

## 5. Pilot corpus (Tamil Nadu, assumed vertical)

The **candidate** list below is for the legal lead to confirm, trim or extend. Engineering starts with 2–3 works.

| Layer | Candidate works | Why |
|---|---|---|
| Central | The four Labour Codes (Wages; Industrial Relations; Social Security; Occupational Safety, Health and Working Conditions) + central rules | The current employment law |
| Central, historical | Predecessor Acts the Codes replaced (e.g. Minimum Wages Act, 1948; Payment of Wages Act, 1936) | Proves the as-of model across the transition |
| Tamil Nadu | TN Shops and Establishments Act, 1947; TN Industrial Establishments (National and Festival Holidays) Act, 1958; TN Labour Welfare Fund Act, 1972; TN Industrial Establishments (Conferment of Permanent Status to Workmen) Act, 1981; TN rules under the Labour Codes | State obligations for TN employers |
| TN notifications | Minimum-wage and VDA revisions for scheduled employments | Best first **change-alert** use case: frequent and effective-dated |
| Judgments | A small curated set of Supreme Court and Madras High Court judgments interpreting the above | Interpretation layer |

---

## 6. Phased backlog

Timeline follows the product plan's 16–20-week estimate (§9). Human gates (source rights, legal review) are the critical path, not agent throughput.

### Phase 0: Foundation · week 0–1 · lead only · **built 2026-12-21, in review**
| ID | Task | Arch § |
|---|---|---|
| F1 | Monorepo scaffold per §17: FastAPI + uv + ruff + mypy + pytest; Next.js + TS; docker-compose (Postgres 16 + pgvector, MinIO) | 3, 17 |
| F2 | `AGENTS.md` (rules, commands, conventions), `CLAUDE.md`, agent-task issue template, labels | 1 |
| F3 | CI: lint, types, tests, import-linter, Next.js build | 4 |
| F4 | Core corpus schema + Alembic: works, provisions, provision versions (bitemporal + exclusion constraint), snapshots, source registry | 5 |
| F5 | Pydantic response envelope + OpenAPI stubs for the 5 endpoints; MCP server on the same services; per-request unit of work with tenant context | 6, 7 |
| F6 | ADRs 001–004 extracted from the architecture (stack, version model, isolation, envelope) | n/a |
| H0 | **You:** merge the Phase 0 PR, then turn on branch protection for `main` (require the CI checks) | n/a |

### Phase 1: Thin vertical slice · weeks 1–4
**Exit:** a TN fixture → provisions with versions → indexed passages → a cited answer via `POST /v1/legal/questions` → the same answer via MCP `ask_legal_question`, plus a baseline eval report.

| ID | Task | Owner |
|---|---|---|
| S1 | Hybrid retrieval: citation shortcut + FTS + pgvector, jurisdiction/as-of filters, RRF | Lead |
| S2 | LLM gateway interface + fake provider; `understand` + `synthesize` routes | Lead |
| S3 | Citation verifier + status decision logic | Lead |
| S4 | Wire MCP tools to the services; same-answer test across REST and MCP | Lead |
| S5 | Eval harness design: question-set schema, scoring, recorded-response mode | Lead |
| A1 | India Code fixture parser (Act HTML/PDF → provision tree + version metadata) | Agent |
| A2 | Ingestion CLI: parsed work → DB + snapshot (hash, object store) | Agent |
| A3 | `GET /v1/legal/sources/{id}` (`corpus.get_source`), then `GET /v1/legal/search` once S1 lands | Agent |
| A4 | Eval runner CLI → JSON + markdown report in `eval/reports/` | Agent |
| A5 | Passage builder for statutes (heading context, denormalized filters) + tests | Agent |
| H1 | **You + legal:** confirm the vertical; pick 2–3 works; save fixtures via permitted access; write the first 30–50 questions with expected citations | Human |

**Can start as soon as Phase 0 merges, before any fixtures exist:** A3 (`get_source`, tested with synthetic data) and A5 (passage builder). They run in parallel with the lead's S1–S3.

### Phase 2: Corpus and temporal model · weeks 3–8
| Task | Owner |
|---|---|
| Amendment → provision linking; as-of resolution; temporal regression framework | Lead |
| Editorial review workflow (state model + admin API) | Lead |
| Central e-Gazette adapter; **TN Gazette adapter**; Supreme Court + Madras HC judgment adapters (fixtures) | Agent (one per adapter) |
| Judgment passage builder (paragraph-level) | Agent |
| Scheduled ingestion jobs on the Postgres queue | Agent |
| Temporal regression cases (e.g. Minimum Wages Act → Code on Wages) using the lead's framework | Agent |
| Measuring Tamil OCR quality on scanned gazettes | Lead + Agent |
| Source permission register; verifying effective dates | You + legal |

### Phase 3: Retrieval quality · weeks 6–11 · needs D2 (LLM provider)
| Task | Owner |
|---|---|
| Real provider adapter(s), reranking, `needs_context` logic, prompt-injection defenses, tuning against the eval | Lead |
| Embedding bake-off harness | Lead |
| Response cache (tenant-keyed), per-request cost metering, OpenTelemetry instrumentation, HTML eval report | Agent |
| Reviewing eval failures; setting thresholds | You + legal |

### Phase 4: Tenants and enterprise · weeks 9–14
| Task | Owner |
|---|---|
| OIDC/OAuth, RLS policies, tenant context middleware, MCP OAuth (protected-resource metadata, audience, scopes), isolation test framework | Lead |
| Tenant profile/coverage CRUD, API client management, RBAC endpoints | Agent |
| Console: 5-step onboarding wizard, coverage config, users/reviewers, credentials | Agent |
| Expanding isolation cases across every endpoint, tool, cache and log | Agent |

### Phase 5: Change intelligence · weeks 12–17
| Task | Owner |
|---|---|
| Change classification, amendment extraction route, tenant relevance matching, impact drafts, alert state machine | Lead |
| Webhook dispatcher (HMAC, idempotency, backoff, dead-letter), email notifications | Agent |
| Alert dashboard, reviewer queue UI, acknowledgement tracking | Agent |
| Approving pilot alerts | Legal reviewers |

### Phase 6: Hardening and beta · weeks 15–20
| Task | Owner |
|---|---|
| Threat model, security scan, fixes; backup/restore drill | Lead |
| Load-test scripts, Terraform modules, runbooks | Agent |
| External pen test, DPDP review, vendor DPAs, design-partner onboarding | You |

---

## 7. Risks of the agent model
| Risk | Mitigation |
|---|---|
| Agent code drifts from the architecture | Pattern + scoped paths in every brief; rules in `AGENTS.md`; import-linter in CI; reviewer agent + lead review |
| Claude reviewing Claude misses the same things | The reviewer sees only the diff and the issue, never the builder's reasoning. Machine gates (strict types, boundaries, parity, isolation, eval set) don't depend on judgment. You review every security-path PR. |
| Merge conflicts from parallel agents | Separate worktrees, ≤3 at once, disjoint paths, dependency ordering |
| Plausible but legally wrong logic | Legal logic stays with the lead and is gated by the expert eval set |
| Gates weakened by an agent change | PRs touching CI, tool configs or security paths always go to you |
| Work only moves while a session is open | Phases are planned as working sessions; long tasks run as background agents within a session |
| Token cost | ≤3 agents at once; usage reported per phase; struggling tasks get split or taken over |
| A public repo invites outside pull requests | CI runs on GitHub-hosted runners only; no self-hosted runners; branch protection on `main` |
