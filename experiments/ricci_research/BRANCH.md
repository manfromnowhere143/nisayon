# Can a second decision start at exactly the same instant?

15 December 2026 · Exposed development comparison

The [inspection contract](../ricci_brain02/OBSERVABILITY.md#continuation-and-changed-futures)
lists the missing restart state. A restored position alone is an inadequate
test. Preserve the estimator, solver, trigger, landing anchor, supervisor,
one queued command, ten substeps of sensing, random generator, contact
changes and all measurements through the cut.

**Run the unchanged candidate through the local session.** Require exact
agreement with all native state vectors, consumed sensors, commands,
deterministic diagnostics, evaluator measurements and outcomes of the three
Brain 01 reference acquisitions. Stop on the first difference. Keep host
time separate from the 20 ms simulation clock.

Compare three ways to continue at a boundary before the next release.

- Uninterrupted native execution from a fresh reset supplies the reference.
- A small portable recipe contains source and reset identities, the
  intervention prefix, boundary and state fingerprints. Check an external
  digest, then reconstruct by actual closed-loop execution to the cut.
  Do not deserialize executable objects or trust a submitted state.
- In the same process, copy the live controller, native world, sensor
  queue and evaluator. Check independent mutable storage, compare the
  boundary and verify the parent's state again after using a child.
  No future observation is an input to either continuation.

Cut the nominal run at release 300 near landing and 500 after landing,
the compound disturbance at 235 after the contact change, and the missed
deadline at 227 after two refusals. Follow every unmodified continuation
to termination. Against a separate reset run, impose a single validation
one nanosecond past deadline at 300 and 500 in the nominal case and at
235 in the compound case. Separately, remove the third delay at release
227. Do not change the latched contact or action by hand. Bind the
pre-release history, proposal, admission, next effective interval, first
different physics state, first different sensor input and terminal
outcome. Check every release in the suffix. The old run may have ended
before a newly available event. Leave that comparison missing.

Record wall times for reconstruction, copying and continuation plus
recipe length. These are same-host costs, not dispatch or device timing.
Test wrong pins, edits, resequencing, stale input, reused reset history,
missing sensor and invalid configuration. A one-nanosecond deadline
comparison is an authored timing test on this historical controller.
It is not an operating-system scheduling model or a safety claim.

The contact grids already run remain development probes. The separate
width experiment in FIT.md was set aside before execution when work
shifted to the controller. No new hand design or architecture is selected.
