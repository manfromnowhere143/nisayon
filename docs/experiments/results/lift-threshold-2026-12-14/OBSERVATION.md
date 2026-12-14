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
