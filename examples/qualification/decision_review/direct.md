# Decide whether the whole software change passes

Work through the assigned cases in order. Start the timer before opening
each folder. You have ten minutes per case. Use the installed tools from
the folder containing the receipt. Leave the records unchanged.

Run `shasum -a 256 receipt.json`. Compare the entire value with your assigned
pin. Refuse on any difference. If they match, run
`nisayon-qualify review-change .` and use its top-level decision.

A passing stage alone cannot settle the whole change. Answer once with
`adopt`, `reject`, `unresolved` for a readable but undecided change, or
`refuse` if the evidence cannot be verified. Record separately whether the
evidence authorizes deployment. Preserve the first answer and the command
log even if you correct it later. Report assistance and timeouts.
