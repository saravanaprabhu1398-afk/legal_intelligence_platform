# Legal Intelligence Console (Next.js 16)

Tenant onboarding, coverage configuration, legal reviewer queue and compliance alerts (Phase 4).
Talks only to the platform's Admin API. See `docs/ARCHITECTURE.md` §7.3.

Read [`AGENTS.md`](AGENTS.md) in this folder before changing code: Next.js 16 differs from older versions.

```bash
npm ci
npm run dev        # http://localhost:3000
npm run lint && npm run typecheck && npm run build
```

Use system fonts only. Builds must not download assets from the network.
