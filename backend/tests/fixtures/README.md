# Source fixtures

Saved copies of official documents, collected through **permitted** access only (rule 5), one folder
per source: `india_code/`, `egazette_central/`, `tn_gazette/`, `sci/`, `madras_hc/`.

Each fixture has a sibling `<name>.meta.json` with `url`, `retrieved_at` and `sha256`.
Adapters and parsers are tested against these files. CI never calls live sources.
