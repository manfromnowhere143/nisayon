# Can a missing update at 135 matter three hundred calls later?

15 December 2026 · Exploratory diagnosis after inspecting the first
[fresh block](TRANSFER.md). Its acceptance criterion has failed.
Keep all subsequent blocks and that decision unchanged.

The first Mach run missed validation at 134 and could not start 135.
It then reached three consecutive refusals at 447–449. All three
results were timely. In the same block the staged run had no missing
or late job. The two executions provide endpoints, not an explanation.

Hold the realized sensor seed, policy, original guard, initial state
and service requirements fixed. Use a separate opportunity model with
all workers available and no late results except as specified. Cross
two interventions independently.

* At 134, compute the proposal in all cases. Either allow normal
  admission or withhold the result and issue the ordinary backup.
  Retain the worker update.
* At 135, either run the worker as usual or omit this update entirely.
  Always retain the receiver's original guard.

Execute all four histories from reset and regenerate every observation
through the stop or the end of inspection. Require the same history
up to the first intervention and the one-interval actuator delay.
Both interventions together must reproduce the stopped history.
Neither intervention must reproduce the uninterrupted staged history.
Check sensor, command, simulated drive, state and task signals. Retain
the actual guard reasons and controller statuses at the later refusals.
Use the same four masks on the other two drawn seeds as a sensitivity
check. Keep the outcome for each seed separate.

This design isolates the information and command changes. It does not
assign real service times to missing jobs, repair the measured runs,
identify the OS cause of a delay, or open a new confirmation panel.
The other seeds belong to the same exposed campaign.
