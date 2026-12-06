# Public identity and retained-package candidate — 6 December 2026

Owner: unified search identity session. Branch: `feat/unified-search-20261206`.
Source baseline: `3e78500851a1fefe1e2a5072d475889e53857105`.

Four public HTML pages share `https://danielwahnich.dev/#person`. The existing
About page states Nisayon's current company role, implemented software scope and
research limits. No runtime, media, evidence edition or scientific result changes.

The historical packager cannot reproduce the retained film release.
`tools/ui/prepare_identity_release.py` verifies a complete existing package and
overlays only these four HTML files and their offline worker manifest. It rejects
runtime, worker-policy, receipt, symlink and offline-hash conflicts; preserves
prior bytes; recalculates inline CSP hashes; and records separate source and
package provenance. It does not deploy or mutate the publisher.
The verifier's app shortcuts now match the already released Lab/Ricci/Develop
manifest; the manifest itself is unchanged.

Validation: retained package has 1,770 files; candidate preserves 1,765 public
files exactly and changes five. All 16 built JavaScript/CSS assets agree with the
retained release. `verify_site.py` passes 357 checks, including the retained study
`d1bfae63a16406c73fdbf44778d3812e221044bbb1303d9c8ba30c3124e8b0f8`.
Eight new package controls and the existing cinematic tests pass (23 total).
Ruff checks and formatting pass. These checks cover the public package, not the
complete scientific test suite. The full local SDK was not requalified.

Reproduce after the normal instrument build:

```sh
python3 tools/ui/prepare_identity_release.py --base <retained-package> --destination artifacts/<new-candidate>
python3 tools/ui/verify_site.py --directory artifacts/<new-candidate>/.vercel/output/static --receipt artifacts/<new-candidate>/verification.json --retained-study d1bfae63a16406c73fdbf44778d3812e221044bbb1303d9c8ba30c3124e8b0f8
pytest -q tests/ui_export/test_identity_release.py tests/ui_export/test_cinematic_release.py
```

The controller's retained live release is marked dirty. Its health check also
references a missing source-admission record. Neither provenance problem is
repaired by publishing this candidate. Deployment remains pending the owning
publisher's admission of the exact candidate receipt; no controller pin, monitor,
release record or production alias was changed by this checkpoint.

Private recovery receipts retain the base-package hash, command logs and
production bindings. No credentials or raw account observations belong in Git.
Rollback is an independent source revert and, if subsequently published, the
publisher's previous exact retained package with complete postflight verification.
