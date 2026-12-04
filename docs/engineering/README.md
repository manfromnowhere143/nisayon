# Engineering decisions and measurement tools

The [decision register](FRONTIER_2026-12-03.md) covers 25 subsystems, from physical
instrumentation to local numerical execution. Each record separates alternatives,
supporting sources, implementation, verification and remaining limits. The
assessment remains in progress.

The [camera assessment](CAMERA_CALIBRATION.md) compares current geometric,
learned and calibration-verification approaches against the measurement task.
[CameraCalibration01](../../experiments/camera_calibration01/README.md) supplies
a reproducible offline comparison; all physical calibration verdicts remain
unresolved without independently measured references.

The implemented [physical interfaces](PHYSICAL_INTERFACES.md) accept existing
captures, clock markers and bounded measurements. They do not open a robot
connection. The [repeatability audit](MEASUREMENT_REPEATABILITY.md) distinguishes
observed spread from reference error and preserves missing attempts. The
[physical pilot](BRAUDE_PILOT.md) begins with a calibrated measurement process.

The [predictive extension](../EDPI_PREDICTIVE.md) applies the same discipline to
supplied action consequences. Its finite bounds do not establish that the true
world is covered. The [native phase experiment](../../experiments/ricci_phase03/README.md)
shows why valid arithmetic and improved aggregate completion still do not suffice
to promote a controller candidate.
