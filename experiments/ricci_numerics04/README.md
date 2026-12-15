# Optimizer accuracy does not qualify a controller

PIQP 0.8.1 passed the declared numerical screen on all 1,692 captured Ricci QP
instances, including 203 rejected solver outputs. Replacing the solver then lost
previously completed physical tasks in both clock variants. **Both controller
substitutions are rejected for promotion.** These are exposed simulations using
the G1 reference model; no physical robot was operated.

| Clock | Original OSQP completion | PIQP completion | Original nominal completion | PIQP nominal completion |
|---|---:|---:|---:|---:|
| Legacy | 14/34 | 15/34 | 8/8 | 5/8 |
| Sampled phase | 19/34 | 13/34 | 7/8 | 6/8 |

The work adds a replaceable solver comparison, independently recomputed quality
checks, a reproducible corpus and a native intervention with unchanged objectives,
constraints and task rules. It does not change the original controller or turn
an optimizer's success status into permission to act.

```mermaid
flowchart TB
    A["68 retained episodes<br/>34,916 commands reproduced exactly"]
    B["1,692 QP instances · eight configurations<br/>PIQP passes every numerical screen"]
    C["68 new native runs from reset<br/>Both clocks, unchanged task rules"]
    D["Lost completions and nominal regressions"]
    E["Reject controller substitution"]
    A --> B --> C --> D --> E
```

Read the [results](RESULTS.md), [method comparison](RESEARCH.md),
[numerical contract](CONTRACT.md), [conditional native contract](NATIVE_CONTRACT.md)
and [reproduction route](REPRODUCE.md). The
[retained packet](../../docs/experiments/results/ricci-numerics04-2026-12-04/README.md)
contains full trial records, compact native evidence and source bindings.

I later [retried only rejected proposals](../ricci_recovery/README.md)
on the original problem within the 20 ms deadline. PIQP recovered
twelve commands. The original fallback finished the same six of
eight services. Full replacement exposed two falls that led to a
[landing experiment](../ricci_warning/README.md). The [Braude measurement pilot](../../docs/engineering/BRAUDE_PILOT.md)
remains the physical priority.
