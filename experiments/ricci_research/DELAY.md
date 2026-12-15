# A failed return to support

The first 80 assignments all lost ground contact during the required
return window. At the original 3000 N/m and 14 N s/m, the nominal solo
case even alternated saturated lift forces before approaching the button.
The complete first acquisition is retained. The following is an exploratory
amendment on those same assignments.

Model one released digit as a scalar 0.03 kg mass with passive damping
2 N s/m. At control period h = 0.002 s, integrate the previous effort
using the exact constant-input transition of this linear system. Append
the next effort from sampled proportional and derivative feedback.
At zero target its last row is (−K, −D, 0). A spectral radius over one
makes small errors grow in the free linear model. This prediction excludes
saturation, palm motion, solver discretization and contact. Check the
original and two alternatives before the new full sweeps.

1. Set K = 1500 and D = 7, near the best free decay for this stiffness
   on the lighter 25 g check. A softer response may lose travel under load.
2. Keep 1500 and 7. Restore the original static gain by adding another
   1500 times the filtered error, updated after computing the command with
   a 0.05 weight on the current error. The low-frequency contribution
   should resist sustained loads without commanding the original large
   gain during a fast correction. Include the filter state in the linear
   check. Charge both axes on every palm. Preserve it across the two jobs.

Retain every original action, time, motion and requirement, including the
2 ms hold, 2 ms command delay and two native resolutions. Compare the
same five modes for all three controllers and rerun the original against
its retained traces. No changes to torque or force limits, press target,
required dwell, fixture or support. Compare first and second operations.
A correction that fixes only free motion does not establish task success.
No pair of hands or autonomous control system is qualified by the result.
