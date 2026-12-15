# What would a second hand add?

15 December 2026 · Follow-up plan after the fixed-length comparison,
before running the pair. The first grid lets a positioning stage supply
the reaction. Remove that assumption. Give the fixture, the working palm
and its partner separate horizontal motion.

## Job and resources

Press a spring-return control on a sliding fixture twice. Restore support
and release between presses. Reduce the fixture's resistance before the
second press on the disturbed assignments. The operator can leave the
fixture alone, install a fixed backstop, or approach from the opposite
side with another palm. The passive stop is a real competitor wherever
one can be installed. A team must pay for both palms.

Use a reduced sagittal MuJoCo model. Each palm can translate horizontally
and vertically and pitch under gravity. Two planted pads remain while
the third rises from the ground, reaches, retracts and replants. Force
must close through contact. No torso, prescribed palm trajectory,
friction-independent horizontal anchor on either palm, suction, grasp
weld or simulator teleport. The fixture slides horizontally on a guide.
The guide and planar constraints supply reactions. The initial positions
are supplied. This omits navigation, yaw, lateral balance, perception,
finger linkage design, collision-free route finding and batteries.

## Fixed development comparison

- Compare solo, a fixed stop, two hands starting on a common nominal
  schedule, a conservative fixed wait and a pair waiting for measured
  contact. The adaptive rule may see only a sampled partner-contact bit.
  Use the same pressing stroke, withdrawal, actuator bounds and sensing
  in all arms. Record a missing contact as a missed job.
- Start with a 4 N nominal sliding resistance, then either keep it or
  reduce to 0.5 N. Cross with a 0 or 160 ms second-partner delay and
  floor friction of 0.9 or 0.35 under both palms. Repeat at 1 and 0.5 ms
  integration with a 2 ms control period. These 80 rows include exact
  duplicates in the solo and stop arms. Count those separately.
- Give each operation 1500 ms. Require at least 100 ms of consecutive
  sampled travel at or above 6 mm, never above 11 mm, and at most 3 mm
  absolute fixture drift from the original origin throughout. Require
  each active palm within 5 mm horizontally and 0.10 rad pitch throughout.
  Require tip lift from initial support and return to ground contact,
  button travel within 0.5 mm and both strokes retracted within 1 mm
  through the final 50 ms. No resets between operations. Check native
  samples. Any numerical warning invalidates the acquisition.
- Retain partial progress, peak drift, palm motion, timing, individual
  losses, total absolute work and resolution disagreements. Compare
  contact waiting against both clocks and the stop on the same world
  assignments. A difference needs agreement at both resolutions. A tie
  with the stop gives no reason to buy another hand for a fixed station.
  A successful first press followed by a failed second is a lost task.
  No thresholds will be changed to rescue it.

This tests a support transition, with no claim to a functioning mobile
hand. A physical comparison would also need approach, sensor validity,
placement, timing, slip, recovery, loss of communication, energy and
reset costs. No reserved evaluation or physical equipment is involved.
