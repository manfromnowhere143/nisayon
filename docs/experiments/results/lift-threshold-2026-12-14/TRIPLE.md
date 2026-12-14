# Does testing every pair miss a conflict?

The [delay diagnostic](DELAY.md) ended without a feasible witness,
even allowing any completion time up to the deadline. Its packet
SHA-256 is `8c360e56cd5aba7d9b2c57c746974d9c1450edeb54d453cb9d6981bb8870bb77`.
Of the intervals used at that bound, every one belongs to a failure
on 220026 or 220029, or an excess send count on 220021. I picked this
triple after seeing that result. The comparison below uses exposed
resets. It does not extend the confirmation panel.

Reconstruct coverage with just these three resets. For each of their
three pairs, does at least one fixed setting meet the **original**
requirements including zero delay and strictly fewer total sends?
Different pairs can use different settings. This is a question about
the order of quantifiers, not a suggestion that separate pairwise
proposals constitute one deployable controller.

Before the next native run, fix these four tests in this order.

* 0.014635812491178513 and 0.01640268601477146 are the smallest
  adjacent proposal distances on the always-send records for 220029
  and 220021 respectively. They probe the first possible hold.
* 0.023789018392562866 is the bottom of the surviving small interval
  on 220026.
* 2.0 includes the largest possible jump, even between opposite clips.

Run all twelve trajectories with the direct sender in this order,
then increasing reset number within each setting. Preserve every
attempt and compare against any applicable retained path. The previous
all-settings contradiction must stand on its own evidence. If a pair
lacks a witness in this check, report that limitation. Do not extend
the search or substitute an observation after seeing these results.
Keep this example separate from any claim about all triples of resets.
