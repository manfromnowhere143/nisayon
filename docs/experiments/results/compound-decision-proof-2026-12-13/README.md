# Finite agreement does not discharge measurement obligations

13 December 2026. Exact, exposed development controls using the existing
`assess_decision` engine. The protocol, implementation and controls were committed
as `66e759fc8b1f85aaee9f45e18d1eed6cc8928a49` before this retained execution.
This is a separate addendum; the six-case compound study and its frozen packet
remain unchanged.

The [result](result.json) retains eight cases and **156 successful constraint-order
checks**. A separate coordinate-set intersection recomputes the engine's
survivors. Every prefix intersection only narrows the feasible set under the
fixed model. This is a second implementation of the finite arithmetic by the
same author, not independent scientific replication.

| Case | Scoped decision | Obligation exposed |
| --- | --- | --- |
| Only original, A and B observed | Unresolved | Both opposing AB models survive; confirmation absent |
| Precise combined measurement and compatible confirmation | Supported | Finite margin and both measurement obligations met |
| Excessive combined travel and compatible confirmation | Rejected | Finite margin and both intervals exceed the limit |
| Observation inconsistent with every supplied model | Invalid | Empty feasible set is not support |
| Identified model but measured interval crosses the limit | Unresolved | Model identification cannot bypass a mandatory measurement rule |
| Confirmation absent | Unresolved | Diagnostic evidence is insufficient under this protocol |
| Confirmation contradicts the surviving model | Invalid | Joint evidence has no consistent state |
| Repeated readings with shared bias | Unresolved | Opposing true states still produce the same readings |

The precision sweep enumerates all integer-micrometre returned centers permitted
by each supplied error bound. At 99 µm every returned interval gives the correct
decisive verdict for both nominal truths. At 100 µm rejection can be unresolved;
at 150 µm either decision can be unresolved. The continuous endpoint argument
in the [assessment](../../../engineering/COMPOUND_EVIDENCE.md) explains the strict
100 µm bound without relying on grid resolution. Statistical coverage and
physical validity remain unestablished. The deployment decision is unresolved
throughout, including the two scoped decisive cases.

From the locked source checkout:

```sh
uv sync --frozen
proof_output="$(mktemp -d)"
uv run --frozen python examples/qualification/compound_change/decision_proof.py \
  --out "$proof_output/result.json"
cmp "$proof_output/result.json" \
  docs/experiments/results/compound-decision-proof-2026-12-13/result.json
```

The output file must not already exist. The result binds the protocol, script
and engine source hashes and contains no timestamps or local paths. There is no
new dependency, generic selector or physical acquisition. Confirmation fields
are supplied synthetic assertions; physical freshness requires different evidence.

The [command receipt](commands.json) records successful execution and **58 passing
tests, zero skips** across the new controls and existing identification and
decision-probe modules. [The test log](finite-tests.log) is retained. The full
integration checks are recorded [separately](../../../reviews/compound-integration-2026-12-13/README.md).
