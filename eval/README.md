# Legal evaluation

The expert question set is the acceptance test for legal correctness (ARCHITECTURE.md §12).
Unit tests can't replace it.

- `sets/`: question sets in YAML, **written and reviewed by the legal lead**. Agents must not
  author or edit expected answers or citations.
- `reports/`: generated eval output (git-ignored).

Format (structure only):

```yaml
- id: tn-emp-001
  question: "<realistic question>"
  context: { jurisdiction: IN-TN, as_of: 2026-06-01, facts: { employees: 12 } }
  expected_status: answered
  must_cite: [{ work_id: "<work-id>", eid: "<provision>" }]
  must_not_claim: ["<known wrong answer>"]
  risk: high
```
