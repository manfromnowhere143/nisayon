# Contribution memory update · 7 December 2026

This [catalogue](catalog.json) supersedes the integration status of Retriever
#29 in the [6 December snapshot](../2026-12-06/README.md). Linfeng merged the
tested correction; the [acceptance receipt](../../retriever-29-merge-2026-12-07.json)
binds the exact merge, source files, discussion and hosted checks. The
[portfolio](../../status-2026-12-07.json) refreshes only Retriever metadata.

All eight technical case records and five candidate procedures retain their
prior results, failures and limitations. Only #29's integration status changes
from delivered to merged. Owner benefit remains unmeasured, and no procedure
is promoted. This later knowledge must not enter a task whose cutoff predates
this catalogue's `recorded_at`.

Use the existing interface with an explicit catalogue path:

```sh
uv run --frozen python -m nisayon.contribution_memory verify --catalog docs/contributions/learning/2026-12-07/catalog.json
```

For selection, use the same `--catalog` argument and an actual task cutoff after
its recording time. The no-argument default still selects the original frozen
6 December catalogue; choose the dated source deliberately. The
[verification](verification.json) checks both snapshots, the accepted source
binding and preservation of all other case/procedure fields.
