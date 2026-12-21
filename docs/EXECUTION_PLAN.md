# Execution plan: Claude Code + GitHub Copilot agents

| | |
|---|---|
| Status | v0.2, 2026-12-21 |
| Product plan | `Indian_Legal_Intelligence_Platform_Plan.docx` v1.0 |
| Architecture | [`ARCHITECTURE.md`](ARCHITECTURE.md) |

This file covers **engineering execution**: what gets built, in what order, by whom, and how agent work is managed.
Business, legal and source-rights work stays with the founder and legal reviewers. Those tasks are listed here because engineering depends on them.

---

## 1. Decisions log

| Date | Decision | Source |
|---|---|---|
| 2026-12-21 | Pilot jurisdictions: **Central (`IN`) + Tamil Nadu (`IN-TN`)**. Courts: Supreme Court + Madras High Court. | Founder |
| 2026-12-21 | Claude may **merge Copilot PRs** once CI passes and Claude's review is done (rules in §4). | Founder |
| 2026-12-21 | Pilot = enterprise access through REST + MCP + admin console. Citizen and professional UIs deferred. | Recommended; adopted in the architecture |
| 2026-12-21 | Postgres-only pilot stack (full-text search + pgvector + Postgres queue). No OpenSearch or Dagster yet. | Recommended; adopted in the architecture |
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
| 5 | Build against saved fixtures until source rights are cleared | Engineering isn't blocked; Copilot's sandbox also prevents accidental scraping |
| 6 | Add the missing decisions: LLM provider/inference location, cost per answer, environments, merge policy, query-log retention | Each one blocks a later phase |
| 7 | **For Tamil Nadu specifically:** add the TN Government Gazette to the reference register; make Tamil (not Hindi) the first non-English language | The jurisdiction choice changes both |

---

## 3. Who does what

| Role | Assigned |
|---|---|
| **Claude Code** (local; tech lead / orchestrator) | Architecture, data model, security-critical code (auth, RLS/isolation, citation verifier, temporal resolution, MCP auth), retrieval and answering core, writing issues, reviewing and merging Copilot PRs, integration and debugging |
| **Copilot coding agent** (cloud; one issue → one PR) | Parsers/adapters against fixtures, CRUD endpoints, console pages, webhook dispatcher, test expansion, instrumentation, docs, IaC modules |
| **Copilot code review** | Second reviewer on every PR Claude opens |
| **You + legal reviewers** | Vertical and scope, source permissions, fixture collection through permitted access, the expert question set, legal QA, approving alerts, cloud accounts and secrets, merging Claude's own PRs |

**Rule of thumb:** if a mistake would leak tenant data, cite the wrong law, or quietly apply today's law to a past date, Claude builds it. If the task is "follow this pattern for N more things," Copilot builds it.

---

## 4. Managing Copilot agents

### Issue contract (every `owner:copilot` issue)
1. Goal in one sentence + a link to the architecture section.
2. **Pattern to copy** (an existing file) and **paths in scope**. Everything else is out of scope.
3. Acceptance criteria as commands, e.g. `uv run pytest backend/tests/ingest -q` must pass.
4. The architecture rules (§1) that apply.
5. Size: one module, roughly a ≤400-line diff.

Labels: `owner:copilot` · `owner:claude` · `owner:human` · `blocked:decision` · `phase:N`.

### Loop
```
plan phase → write issues → assign:  gh issue edit N --add-assignee @copilot
  → monitor:  gh agent-task list · gh pr checks
  → PR ready → CI green? → Claude checks out, runs tests, reviews against issue + rules
      → changes needed: "@copilot …" PR comment (max 3 rounds, then Claude takes over the branch)
      → good: Claude approves and squash-merges
  → update the board, unblock dependent issues, report progress
```

### Merge rules
| PR type | Who merges | Conditions |
|---|---|---|
| Copilot PR within its issue scope | **Claude** | CI green (lint, types, tests, import-linter; isolation and eval gates when relevant) + Claude review passed |
| Copilot PR that touches `tenancy/`, `platform/auth*`, RLS migrations, `answering/verify*`, `.github/workflows/` or anything outside its issue scope | **You** | Claude reviews and flags it; it doesn't merge |
| Claude's own PRs | **You** | Copilot review + CI green. Claude merges these too only if you extend the authority. |

### Guardrails
- At most **3 Copilot tasks in flight**, on disjoint paths. An issue isn't assigned until what it depends on is merged.
- No secrets in the Copilot environment. Fixtures and fakes only.
- Usage (premium requests + Actions minutes) is reported at the end of each phase.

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

### Phase 0: Foundation · week 0–1 · Claude only, blocks everything · **built 2026-12-21, in review**
| ID | Task | Arch § |
|---|---|---|
| F1 | Monorepo scaffold per §17: FastAPI + uv + ruff + mypy + pytest; Next.js + TS; docker-compose (Postgres 16 + pgvector, MinIO) | 3, 17 |
| F2 | `AGENTS.md` (rules, commands, conventions), `CLAUDE.md`, agent-task issue template, labels | 1 |
| F3 | CI: lint, types, tests, import-linter, Next.js build; `copilot-setup-steps.yml` | 4 |
| F4 | Core corpus schema + Alembic: works, provisions, provision versions (bitemporal + exclusion constraint), snapshots, source registry | 5 |
| F5 | Pydantic response envelope + OpenAPI stubs for the 5 endpoints; MCP server skeleton on the same services | 6, 7 |
| F6 | ADRs 001–004 extracted from the architecture (stack, version model, isolation, envelope) | n/a |
| H0 | **You:** turn on branch protection on `main` (require CI); confirm the Copilot coding agent is enabled for the repo | n/a |

### Phase 1: Thin vertical slice · weeks 1–4
**Exit:** a TN fixture → provisions with versions → indexed passages → a cited answer via `POST /v1/legal/questions` → the same answer via MCP `ask_legal_question`, plus a baseline eval report.

| ID | Task | Owner |
|---|---|---|
| S1 | Hybrid retrieval: citation shortcut + FTS + pgvector, jurisdiction/as-of filters, RRF | Claude |
| S2 | LLM gateway interface + fake provider; `understand` + `synthesize` routes | Claude |
| S3 | Citation verifier + status decision logic | Claude |
| S4 | Wire MCP tools to the services; same-answer test across REST and MCP | Claude |
| S5 | Eval harness design: question-set schema, scoring, recorded-response mode | Claude |
| C1 | India Code fixture parser (Act HTML/PDF → provision tree + version metadata) | Copilot |
| C2 | Ingestion CLI: parsed work → DB + snapshot (hash, object store) | Copilot |
| C3 | `GET /v1/legal/search` + `GET /v1/legal/sources/{id}` following the endpoint pattern | Copilot |
| C4 | Eval runner CLI → JSON + markdown report in `eval/reports/` | Copilot |
| C5 | Passage builder for statutes (heading context, denormalized filters) + tests | Copilot |
| H1 | **You + legal:** confirm the vertical; pick 2–3 works; save fixtures via permitted access; write the first 30–50 questions with expected citations | Human |

### Phase 2: Corpus and temporal model · weeks 3–8
| Task | Owner |
|---|---|
| Amendment → provision linking; as-of resolution; temporal regression framework | Claude |
| Editorial review workflow (state model + admin API) | Claude |
| Central e-Gazette adapter; **TN Gazette adapter**; Supreme Court + Madras HC judgment adapters (fixtures) | Copilot |
| Judgment passage builder (paragraph-level) | Copilot |
| Scheduled ingestion jobs on the Postgres queue | Copilot |
| Temporal regression cases (e.g. Minimum Wages Act → Code on Wages) using Claude's framework | Copilot |
| Measuring Tamil OCR quality on scanned gazettes | Claude + Copilot |
| Source permission register; verifying effective dates | You + legal |

### Phase 3: Retrieval quality · weeks 6–11 · needs D2 (LLM provider)
| Task | Owner |
|---|---|
| Real provider adapter(s), reranking, `needs_context` logic, prompt-injection defenses, tuning against the eval | Claude |
| Embedding bake-off harness | Claude |
| Response cache (tenant-keyed), per-request cost metering, OpenTelemetry instrumentation, HTML eval report | Copilot |
| Reviewing eval failures; setting thresholds | You + legal |

### Phase 4: Tenants and enterprise · weeks 9–14
| Task | Owner |
|---|---|
| OIDC/OAuth, RLS policies, tenant context middleware, MCP OAuth (protected-resource metadata, audience, scopes), isolation test framework | Claude |
| Tenant profile/coverage CRUD, API client management, RBAC endpoints | Copilot |
| Console: 5-step onboarding wizard, coverage config, users/reviewers, credentials | Copilot |
| Expanding isolation cases across every endpoint, tool, cache and log | Copilot |

### Phase 5: Change intelligence · weeks 12–17
| Task | Owner |
|---|---|
| Change classification, amendment extraction route, tenant relevance matching, impact drafts, alert state machine | Claude |
| Webhook dispatcher (HMAC, idempotency, backoff, dead-letter), email notifications | Copilot |
| Alert dashboard, reviewer queue UI, acknowledgement tracking | Copilot |
| Approving pilot alerts | Legal reviewers |

### Phase 6: Hardening and beta · weeks 15–20
| Task | Owner |
|---|---|
| Threat model, security scan, fixes; backup/restore drill | Claude |
| Load-test scripts, Terraform modules, runbooks | Copilot |
| External pen test, DPDP review, vendor DPAs, design-partner onboarding | You |

---

## 7. Risks of the agent model
| Risk | Mitigation |
|---|---|
| Copilot PRs drift from the architecture | Pattern + scoped paths in every issue; rules in `AGENTS.md`; import-linter; Claude reviews everything |
| Merge conflicts from parallel agents | ≤3 in flight, disjoint paths, dependency ordering |
| Plausible but legally wrong logic | Legal logic stays with Claude, gated by the expert eval set |
| Gates weakened by an agent PR | PRs touching CI workflows or security paths always go to you |
| Cost creep | Usage report per phase; tasks that need many rounds get split or reassigned |
| Org doesn't enable the coding agent on this repo | Checked at H0; fallback is Claude-built + Copilot review |
