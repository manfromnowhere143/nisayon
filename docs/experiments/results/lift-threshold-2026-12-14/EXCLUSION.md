# Is failure specific to the chosen value?

This question follows the failed [32-reset test](TRANSFER.md). I know
the results of all four arms. No threshold will be selected or promoted
from this follow-up. All these resets are now exposed.

Use the same dynamics, reset, clipped proposal, sender, first-completion
deadline, timing and tolerance for delay (zero). Ask whether **any**
fixed binary64 threshold in [0, 2] could meet all of those obligations.
A candidate that fails even one reset, finishes it later or uses more
sends than always-send on that reset is excluded. These necessary
conditions alone may suffice to refute the whole family. If any settings
remain, report them as unresolved for this question. They would still
have to satisfy all other conditions and the aggregate saving rule.

Use the [retained transfer packet](transfer.nisayon.zip), SHA-256
`616ba20f5860f3f1f7a0e8f3a938c5f935b20e6416d35b7b450bd7446118b0f3`. A direct grid or selected run
already proves its own path interval under the deterministic premises.
Fixed alternate sending implements threshold 2. Always-send supplies
the reference. Keep each of these records tied to its own reset.

Start with the exclusions from those runs. For each reset below, find
the smallest setting neither excluded globally nor covered by that
reset's paths. Run it from reset, calculate the interval and continue.
Never charge another acquisition to a reused row. Check every new path
in a separate process at its highest included value with the direct
sender. Stop discovery when everything is excluded, or after this
ordered list or 192 new trials, whichever comes first.

1. Use 220026 and 220029, where the two fixed schedules lost different
   tasks.
2. Continue through 220003, 220013, 220021, 220028, 220030, 220031,
   where the selected setting was slower, in numerical order.

Validate against a separate calculation from the recorded commands.
Check first divergence and repeated path equality. Reject a gap in a
claimed cover or any inconsistency. Preserve partial findings if the
premises fail. For complete exclusion give a smallest covering subset
of the **observed violating intervals** and a matching lower bound.
That minimum concerns the given intervals only. It does not minimize
physical experiments, feedback states, failed sensors or reset count.

All claims are conditional on a deterministic simulator with one
parameter influencing only this sender. A different deadline, policy,
hold rule, reset or update mechanism is a new question.
