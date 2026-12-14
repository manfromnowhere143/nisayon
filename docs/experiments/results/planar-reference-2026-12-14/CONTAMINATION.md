# Could one unreliable reading explain a conflict?

I chose this sensitivity check after the [main comparison](README.md).
I know the original assignments and outcomes. I fixed this question
before computing the deletion results. Keep the [original plan](DESIGN.md)
and all 96 decisions unchanged.

At the planned 0.5 pixel limit, take every image assignment with a
proved violation. Test whether allowing one observed corner residual
to be arbitrary permits any fit to all the others. For each violated
pooled fold test one arbitrary **whole observed image** instead.
Keep the reference disk, all other local bounds and all other
observations. Retain the original counts including missing images.
An arbitrary group imposes no constraint for this possibility test.
Even if the remaining rows can fit, the original requirement does
not become supported.

A group disjoint from a positive lower bound's support cannot explain
the contradiction. Check every group meeting that support and compare
with ordinary exact disk intersection after each possible single
omission. Stop on disagreement. Report the groups permitting a fit
and how many original conflicts survive every permitted omission.
Keep the follow-up illustration at 0.54 pixels separate.

This asks about errors in the supplied **residuals**. A faulty raw
corner might change a fitted pose and every projected point. Keep
the original fits frozen. Draw no inference about a refit or the
actual cause of an error. No change to the acceptance rule or to
the stored observations is permitted.
