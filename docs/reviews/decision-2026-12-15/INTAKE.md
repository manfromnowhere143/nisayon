# One recorded change under review · 15 December 2026

Question for the UR5 in [Jacobi's positioning data](https://github.com/pauljac7700/serial_robots_datasets/tree/cbfbcb35c0257297bb479ff371fc110b95f3ef3e).
Can the measured positions substantiate retaining placement accuracy after
switching from the uncorrected robot to hybrid compensation, including the
next placement after a reset? The public summary has already been seen.
It reports an aggregate improvement but describes only uncorrected releases.
This is retrospective evidence. Nobody has authorized a deployment.

## Stop rule before reading the small record

Inspect only the documented 20-pose UR5 random-position table in that
revision, up to 64 KiB. No training set, WAM table, fitted models, new
platform, sensor operation or second search for cases. Stop at the first
unsupported obligation or four engineering hours, whichever comes first.
Use the owner's requirement if recorded. Never convert a mean, repeatability
claim or invented tolerance into an acceptance threshold.

At source `33b78cece0811ff61817ddb8171864641f7538ab` check the header and
ordered identifiers against the source description. A competent reader
should distinguish command coordinates and external position residuals
from applied-action timing, task outcome and post-change behavior. Require
an observed configuration for each side, actual reset and recovery state,
a task frame and reference independent of the correction, a justified bound
and a frozen predicate through the next operation. If those are absent,
withhold physical judgment. Compare the current inventory assessment against
the source account for unsupported factual claims about collection or
replay. Preserve the historical RoboLab and native controls. Only this
software obligation is eligible for a code change if the physical gate
fails. No adapter, new selector or complete-cost comparison is justified
by an incomplete panel.
