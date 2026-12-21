# Product architecture: Indian Legal Intelligence Platform (pilot)

| | |
|---|---|
| Status | Draft v0.1, 2026-12-21 |
| Based on | `Indian_Legal_Intelligence_Platform_Plan.docx` v1.0, §3–§8 |
| Execution plan | [`EXECUTION_PLAN.md`](EXECUTION_PLAN.md) |
| Audience | Founder, legal lead, engineers, coding agents (Claude Code lead and agents) |

---

## 0. Scope this architecture serves

| Dimension | Pilot decision |
|---|---|
| Jurisdictions | **Union of India (`IN`) + Tamil Nadu (`IN-TN`)**, using ISO 3166-2 codes. The schema supports any state; adding one is a data and config change, not a code change. |
| Courts | Supreme Court of India; Madras High Court (Principal Seat + Madurai Bench) |
| Vertical (assumed, confirm) | Employment and establishment compliance for organizations operating in Tamil Nadu |
| Clients | REST API, remote MCP server, enterprise admin console + legal-reviewer queue |
| Deferred, built on the same APIs | Citizen chat, professional research workspace, embeddable widget |
| Language | English is the authoritative text for the pilot. The model stores Tamil versions from day one, since Tamil Nadu publishes in both. I recommend Tamil rather than Hindi as the first non-English language for this jurisdiction. |

---

## 1. Architectural rules that must always hold

These are enforced in code and CI and repeated in `AGENTS.md`. Every PR, human- or agent-written, is reviewed against them.

1. **One reasoning path.** REST, MCP, the admin console and future chat all call the same `answering` and `retrieval` services. Interface packages contain no business logic. This is enforced with `import-linter` contracts.
2. **Tenant identity comes only from validated credentials.** Request bodies never choose the tenant. Postgres row-level security (RLS) enforces isolation even if application code is wrong.
3. **No uncited legal claims.** Every claim maps to a stored passage, from a provision version in force on `as_of_date`, with a quoted span. Deterministic code checks the span; the LLM doesn't check itself.
4. **Time is explicit.** Every query resolves an `as_of_date`. Retrieval never returns a version that wasn't in force on that date. "Today" is a visible default, never a silent assumption.
5. **Sources are immutable and permitted.** Raw source files are stored by SHA-256 hash and never overwritten. Ingestion refuses any source whose permission status in the source registry isn't cleared.
6. **Corpus changes are reviewed.** No amendment reaches the served corpus, and no alert reaches a customer, without a recorded human approval.
7. **Retrieved text is data, not instructions.** Legal text, tenant documents and tool inputs never change policy, scope or authorization.
8. **Every answer is reproducible.** An answer record stores the corpus knowledge time, model, prompt template version and evidence, so it can be reconstructed for audit.

---

## 2. System context

```mermaid
flowchart TB
    subgraph Clients
        EA["Enterprise apps<br/>(REST)"]
        AG["External AI agents<br/>(MCP)"]
        CON["Admin console +<br/>reviewer queue"]
        LATER["Citizen / professional UI<br/>(deferred)"]
    end

    subgraph LIP["Legal Intelligence Platform"]
        API["api service<br/>REST · MCP · Admin API"]
        WRK["worker service<br/>ingest · index · changes · webhooks · eval"]
        PG[("PostgreSQL 16<br/>pgvector · FTS · RLS")]
        OBJ[("Object storage<br/>raw source snapshots")]
    end

    subgraph External
        IDP["OIDC identity provider"]
        LLM["LLM provider(s)<br/>via gateway"]
        SRC["Official sources<br/>India Code · e-Gazette · TN Gazette<br/>SCI · Madras HC"]
        HOOK["Customer webhook endpoints"]
    end

    EA --> API
    AG --> API
    CON --> API
    LATER -.-> API
    API --> PG
    API --> LLM
    API --> IDP
    WRK --> PG
    WRK --> OBJ
    WRK --> LLM
    WRK --> SRC
    WRK --> HOOK
```

---

## 3. Deployable units

Following the product plan (§4): a **modular monolith plus separate async workers**, not microservices. Module boundaries are enforced so a module can be split out later without a rewrite.

| Unit | Runtime | Responsibilities | Scales on |
|---|---|---|---|
| `api` | Python 3.12, FastAPI, Uvicorn | REST `/v1/*`, MCP `/mcp` (Streamable HTTP, stateless), Admin API `/admin/v1/*`, health | Request concurrency |
| `worker` | Same codebase, different entrypoint | Ingestion, embedding, change detection, alert fan-out, webhook delivery, scheduled eval runs | Queue depth |
| `console` | Next.js + TypeScript | Tenant onboarding, coverage config, credentials, reviewer queue, alert dashboard | Rarely |
| PostgreSQL 16 | Managed, with `pgvector`, `pg_trgm`, `btree_gist` | Corpus, tenancy, audit, passages + vectors, **job queue** | Vertical first |
| Object storage | S3-compatible (MinIO locally) | Raw source files, parser outputs, eval reports | n/a |

**Job queue:** a Postgres-backed queue (Procrastinate, or a `jobs` table with `SKIP LOCKED`) with periodic tasks. There's no Redis and no Dagster/Airflow for the pilot (Execution plan, recommendation 2).

---

## 4. Backend modules

Code lives in `backend/src/lip/`. Arrows show **allowed** imports; `import-linter` fails CI on anything else.

```mermaid
flowchart LR
    subgraph interfaces
        REST[interfaces.rest]
        MCP[interfaces.mcp]
        ADM[interfaces.admin]
    end
    subgraph application
        ANS[answering]
        RET[retrieval]
        TEN[tenancy]
        CHG[changes]
        ING[ingest]
    end
    subgraph domain
        COR[corpus]
        LLMM[llm]
        AUD[audit]
        DEL[delivery]
    end
    PLT[platform<br/>db · config · auth · telemetry]

    REST --> ANS & RET & TEN & CHG
    MCP --> ANS & RET & CHG
    ADM --> TEN & CHG & ING
    ANS --> RET & COR & LLMM & AUD & TEN
    RET --> COR
    CHG --> COR & TEN & LLMM & DEL & AUD
    ING --> COR & LLMM
    TEN --> AUD
    COR & LLMM & AUD & DEL & TEN --> PLT
```

| Module | Owns | Key public interface |
|---|---|---|
| `corpus` | Works, provisions, provision versions, amendments, commencements, judgments, source snapshots, source registry | `get_provision(id, as_of)`, `get_work_versions(work_id)`, `record_snapshot(...)` |
| `ingest` | Source adapters, parsers, normalization, structural QA | `SourceAdapter.list_new / fetch / parse` |
| `retrieval` | Passage building, indexing, hybrid search, filters, fusion, reranking | `search(query, scope, as_of, k) -> [ScoredPassage]` |
| `answering` | Query understanding, scope check, grounded synthesis, citation verification, status decision | `answer(question, context) -> LegalAnswer` |
| `llm` | Provider-agnostic gateway, routes, prompt templates, cost metering | `run(route, inputs) -> RouteResult` |
| `tenancy` | Tenants, profiles, coverage, users, roles, API clients, policy resolution | `resolve_policy(principal) -> TenantPolicy` |
| `changes` | Change detection, editorial review, tenant relevance, impact drafts, alert lifecycle | `detect(snapshot)`, `approve(alert_id, reviewer)` |
| `delivery` | Webhooks (signed, idempotent, retried), email | `dispatch(event)` |
| `audit` | Append-only audit events, answer records, query logs (subject to the tenant's privacy settings) | `record(event)` |
| `interfaces.*` | HTTP/MCP adapters only: parsing, auth context, serialization | n/a |
| `platform` | DB sessions (sets the tenant context), settings, OIDC/JWT validation, OpenTelemetry | n/a |

---

## 5. Legal knowledge model

This is the most important design in the system (Execution plan, recommendation 3). It follows the **Akoma Ntoso / FRBR** idea:

- **Work**: the abstract law, e.g. a specific Act.
- **Expression**: its text in one language, in force for a date range.
- **Manifestation**: a specific source file.

### 5.1 Entities

```mermaid
erDiagram
    LEGAL_WORK ||--o{ PROVISION : contains
    LEGAL_WORK ||--o{ LEGAL_WORK : "parent_of (rules under act)"
    PROVISION ||--o{ PROVISION : "parent_of"
    PROVISION ||--o{ PROVISION_VERSION : "has versions"
    PROVISION_VERSION }o--|| SOURCE_SNAPSHOT : "evidenced by"
    PROVISION_VERSION ||--o{ PASSAGE : "indexed as"
    AMENDMENT_EVENT }o--|| LEGAL_WORK : "amending work"
    AMENDMENT_EVENT ||--o{ PROVISION_VERSION : "creates or closes"
    AMENDMENT_EVENT }o--|| SOURCE_SNAPSHOT : "evidenced by"
    JUDGMENT ||--o{ PASSAGE : "indexed as"
    JUDGMENT }o--o{ PROVISION : "interprets"
    SOURCE_SNAPSHOT }o--|| SOURCE_REGISTRY : "from"

    LEGAL_WORK {
        text work_id PK "e.g. in-tn/act/1947/NN"
        text work_type "act|rule|regulation|notification|order"
        text jurisdiction "IN | IN-TN"
        text title
        text issuer
        text status "in_force|partially_in_force|not_in_force|repealed"
        text canonical_url
    }
    PROVISION {
        uuid id PK
        text work_id FK
        text eid "stable path e.g. sec_5__subsec_1__cl_a"
        text kind "part|chapter|section|subsection|clause|schedule"
        uuid parent_id FK
        int ordinal
    }
    PROVISION_VERSION {
        uuid id PK
        uuid provision_id FK
        text language "en|ta"
        bool authoritative
        text body
        daterange valid_period "when the law applies"
        tstzrange recorded_period "when the corpus believed it"
        text status "in_force|not_commenced|omitted|repealed"
        uuid amendment_event_id FK
        uuid source_snapshot_id FK
        text text_sha256
    }
    AMENDMENT_EVENT {
        uuid id PK
        text amending_work_id FK
        text action "insert|substitute|omit|repeal|commence"
        date notified_on
        date effective_on
        text review_status "pending|approved|rejected"
        text reviewer
    }
    SOURCE_SNAPSHOT {
        uuid id PK
        text source_id FK
        text url
        timestamptz retrieved_at
        text sha256
        text object_uri
        text parser_version
    }
    SOURCE_REGISTRY {
        text source_id PK
        text access_method
        text permission_status "cleared|pending|denied"
        text refresh_cadence
    }
    JUDGMENT {
        uuid id PK
        text court "SCI|MHC"
        text bench
        text case_number
        text neutral_citation
        date decided_on
    }
    PASSAGE {
        uuid id PK
        uuid provision_version_id FK
        uuid judgment_id FK
        uuid tenant_id "NULL = public corpus"
        text text
        tsvector tsv
        vector embedding
        daterange valid_period "denormalized for filtering"
        text jurisdiction
    }
```

### 5.2 Rules for time

- **Two timelines (bitemporal).**
  - `valid_period` says *when the law applies*. It drives every `as_of_date` query.
  - `recorded_period` says *when our corpus held that belief*. A correction closes the old row and inserts a new one; nothing is updated in place.
  - Together these make past answers reproducible (rule 8).
- **The database enforces no overlaps.** Two current versions of the same provision and language can never both be valid on the same date:
  ```sql
  ALTER TABLE provision_version ADD CONSTRAINT one_version_per_day
    EXCLUDE USING gist (provision_id WITH =, language WITH =, valid_period WITH &&)
    WHERE (upper_inf(recorded_period));
  ```
- **Partial commencement** is recorded per provision, not per Act. An Act can be "in force" for some sections and `not_commenced` for others.
- **Repeals keep history.** Repealed provisions keep their versions, so `as_of` queries before the repeal date still resolve. Savings and transition clauses are linked as relations, and answers surface them as warnings.
- **Worked example (the differentiator).** Ask for minimum-wage law with `as_of = 2025-06-01` and the system resolves to the Minimum Wages Act, 1948. Ask with an `as_of` after the Code on Wages, 2019 commenced and it resolves to the Code. Either way it flags transition and savings provisions. The legal lead verifies the exact commencement notifications.

### 5.3 Passages: what retrieval searches

- **Statutes:** one passage per lowest meaningful unit (sub-section or clause), with the ancestor headings prepended for context. Each passage carries `provision_version_id`, plus a copy of `valid_period`, `jurisdiction` and `work_type` for filtering.
- **Judgments:** paragraph-level passages that keep paragraph numbers, so citations can point to "¶ 23". Metadata: court, bench, date, neutral citation, and the provisions the judgment interprets.
- Passages are **derived data** and can be rebuilt from versions at any time. Changing the embedding model means building a new passage index, not migrating the old one.

---

## 6. Query and answer pipeline

```mermaid
flowchart TB
    Q["Question + principal"] --> P["1 · Resolve policy<br/>tenant coverage, roles, model policy"]
    P --> U["2 · Understand query<br/>intent · jurisdiction · as_of · material facts"]
    U -->|missing material fact| NC["status: needs_context<br/>+ clarifying questions"]
    U --> S["3 · Scope check"]
    S -->|outside coverage| UN["status: unsupported"]
    S --> R["4 · Hybrid retrieval<br/>citation lookup + FTS + vector<br/>filtered by jurisdiction & as_of"]
    R --> RR["5 · Fuse (RRF) + rerank"]
    RR --> G["6 · Grounded synthesis<br/>claims with cited spans"]
    G --> V["7 · Citation verifier (deterministic)"]
    V -->|essential claim unsupported| IE["status: insufficient_evidence"]
    V --> F["8 · Status, warnings,<br/>human_review_required"]
    F --> A["9 · Persist answer record → audit"]
    A --> OUT["LegalAnswer envelope"]
```

| Step | Notes |
|---|---|
| 2 · Understand | Structured LLM output: `intent`, `jurisdictions[]` (explicit, otherwise the tenant's operating states), `as_of_date` (explicit, otherwise the incident date, otherwise today, flagged), and `missing_facts[]` (e.g. establishment size, employee category) that the answer depends on. |
| 4 · Retrieve | **Citation shortcut:** text like "section 2(y) of the Code on Wages" is parsed and looked up directly. **Lexical:** Postgres full-text search plus trigram matching on titles and identifiers. **Semantic:** pgvector, using iterative index scans so filtered queries keep recall. All three are filtered by `valid_period @> as_of` and the jurisdictions allowed by policy. |
| 6 · Synthesize | Passages go to the model as citable documents. The gateway normalizes the output into `claims[]`, each with `passage_id` + `cited_text`. With Claude this uses native citations on `search_result` blocks (§11). |
| 7 · Verify | For each claim: the passage was in the retrieved set; `cited_text` is a normalized substring of the passage text; its version is valid on `as_of`; the identifier matches. Failing claims are dropped. If an essential claim is dropped, the status becomes `insufficient_evidence`. |
| 8 · Flags | `human_review_required` when the topic is high-stakes (dismissal, penalties, criminal exposure), authorities conflict, or the answer applies a transition period. |

### Response envelope (all clients)
```json
{
  "request_id": "req_01J...",
  "status": "answered | needs_context | insufficient_evidence | unsupported",
  "applied_jurisdiction": ["IN", "IN-TN"],
  "as_of_date": "2026-12-21",
  "as_of_source": "explicit | incident_date | default_today",
  "answer": { "summary": "...", "claims": [
    { "text": "...", "evidence": [
      { "passage_id": "...", "work_id": "...", "provision_eid": "sec_5",
        "source_version_id": "...", "cited_text": "...", "canonical_url": "..." } ] } ] },
  "clarifying_questions": [],
  "warnings": [{ "code": "TRANSITION_PERIOD", "message": "..." }],
  "human_review_required": false,
  "retrieved_at": "2026-12-21T10:15:00Z",
  "corpus_knowledge_time": "2026-12-20T23:00:00Z"
}
```
The tenant is **never** a field in the request. It comes from the credential (rule 2).

---

## 7. Integration surfaces

### 7.1 REST (OpenAPI-first, `/v1`)
| Operation | Scope | MCP tool |
|---|---|---|
| `POST /v1/legal/questions` | `legal:read` | `ask_legal_question` |
| `GET /v1/legal/search` | `legal:read` | `search_indian_law` |
| `GET /v1/legal/sources/{id}` | `legal:read` | `get_legal_source` |
| `GET /v1/legal/changes` | `legal:read` | `get_law_amendments` |
| `GET /v1/compliance/updates` | `compliance:read` | `get_compliance_updates` |

The OpenAPI spec is generated from Pydantic models and checked into the repo. CI fails if it changes without a version bump.

### 7.2 Remote MCP
- Mounted on the same FastAPI app at `/mcp`, using the official MCP Python SDK in **stateless Streamable HTTP** mode. Target the protocol revision cited in the product plan [S7] and verify against the SDK version when building.
- Each tool is a thin wrapper over the same service function its REST twin calls. Tool input/output schemas come from the same Pydantic models.
- **Authorization:** the MCP server acts as an OAuth 2.1 resource server. It publishes Protected Resource Metadata, validates token issuer, audience (the resource indicator) and expiry, and checks per-tool scopes. Rate limits are per tenant and per client.
- **Read-only for the pilot.** Any tool that changes state later needs separate scopes and an explicit human-confirmation step (product plan §6).

### 7.3 Admin API (`/admin/v1`)
Used by the console: onboarding, coverage profile, users and roles, API clients, the reviewer queue, alert approvals. Every mutation writes an audit event.

### 7.4 Webhooks
Events: `legal_change.approved`, `legal_change.retracted`, `legal_review.requested`.
- Payloads are signed with HMAC-SHA256 (`X-LIP-Signature`, timestamped to prevent replay) and carry an `Idempotency-Key`.
- Failed deliveries retry with exponential backoff and jitter for up to 24 h, then go to a dead-letter table shown in the console.
- Every attempt is audited.

---

## 8. Tenancy, identity and access

| Role | Scope |
|---|---|
| `platform_admin` | Operates the platform; no default access to tenant data |
| `platform_editor` | Reviews corpus changes (editorial gate) |
| `tenant_admin` | Configures their tenant, credentials and reviewers |
| `tenant_reviewer` | Approves applicability and alerts for their tenant |
| `tenant_member` | Asks questions within the tenant's coverage |
| `integration_client` | A machine client (REST/MCP) with explicit scopes |

**Authentication:** OIDC for console users (tenant SSO from the pilot onward) and OAuth client credentials for integrations. JWTs are validated for issuer, audience, expiry and signature using cached JWKS. MFA is required for admin roles.

**How isolation is enforced (rule 2):**
1. Middleware derives `tenant_id` from the validated token. Each transaction then runs `SELECT set_config('app.tenant_id', :tenant_id, true)`.
2. Every tenant-scoped table has `ENABLE` + `FORCE ROW LEVEL SECURITY` with `USING` / `WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)`.
3. The application connects as a role **without** `BYPASSRLS`. Migrations run under a separate role.
4. Public corpus tables are read-only to the app role. Tenant-private passages (deferred) share the `passage` table with `tenant_id` set, protected by RLS.
5. Caches are keyed by `(tenant_id, corpus_knowledge_time, request hash)`. Jobs carry `tenant_id` and set the same context.
6. **The isolation test suite** connects as the app role with tenant A's context and tries to read B's data through every table, API endpoint, MCP tool, cache and log query. These tests are CI gates.

---

## 9. Change intelligence

There are **two separate human gates**:
- **Editorial:** is the corpus change correct? Platform editors decide.
- **Applicability:** does the change matter to this customer? The tenant's reviewers decide.

```mermaid
flowchart LR
    SCH["Scheduled source check"] --> SNAP["Snapshot + hash<br/>(dedupe)"]
    SNAP --> PARSE["Parse + classify<br/>amendment · commencement · rule · repeal · judgment"]
    PARSE --> EXT["Extract targets & dates<br/>(rules + LLM, structured)"]
    EXT --> ED{"Editorial review<br/>platform_editor"}
    ED -->|reject| X1["Closed with reason"]
    ED -->|approve| APPLY["Apply: new provision versions<br/>re-index passages"]
    APPLY --> MATCH["Relevance match per tenant<br/>jurisdiction · topics · sector · thresholds"]
    MATCH --> DRAFT["Draft impact summary<br/>(source-bound, cited)"]
    DRAFT --> TR{"Applicability review<br/>tenant_reviewer"}
    TR -->|reject| X2["Dismissed with rationale"]
    TR -->|approve| PUB["Publish: dashboard · email · webhook"]
    PUB --> ACK["Owner assignment · acknowledgement · follow-up"]
    PUB -.->|later correction| RET["legal_change.retracted"]
```

**Alert lifecycle states:** `candidate → in_review → approved → delivered → acknowledged`, or `dismissed`, or `retracted`.

Each alert stores its source snapshot, effective date, relevance rationale (which profile fields matched), reviewer, and customer acknowledgement, matching the product plan's acceptance criteria in §10.

**A good Tamil Nadu pilot candidate:** state minimum-wage and VDA revision notifications for scheduled employments. They are frequent, effective-dated and relevant to every employer in the state.

---

## 10. Ingestion

| Source | Gives the pilot | Permission status |
|---|---|---|
| India Code [S2] | Central and Tamil Nadu Acts, section text, amendment notes | To verify |
| Central e-Gazette [S3] | Rules, notifications, commencement | To verify |
| **Tamil Nadu Government Gazette** | State rules, notifications, wage revisions | To verify. **Add to the product plan's reference register** |
| Supreme Court / e-SCR [S4] | Judgments | To verify |
| eCourts: Madras High Court [S5] | Judgments | To verify |
| NALSA [S6] / TN State Legal Services Authority | Legal-aid links (citizen mode, later) | Links only |

**Adapter contract** (`ingest.SourceAdapter`): `list_new(since) → [SourceItem]`, `fetch(item) → RawDocument`, `parse(raw) → ParsedWork`. Adapters are tested against **saved fixture files** in `backend/tests/fixtures/<source>/`. CI never hits live sources.

**Pipeline:** fetch → snapshot (hash, store, dedupe) → parse → normalize to provisions → structural QA → editorial review → publish (new versions, `recorded_period` opens) → passage rebuild + embedding.

Structural QA checks numbering continuity, missing sections, and diff size against the previous version.

**Risk:** some gazette PDFs are scanned images. OCR quality for Tamil text needs measuring in Phase 2 before Tamil is promised.

---

## 11. AI layer

### 11.1 Gateway
Everything calls `llm.run(route, inputs)`. Nothing else imports a provider SDK. The gateway owns:
- route config (model, effort, timeouts)
- versioned prompt templates (in the repo, hashed into the answer record)
- structured-output validation and retries/fallback
- handling provider stop reasons (e.g. refusals)
- per-tenant cost metering
- the tenant's model policy (which providers and regions are allowed)

| Route | Output | Starting configuration (if Claude is chosen) |
|---|---|---|
| `understand` | Structured: intent, jurisdictions, as_of, missing facts | `claude-opus-5-5`, low effort, structured outputs |
| `synthesize` | Claims with cited spans | `claude-opus-5-5`, medium–high effort; passages as `search_result` blocks with citations enabled |
| `extract_amendment` | Structured: target provisions, action, dates | `claude-opus-5-5`, high effort, structured outputs |
| `impact_draft` | Cited impact summary | `claude-opus-5-5`, high effort, citations |

**Notes:**
- **Start with one strong model and tune effort per route.** Cheaper models (`claude-sonnet-5-5`, `claude-haiku-5-5`) go on a route only if the eval set shows quality holds. That's a cost decision for you, made on measurements.
- **Claude's native citations and structured outputs can't be combined in one request.** That's why `synthesize` uses citations while the other routes use structured outputs. The gateway normalizes both into the same `claims[]` shape, so another provider can fill in the same contract with structured output instead.
- **Native citations don't replace the deterministic verifier (§6, step 7).** They make it pass more often.
- **Prompt caching:** system prompts and tool definitions are kept byte-stable so repeated requests hit the cache.

### 11.2 Embeddings
Chosen in Phase 1 by a retrieval bake-off on the expert question set. The model must handle English legal text now and Tamil later. Options that can run inside the chosen hosting region are preferred.

### 11.3 Data residency: an open decision
- Personal data can appear in questions, so the LLM provider needs a DPA and suitable retention terms.
- **Claude's first-party API offers `global` or `us` inference geography, with no India-only option.** If customer contracts or legal advice require inference inside India, check cloud-partner regions at decision time or pick a provider that serves from India.
- Data at rest (Postgres, object storage) can sit in an Indian cloud region regardless of where inference runs.
- The DPDP Act takes a restricted-country approach to cross-border transfers, but customer contracts may be stricter. Get legal advice (product plan §8, [S9]).

---

## 12. Evaluation and quality gates

The **expert question set** (product plan §10, §12) is the acceptance test for legal correctness. Unit tests can't stand in for it.

```yaml
# eval/sets/pilot-v1.yaml (structure; content is written by the legal lead)
- id: tn-emp-001
  question: "<realistic question>"
  context: { jurisdiction: IN-TN, as_of: 2026-06-01, facts: { employees: 12 } }
  expected_status: answered
  must_cite: [{ work_id: "<work-id>", eid: "<provision>" }]
  must_not_claim: ["<known wrong answer>"]
  risk: high
```

| Metric | Gate |
|---|---|
| Fabricated citations (high-risk items) | **0**, blocks release |
| Every cited reference resolves to a stored source and version | 100% |
| Correct jurisdiction and effective period | Threshold set by the legal lead; critical misapplications block release |
| Status accuracy (answered / needs_context / unsupported) | Threshold set with the legal lead |
| Citation recall against `must_cite` | Tracked, threshold after the baseline |

- An eval run happens on every PR that touches `retrieval/`, `answering/` or `llm/`, using a recorded-response mode where possible.
- A full live run happens nightly and before each release.
- Reports are written to `eval/reports/`.
- An LLM-as-judge may score readability, **never** legal correctness.

---

## 13. Security and privacy

| Threat | Control |
|---|---|
| Cross-tenant leakage (API, MCP, cache, logs, jobs) | §8 RLS + isolation suite as CI gate; tenant-keyed caches; pen test before pilot |
| Prompt injection through legal text or user input | Rule 7; retrieved text passed only as citable documents, never as instructions; tools are read-only; output validated against the schema |
| Spoofed or tampered sources | Allowlisted source domains over TLS; hashes stored; editorial gate; diff-size alarms |
| Token misuse | Short-lived tokens, audience checks, per-tool scopes, rotation, client revocation in the console |
| Personal data in logs | Structured logging with redaction; storing query text is a per-tenant privacy setting; retention windows enforced by a job |
| Secret exposure | Cloud secret manager; no secrets in the repo, agent briefs or agent worktrees |

Before pilot launch: threat model review, an automated security scan, an external pen test, DPDP and vendor DPA review (product plan §8).

---

## 14. Observability and operations

- **OpenTelemetry traces** across `api` → `llm` → `retrieval` → DB, and through `worker` jobs. `request_id` is propagated into answer records and webhooks.
- **Metrics:** latency per route, retrieval candidate counts, verifier rejection rate, status mix (abstention rate), LLM tokens and cost per tenant, source freshness lag, webhook success rate, queue depth.
- **Provisional budgets** (SLOs are set after Phase 3 performance testing, per product plan §10): search p95 ≤ 1 s; answer p95 ≤ 20 s; official sources checked at least daily.

---

## 15. Deployment and environments

| Environment | How | Data |
|---|---|---|
| `local` | `docker compose up` (Postgres + pgvector, MinIO, api, worker, console) | Fixtures |
| `dev` | Auto-deploy from `main` | Fixtures + permitted sample corpus |
| `pilot` | Manual promotion of a tagged release | Reviewed corpus, design-partner tenants |

- Containers run on one cloud provider; the region depends on the residency decision (Indian regions include AWS Mumbai/Hyderabad, GCP Mumbai, Azure Central India).
- Managed Postgres with pgvector; infrastructure as code with Terraform/OpenTofu under `infra/`.
- Backups with tested restore, before any pilot data exists.

---

## 16. Technology choices

| Concern | Pilot choice | Deferred / considered |
|---|---|---|
| API | FastAPI, Pydantic v2, SQLAlchemy 2 + Alembic | n/a |
| Python tooling | uv, ruff, mypy (strict for `answering`, `retrieval`, `tenancy`), pytest | n/a |
| Search | Postgres full-text search + `pg_trgm` + `pgvector` | OpenSearch, if measured recall or latency needs it |
| Jobs | Postgres-backed queue + periodic tasks | Dagster/Airflow when pipelines multiply |
| MCP | Official MCP Python SDK, stateless Streamable HTTP | n/a |
| Frontend | Next.js + TypeScript, generated OpenAPI client | Embeddable widget after the pilot |
| Auth | Standards-based OIDC/OAuth; IdP chosen in Phase 4 | n/a |
| Boundary enforcement | import-linter contracts in CI | n/a |
| IaC / telemetry | Terraform/OpenTofu, OpenTelemetry | n/a |

---

## 17. Repository layout

```
legal_intelligence_platform/
├── AGENTS.md                  # conventions + the rules in §1 (read by every agent and contributor)
├── CLAUDE.md                  # @AGENTS.md
├── backend/
│   ├── pyproject.toml
│   ├── src/lip/
│   │   ├── corpus/  ingest/  retrieval/  answering/  llm/
│   │   ├── tenancy/  changes/  delivery/  audit/
│   │   ├── interfaces/{rest,mcp,admin}/
│   │   ├── platform/          # db, settings, auth, telemetry
│   │   ├── main.py            # api entrypoint
│   │   └── worker.py          # worker entrypoint
│   ├── migrations/
│   └── tests/{unit,integration,isolation,temporal,fixtures}/
├── frontend/                  # Next.js console
├── eval/{sets,reports}/
├── infra/{docker-compose.yml,terraform/}
├── docs/{ARCHITECTURE.md,EXECUTION_PLAN.md,adr/}
└── .github/{workflows/,ISSUE_TEMPLATE/}
```

---

## 18. Open decisions

| # | Decision | Blocks | Owner |
|---|---|---|---|
| D1 | Confirm the vertical (assumed: employment and establishment compliance) | Phase 1 fixtures, question set | Founder |
| D2 | LLM provider + inference location (§11.3) | Phase 3 live calls | Founder + legal advice |
| D3 | Cloud provider + data-at-rest region | `dev` environment (Phase 1) | Founder |
| D4 | Identity provider | Phase 4 | Claude proposes, founder approves |
| D5 | Lawyer review as an internal safety process only, or also a customer service (product plan §12) | Alert workflow roles | Founder |
| D6 | Embedding model | Phase 1 retrieval | Decided by the bake-off |
