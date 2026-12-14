# Can a writer recheck less without missing an earlier change?

14 December 2026 · [Starting source](https://github.com/manfromnowhere143/nisayon/commit/9f5e0a9c0ae96efae10408178fcbbad2333e5e27) · [Previous result](../succession-2026-12-13/README.md)

The conventional script took 0.585 s and the persistent writer 4.893 s on
the earlier 63-trial fixed sequence. Both reached the same decisions. The
script did not supply the same crash recovery. Here the comparison is between
writers with identical obligations. No new controller, sampling model, owner
comparison or learning claim is involved.

I measured one opening of the earlier live history five times after import.
There are 143 receipts and 3,683,564 bytes. The medians were 4.102 ms to read
and compare every byte, 1.044 ms to copy a derived state, 11.041 ms to bind
the runtime and 296.415 ms for a full replay from memory. Profiling separately
pointed to canonical JSON encoding, numeric decoding and checking 500 steps per
trial. [Diagnostic](diagnose.py.txt) and [measurements](diagnose.log).
These are local setup observations. No benchmark result follows from them.

## Decision

Use one explicit local session per store. Retain one private copy of the
state derived from a verified, committed prefix. Compare the full old byte
sequence and the numbered names at each use. Revalidate the root and all
existing writer bindings. Apply the original evaluator to every suffix event.
A difference discards the shortcut and calls the complete reader. Keep plain
path calls as the reference. Stored history, verified promotion and the full
portable reader retain their authority. A caller still needs an independently
retained checkpoint to expose a valid older history.

A valid cache hit requires **the same ordered bytes**, not a file count,
modification time, last receipt, or matching accepted controller. An earlier
result can change while every one of those observations stays fixed. A stale
prefix cannot supply a decision. No session may publish a decision using
only an in-memory evaluation of a just-executed trial.

- [Mokhov, Mitchell and Peyton Jones, §4.2.2](https://www.microsoft.com/en-us/research/wp-content/uploads/2018/03/build-systems-5ab0f42d0f937.pdf#page=14)
  describe verifying traces. The [Rust compiler guide](https://rustc-dev-guide.rust-lang.org/queries/incremental-compilation-in-detail.html)
  explains the costs of stable fingerprints. This ledger is a bounded
  sequence. Compare its actual bytes directly and count the memory cost.
- [Temporal replay](https://docs.temporal.io/workflow-execution) and
  [Microsoft’s event sourcing guidance](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing)
  separate retained events from reconstructed state. An on-disk snapshot
  would need its own verification and migration argument. A cold session
  must be able to recover from the original receipts alone.
- [RFC 9162 §2.1.4](https://datatracker.ietf.org/doc/html/rfc9162#section-2.1.4)
  specifies Merkle consistency proofs. Agreement of two supplied commitments
  does not check that every earlier local file still has the committed bytes.
  Keep reading them. The research sources inform the design. I make no
  performance comparison with those systems.

## Fixed evaluation before implementation

Use only the already exposed resets and complete configurations in the
[original protocol](../../../../examples/qualification/succession/protocol.json).
Repeat the fixed seven-stage simulation in all six permutations of three
modes. Each block uses a separate process per arm. Start timing after
imports and one equal runtime binding. Include declaration, every new
simulation and reset, each write, verification, ZIP export and one separate
full archive review. Record process startup separately. The ordinary path
replays all receipts. A short session reuses work inside one call only.
A campaign session survives across calls. Keep the same native simulator,
locking, configuration, missing position, costs, source and two final
archive checks. Every run must agree with the original fixed readings and
decisions. No arm may skip a trial. Retain all archives.

Use paired wall times, per-phase costs, process CPU, peak resident memory,
work counts and all individual outcomes. Report medians and the range of
paired ratios without a population claim. Accept an efficiency result only
if the campaign session beats full replay in all six blocks, reduces median
end-to-end time by at least 25%, and preserves all decisions and controls.
Report whether a short session suffices. Treat observed ordering or host
effects as limitations. Do not infer lower owner cost.

Challenge each prefix of the interrupted 143-record archive against fresh
replay. Exercise byte changes with preserved size and time, omitted history,
rollback, invalid suffixes, changed bindings, competing writers, report
mutation and actual process death. Retain the controls even if timing fails.
Never publish a speedup that depends on weakening evidence or recovery.
