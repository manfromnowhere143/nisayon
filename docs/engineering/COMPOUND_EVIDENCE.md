# What evidence survives a second upgrade

13 December 2026; literature cutoff 3 December 2026.

Two individually accepted changes do not establish acceptance of their combined
state. The useful engineering question is which observations remain applicable,
which additional measurement can settle the new decision and what remains
unresolved. The [completed study](../experiments/results/compound-change-2026-12-13/README.md)
answers this at an authored software scope: **keep the existing engine and a
concrete composite-check example**. The competent dependency workflow reaches
the same decisions and uses the same observations. A new selector or multi-parent
acceptance primitive has no demonstrated advantage here.

## Existing mechanisms, now exercised together

| Obligation | Existing implementation | Evidence and boundary |
| --- | --- | --- |
| Reuse only applicable observations | [Applicability](../../src/nisayon/qualification/applicability.py) and [execution](../../src/nisayon/qualification/checks.py) | [Study](../experiments/results/compound-change-2026-12-13/README.md): only fixed reference checks survive every known configuration change. Reviewed dependency completeness is a premise. |
| Separate observation, score and release | [Measurement review](../../src/nisayon/qualification/check_measurements.py) and [explanation](../../src/nisayon/qualification/check_explanation.py) | The composite example checks both observation phases. The generic measurement reader alone does not assess confirmation. |
| Withhold when models disagree or evidence is incompatible | [Finite identification](../../src/nisayon/engine/identifiability.py) | [Finite proof](../experiments/results/compound-decision-proof-2026-12-13/README.md): exact supplied joint states, shared error, missing confirmation and empty feasible sets. |
| Compare with ordinary engineering | [Unchanged dependency selector](../../examples/qualification/applicability/native_selector.py) | Same declared inputs, checks and decision rules. SDK and baseline agree on 24/24 decisions and plans. |
| Recompute the complete assigned result | [Separate reader](../../examples/qualification/compound_change/verify.py) | Checks assignment, physical units, analytic observations, confirmation and SDK custody without importing the producer. Authored arithmetic is not independent scientific replication. |

The finite engine already enumerates bounded probe sets for declared hypotheses
and decisions. Its minimum-cost claim is limited to its supplied finite batch
action set and integer costs. The predictive module already retains joint
scenarios. Neither needs replacing to express this example. The new proof calls
existing identification; it does not introduce a planner or learn a physical
model from these exposed cases.

## Why the old observations cannot decide

On configurations `(0,A,B,AB)`, two declared models predict
`(400,800,800,1200)` and `(400,800,800,1600)` micrometres. With a 1400 µm upper
limit, the same three old observations leave margins of +200 and −200 µm.
A rule given only those indistinguishable observations cannot always return the
correct decisive answer in both worlds. Withholding is justified.

The product model describes actual constant velocity times effective exposure.
The additive alternative concerns an unqualified mapping from commanded settings
to effective operation; it is not another physical law under established constant
velocity and exposure. This is a motion-travel proxy, not measured image blur or
task success.

Let `H(E)` contain the declared joint states consistent with admitted evidence,
including shared nuisance errors. Support requires a justified lower bound on
`T − g_AB(h)` of at least zero for all surviving states and every mandatory
obligation. Rejection requires the upper bound below zero. An empty feasible set
is inconsistent evidence, never vacuous support. Missing provenance or unsupported
uncertainty prevents admission. Exact bounds over a supplied class do not prove
its physical adequacy or statistical coverage.

A reading `y` with justified error `|y − g| ≤ ε` yields `[y−ε,y+ε]`. At the
nominal truths 1200 and 1600 µm, guaranteed decisive interval verdicts in both
worlds require `ε < 100 µm`. The worst endpoints are `1200+2ε` and `1600−2ε`.
At 100 µm the harmful world can return a lower endpoint exactly on the limit,
which cannot establish rejection. Hypothesis separation at `ε < 200 µm` is a
different obligation. Neither bound establishes an instrument's capability.

Shared bias must remain joint. Three identical 1300 µm readings can be explained
by true travel 1100 with bias +200 or true travel 1500 with bias −200. Repeating
the same biased reading does not remove either possibility. A model may also be
identified while the protocol's mandatory measured interval still straddles the
limit. The executable proof preserves both distinctions.

## What prior work already supplies

The [source ledger](compound-evidence-sources.json) records ten primary sources,
versions, inspected portions, access failures, assumptions and possible
comparators. No external algorithm was reproduced in this review.

- Jaradat, Graydon and Bate describe safety-case input/version manifests and
  change impact. This corrects the original brief's attribution.
  [2014 paper](https://arxiv.org/abs/1404.6846v1).
- Ekstazi and NameRTS select affected software tests. Their dependencies do not
  identify physical state, but ordinary dependency closure is a competent
  comparator here. [Ekstazi](https://mir.cs.illinois.edu/marinov/publications/GligoricETAL15PracticalRTS.pdf),
  [NameRTS v1](https://arxiv.org/html/2605.25356v1).
- Candidate-bound assurance evidence and incremental/full decision equivalence
  have direct prior art. Replay is distinct from fresh execution; complete
  declarations remain a premise. Applying the same statistical rule to two
  independent samples does not itself establish identical realized decisions.
  [Mukhopadhyay and Nalla v1](https://arxiv.org/html/2610.27672v1).
- Decision-region acquisition already targets evidence sufficient for a decision.
  Its deterministic observation, probability and cost assumptions cannot be
  silently transferred to shared noisy errors.
  [Javdani et al.](https://arxiv.org/html/1402.5886v1).
- ARFE targets a performance distribution over task factors; LIBERO and its
  robustness extensions address transfer and retention. Their objectives do not
  directly establish this combined-state release decision or owner savings.
  [ARFE v1](https://arxiv.org/html/2607.14439v1),
  [LIBERO v2](https://arxiv.org/abs/2306.03310v2),
  [LIBERO-Pro2.0 v1](https://arxiv.org/abs/2610.24587v1).
- Measurement uncertainty and compositional premises require their own treatment.
  JCGM informs the decision rule; modular verification does not remove the need
  to establish the actual assumptions.
  [JCGM 106:2012](https://www.bipm.org/en/doi/10.59161/JCGM106-2012),
  [Luckcuck et al.](https://doi.org/10.1016/j.robot.2026.105648).

## Engineering decision and falsification

Each arm returns 19 adoptions, one rejection and four unresolved decisions over
24 configurations. Each makes 46 analytic observation calls. The SDK and
dependency baseline reuse 17 fixed-reference checks; full rerun repeats them.
None saves an observation. Full human, setup, acquisition, reset, retry,
confirmation, review and maintenance cost remains unmeasured. Synthetic timing
cannot fill those missing costs. Preserve the negative result.

The next admissible value test needs an owner's consequential change pair,
independent calibrated travel measurement, installation/history records and
matched complete work accounting, followed by a second untouched case. Equal or
lower ordinary-workflow cost at matched decision quality rejects the value
claim on that case. If the reference cannot resolve the decision margin, improve
measurement or stop before selector work. No physical execution is authorized by
this packet. The [mission](../prompts/compound-evidence.md) retains the full
proof obligations and stopping rules for future work.
