# Can intermediate settings overcome the first ambiguous reading?

14 December 2026 · Follow-up protocol using exposed Lift resets

The [earlier study](README.md) holds the setting fixed across resets.
Here I allow the sender to choose a setting once per episode. It sees
only a possibly inaccurate copy of the first component of the first
policy proposal. No error is applied to the policy, the command or the
world. I assume the choice takes no simulation time and has no other
effect. I keep the frozen simulator, reset, sender and task definitions.

I have already seen all five archives at
`8ba762cc7734e450b5242662839589fcbdf0cac4`. In the 32 transfer resets,
always sending matches the zero threshold on every observed send bit.
Reset 220026 alone missed. With just the endpoint settings 0 and 2, the
first indistinguishable pair requiring opposite choices is 220019 and
220026. Their first coordinates differ by exactly 635409/67108864.
The archives leave intermediate settings open on this pair. I fixed
the following test before requesting additional trajectories.

## Question

A reading may have any additive error in the closed interval
`[-e, e]` for each reset independently of the other errors. There is no
probability model. The true values are the recorded binary64 numbers
interpreted exactly. A decision function maps each possible real
reading to one finite binary64 threshold in [0, 2], without the seed,
history, later observations or abstention. It need not be monotone.

Require a lift by call 60, no more calls or updates than always
sending on that reset, and strictly fewer total updates for every
allowed assignment of readings. In this setting any successful choice
at 220026 must save at least one update. Sending all 60 would reproduce
the miss. All other resets can use zero when 220026 is impossible.

Find the first error radius for which no such decision function
exists. This tests a finite table of known cases, with a hypothetical
error only in the copy used to select a setting. It cannot qualify a
learned rule on new resets or calibrate an instrument.

## Order, acquisition and stopping

Sort the 32 distinct values. A set compatible with a shared reading
is consecutive. Every block of width at most `2e` can share its
midpoint. Process all consecutive blocks containing 220026 in order
of increasing exact width, breaking ties by lower index then upper
index. Other blocks already have a witness at zero.

Start from the four relevant pinned archives including the direct
triple checks. Reconstruct intervals on which each complete path
applies. Use the original send arithmetic, height and horizon checks.
For each block take the smallest threshold still outside the union
of known violating intervals. Check 220026 first, then the others in
increasing coordinate order. If the setting lacks a path on a reset,
execute that reset at the setting and recompute the union. If all
have compatible successful paths, retain that common setting and
move on. If the violating intervals cover the entire range, stop and
keep the cover and the exact half width. The previous smaller blocks
must all have positive witnesses. An ordinary integer interval check
will also test both conclusions against the same data.

Use at most 24 new paths. Stop unresolved if another is needed. In a
separate process run every new path at its own upper endpoint, even
if it repeats the original setting. Require matching resets, commands,
heights, simulation times and state stamps. A missing or disagreeing
execution invalidates the certificate. Keep attempts and costs.
Do not change the limit or choose a different variable after seeing
results. Leave the preceding protocols and verdicts intact.

## Setup amendment before the first new episode

I first launched discovery with the separate wheel environment used
for the earlier installation check. Process
`2d8b223581814fc8a5eb86d5c57591a8` stopped during setup. The study's
executor requested a Git identity outside a checkout. No trial
started and no result was observed. Setup cost for that launch was
unmeasured. The diagnostic log stays local, with SHA-256
`3ae5293a773b54b1dbac74706da49e99415a00db35caeb5b4b7cfb316bd89e4c`.

After restoring the editable source install, the workspace package
record differed. The other 85 installed distribution records matched.
I retain separate execution identities. The original [protocol](https://github.com/manfromnowhere143/nisayon/blob/1e200db430fc687c008912d9468597a79553c291/docs/experiments/results/lift-threshold-2026-12-14/OBSERVATION.md)
still sets the question, search, discovery cap and endpoint checks.
The old intervals now guide acquisition only. No old trial may decide
the new boundary.

In a third process, under the same installation as discovery, run
all 32 always-send controls in seed order. Then use the direct sender
at each successful block's common setting for each member, followed by
the left edge of every interval chosen for the conflict cover. Deduplicate
identical reset and setting requests in first-use order. Stop unresolved
if more than 160 verification trials would be needed. Keep the discovery
and endpoint budget separate. Require agreement with the corresponding
proposed paths including reset, first coordinate, send bits, inputs,
times, heights and stamps. A mismatch invalidates the transfer.

A separate integer calculation must reconstruct both sides of the
limit using only these direct checks and their contemporaneous
controls. Verify the zero-threshold equivalence on all baselines,
the common settings for every smaller block and complete exclusion
on the conflicting block. Without that check report no exact limit.
These are repeated exposed conditions, with no held-out estimate.
