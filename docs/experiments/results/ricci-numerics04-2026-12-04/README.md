# Numerical comparison and rejected native substitutions

Read the [result and decision](../../../../experiments/ricci_numerics04/RESULTS.md)
and [reproduction instructions](../../../../experiments/ricci_numerics04/REPRODUCE.md).
All counts concern exposed development conditions. PIQP passes the captured-QP
screen; neither full controller substitution passes native non-regression.

| Record | What it establishes |
|---|---|
| [Numerical audit](numerical-audit.json) | All 40,608 trial assignments and retained solutions rechecked; complete per-method failures and timing distributions |
| [Native audit](native-audit.json) | 136 old/new manifest closures and recomputed outcomes; clock checks, gains, losses and separate pre-solver refusals |
| [Instance accounting](instance-accounting.json) | 1,692 selected instances, 871 distinct coefficient sets and two pre-QP braking-envelope refusals |
| [Public QP corpus](../../../../reproduction/ricci_numerics04/problems.tar.gz), [manifest](corpus.json), [readback](corpus-readback.json) | All captured numerical inputs, original outputs and warm starts; byte-preserving archive verified member by member |
| [Original OSQP trials](osqp-104-01/results.jsonl.gz), [protocol](osqp-104-01/protocol.json) | 10,152 original-version trials, including tighter settings |
| [Current solver trials](current-01/results.jsonl.gz), [protocol](current-01/protocol.json) | 30,456 trials across six current configurations |
| [Original solver reproduction](original-solver-reproduction.json) | All 5,076 original-setting primal/dual pairs reproduce exactly |
| [Native freeze](native-freeze/freeze.json), [legacy patch](native-freeze/legacy-control.patch), [sampled-phase patch](native-freeze/candidate-control.patch) | Exact executed producer identities and bounded assignments |
| [Legacy native index](native/legacy/index.json), [sampled native index](native/candidate/index.json) | All 68 new outcomes and original episode manifest identities |
| [Environment parity](environment-parity.json) | Same Python binary/version and inspected core numerical/simulation package bytes |
| [Source review](research-sources.json) | Nine primary paper/implementation records, versions, dates, inspection depth and maturity limits |
| [Numerical controls](tests.xml), [bridge controls](native-bridge-tests.xml), [register controls](register-tests.xml) | Meaningful software controls; these do not qualify physical performance |
| [Final verification](verification.json), [22 numerical controls](final-numerics-tests.xml), [40 register/phase controls](final-register-phase-tests.xml) | Exact final source bindings and 62 passing selected checks |
| [Diagram source](diagram.mmd), [light rendering](diagram-light.png), [dark rendering](diagram-dark.png) | Captured numerical evidence, native intervention and rejection decision |
| [Capture attempts](capture-attempts.json), [native metadata note](native-metadata-note.json), [executed materializer](native-materializer-at-execution.py) | Preserved excluded attempt and metadata correction; physical run bytes unchanged |
| [Retention](retention.json) | Exact local stores and publication limits; raw native state/model stores and individual numerical witnesses remain local |

Integrity establishes consistency of these artifacts, not honest execution or
physical truth. The native comparison uses the inherited simulation evaluator,
not an independent physical measuring instrument. The corpus is not a population
sample and its repeated instances do not supply independent statistical evidence.
