# Does the dispatch rule survive different resets?

14 December 2026 · Follow-up frozen after [station development](REFERENCE.md)
and before the following assignments. I measured only 27 µm between the
two finite error radii. That difference could disappear outside the two
exposed resets. I will test the actual **policy** rather than fit a new
one to the next panel.

I fix the [development packet](station.nisayon.zip) with SHA-256
`ae3eb82f054b07e1a45ef75bad78bfe4b42bb3bacc7a9d75a9d06b58486319ad`.
The measured development radii are 4,058.5 µm for the joint change and
4,085.5 µm for the software change. The joint design obtained a small
additional lift in development. I make no ordering prediction outside
that frame.

I will execute all five commands for each design on two new prescribed
reset pairs, seed 61103 with 170 g and seed 61117 with 230 g. Those
20 new trajectories are outside the main campaign. The dispatch gets
only the requested-height reading. I freeze three rules for each design
using the development trajectories, with a 1 mm fixture, a 2 mm paired
reference and the largest development error radius. I predict the 2 mm
dispatch can still serve the entire 18–42 mm range. I also check the
constant choice for 29–31 mm. The equality case deliberately tests the
edge of the measured envelope.

For each selected command, take the closure of its full assigned reading
interval, expand by its stated error, clip to the target range and check
containment in that command's new measured target interval. For closed
target intervals this is exact even when a dispatch boundary belongs to
the preceding command. A failure has to produce an actual incompatible
reading and target, or a missing qualifying trace. No reassignment is
allowed. I will separately compute the new envelope to distinguish a
lost policy from a lost opportunity. That last calculation is retrospective.
This remains a finite simulator comparison under the same scalar and
no-contact assumptions. It cannot qualify a physical instrument.
