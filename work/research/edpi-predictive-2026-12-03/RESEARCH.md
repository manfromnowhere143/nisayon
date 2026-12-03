# Predictive evidence: frontier review and engineering decision

**Cutoff: 3 December 2026.** This review extends EDPI after reading the complete
Nisayon README and the relevant retained EDPI, Ricci and native world-action-model
qualification packets. It records selected primary papers, current official
announcements and pinned source inspections. It is not an exhaustive ranking of
every robot model, nor a claim that every source implementation was reproduced.
The [source ledger](sources.json) states inspection depth and maturity per source.
The workspace's [25-subsystem register](../../../docs/engineering/decision-register-2026-12-03.json)
remains in progress.

## Correct the starting picture

The supplied Embo investigation was a useful lead, but its 28 November knowledge
boundary predates [Cortex, announced 30 November](https://embo.com/cortex).
Embo now reports a 35B model, cloud inference at 30 Hz and demonstrations across
40-plus tasks. Its description sends poses to a separate System 0 balancing
controller. These are company reports, not independent comparisons with Nisayon;
the reviewed announcement does not provide a reproducible model-weight benchmark.
The [23 November launch](https://embo.com/introducing-embo) reports $110M seed
funding; [a16z](https://a16z.com/announcement/investing-in-embo/) independently
confirms its participation and the team, not a finished product's reliability.

[Dreamer 4](https://arxiv.org/abs/2509.24527) is a September 2025 paper, still v1
at inspection. Its Minecraft diamond success is 0.7% in the reported experiment.
Offline training and interactive single-GPU inference are distinct from its large
training infrastructure and from reliable contact control. The lineage matters:
[PlaNet](https://proceedings.mlr.press/v97/hafner19a.html) uses latent planning;
[Dreamer](https://arxiv.org/abs/1912.01603) learns behavior in imagination;
[V2](https://arxiv.org/abs/2010.02193) introduces discrete latent modeling;
[V3](https://www.nature.com/articles/s41586-025-08744-2) broadens task coverage;
[DayDreamer](https://proceedings.mlr.press/v205/wu23c.html) studies physical robots.
None transfers its reported result automatically to Ricci or Braude.

Nisayon is also not starting from zero in world-action-model integration.
[N100](https://gist.github.com/manfromnowhere143/d76ce08ce521b36bcf4c15383d71a6f3/67283ffad2d72ccb42b73096b3daac4401646dcb) retains native LongWAM
updates and 60 simulator executions over 20 distinct task/state conditions, with
source and tensor checks. That is bounded integration evidence, not an EDPI
predictive brain, physical transfer, independent owner value or superiority.
The EDPI finite selector's [null comparison](../../../experiments/edpi_finite/SYMMETRY.md)
and Phase II's [open decision gate](../../../experiments/edpi_phase2/MATHEMATICS.md)
still apply.

## What the current field changes

| Research | Evidence and implication for this mission |
| --- | --- |
| [Value equivalence](https://proceedings.neurips.cc/paper_files/paper/2020/hash/3bb585ea00014b0e3ebe4c6dd165a358-Abstract.html), [value-equivalent sampling](https://proceedings.neurips.cc/paper_files/paper/2022/hash/3b18d368150474ac6fc9bb665d3eb3da-Abstract-Conference.html) | Modeling what decisions need is established. The original reviews also identify limits of the tabular demonstrations. Do not present predictive sufficiency itself as new. |
| [Calibrated value-aware learning](https://proceedings.mlr.press/v267/voelcker25a.html), [distributional equivalence](https://proceedings.neurips.cc/paper_files/paper/2023/hash/b0cd0e8027309ea050951e758b70d60e-Abstract-Conference.html) | A value objective and a risk-sensitive objective need different justification. Expected-value agreement does not establish tail-risk or constraint fidelity. |
| [MiraBench](https://arxiv.org/abs/2605.29360) | Twelve configurations and human-calibrated video judgments separate physical consistency, action fidelity and optimism. This is independent evaluation of other model families, not calibrated force metrology or an Embo assessment. |
| [WorldOracle v5](https://arxiv.org/pdf/2610.18826v5) | Paired real executions provide a stronger action-conditioned reference. Its inspected physical-state metric still uses a VLM with binary criteria. It does not replace independent contact/force measurement or provide our missing closed-loop acceptance result. |
| [CureWM](https://arxiv.org/abs/2610.09134) | Execution-verified perturbations improve failure sensitivity. On LIBERO-Goal, reported optimism falls 79.55% to 30.17%, while false rejection rises 31% to 38% and task success falls 96.4% to 94.8% against matched fine-tuning. Score improvement alone is insufficient. |
| [Planning limits](https://arxiv.org/abs/2609.39235) | Short rollout versus distant goal and representation/cost geometry matter. Longer matched planning improves some reported cases. The paper does not establish a universal 5–10-step horizon or that scaling can never help. |
| [When World Models Lie](https://arxiv.org/abs/2609.34300) | Observed prediction errors can expose confidently wrong imagined safety. Its coverage theorem is trajectory-calibrated and time-averaged, with assumptions and extra error terms; it is not an every-action safety guarantee. Hardware evaluation uses replays. |
| [Counterfactual Quotient Models](https://arxiv.org/abs/2608.22092) | Directly studies common-mode cancellation and action-relevant predictions. Controlled state-based, linear-reward tests are promising; Walker is an adverse case. Paired reset/noise and continuation-policy dependence limit transfer. No originality claim for our contrast calculation. |
| [WhatIf](https://arxiv.org/abs/2611.33745) | The 25 November preprint explicitly couples candidate futures under shared latent physics. Identification requires supported actions and no hidden action confounding. Inspected v1 contains theory and experimental design without numerical outcome tables; implementation maturity is unestablished here. |
| [Action Perturbation metric](https://arxiv.org/abs/2611.15048) | The 11 November workshop study distinguishes state error from action sensitivity using two tasks and fixed TD-MPC2 components. Exact reset is a stated limitation; sensitivity-to-planning utility remains open. |
| [Conformal regret sets](https://arxiv.org/abs/2611.11973), [ROCP](https://proceedings.mlr.press/v306/wang26ar.html) | Strong contemporary decision-aware uncertainty alternatives. Their assumptions and optimization domains matter. We have no valid calibration population for the Ricci intervention; a conformal label would not manufacture one. |

[The decision-centric position paper](https://arxiv.org/abs/2606.15032) provides a
useful evaluation hierarchy, but is not a new experimentally verified qualifier.
[Online conformal loss minimization](https://arxiv.org/abs/2611.38217) and
[action-conditional guarantees](https://proceedings.mlr.press/v306/zhu26z.html)
remain serious candidates for a later justified statistical design; neither is
adopted here from its abstract alone.

## Source inspection changes the engineering choice

The pinned [CureWM implementation](https://github.com/jiuyixu25/CureWM/blob/8a7ee5dfd71eab09020db57754e72a4dc23c825b/src/curewm/backends/libero.py)
resets and executes altered action sequences. Its phase-related contact flag is
a gripper-command/time heuristic, not a tactile measurement. That distinction
must survive any adapter into Nisayon.

The pinned [ROCP implementation](https://github.com/TaoWangPenn/Risk-Optimal-Conformal-Prediction/blob/3ee0cf6e393d2e434368bc1fc7fe3abd03ed493f/rocp.py)
explicitly describes its global-beta empirical calibration as an approximation
to the paper's exact procedure. Source maturity and theorem scope are separate.
We inspected this file; we did not reproduce its full benchmark or transfer its
coverage claim to robot actions.

[WorldOracle's inspected judge source](https://github.com/WorldOracle-benchmark/WorldOracle/blob/abb4ca53ea590383b3e4a3d955b56433e8b3a1e0/acwmbench/metrics/physical_judge.py)
uses task-specific binary visual criteria. Occlusion and ambiguous identity
therefore need separate treatment in a physical qualification instrument.
The prediction evaluator must not silently become its own physical truth source.

The pinned [LeRobot action queue](https://github.com/huggingface/lerobot/blob/9fda2ddb130ac4a9b5187da776013bdef5c2e609/src/lerobot/policies/rtc/action_queue.py)
keeps atomic generation/cursor snapshots, model-space and processed continuations,
and request provenance. This makes action translation and execution history a
concrete interoperability boundary. It is not evidence that all scheduling or
hardware deadlines are qualified.

## Leading systems: absorb mechanisms, keep claims scoped

| Source current at inspection | What to absorb; what remains unproved here |
| --- | --- |
| [NVIDIA CoRL, 9 November](https://blogs.nvidia.com/blog/robotics-simulation-advancements-corl/) | World-action modeling and integrated training/simulation. Its 40/50 tasks achieved at least once is not an 80% trial success rate. |
| [GR00T source, 17 November pin](https://github.com/NVIDIA/Isaac-GR00T/tree/708617f5716c63fc0a327391492ea2b91977ae90) | Reviewed public code describes N1.7, relative end-effector actions and NVIDIA deployment. Keep that released interface distinct from the GR00T 2 announcement and from Apple Silicon capability. |
| [LeRobot 0.7.0, 5 November](https://huggingface.co/blog/lerobot/lerobot-release-v070) | Growing model adapters, training and serving infrastructure. Reuse versioned contracts; popularity does not establish measurement validity. |
| [Physical Intelligence π0.7, 16 April](https://www.pi.website/blog/pi07), [RTC, 9 June 2025](https://www.pi.website/research/real_time_chunking) | Multimodal conditioning and asynchronous continuation matter. Separate prompted/coached behavior and subsequent high-level fine-tuning from zero-shot autonomy; preserve observation-to-execution timing. |
| [OpenAI engineering, 3 November](https://openai.com/index/accelerating-engineering-for-the-physical-world/) | Cross-disciplinary design/simulation workflows and explicit manufacturing-review limits. Its engineering demonstrations and BenchCAD results are not a contact-control benchmark against Nisayon. |
| [Tesla CoRL 2026](https://www.tesla.com/en_jo/event/tesla-x-corl-26) | Integrated perception, controls and embodied data collection are relevant. The reviewed official event/AI material does not supply a reproducible task-matched comparison; do not rank Optimus from presentation or hiring evidence. |
| [Gemini Robotics 2.5, 10 November](https://deepmind.google/blog/gemini-robotics-2-5-accelerates-real-world-physical-intelligence/) | Whole-task and industrial workflow evaluation. Company-reported demonstrations are useful leads, with different robots, tasks and access conditions from our apparatus. |

No model weights were downloaded, no remote inference was purchased, and no
foundation model was trained in this work. Large released models are potential
future evidence providers, not dependencies selected without local compatibility,
license, cost and measured utility checks.

## Selected implementation and why

| Decision | Alternatives considered | Selection and failure boundary |
| --- | --- | --- |
| Immediate predictive evidence | Uniform error bounds; independent loss intervals; Bayesian expected loss; conformal risk/regret; finite joint scenarios | Exact finite joint regret plus separate absolute loss and admissibility. Fits the available explicit models without invented calibration or priors. Finite coverage remains a premise; no continuous-action or learned prediction guarantee. |
| Landing semantics | Floating reassociation/epsilon; rationalizing continuous control; continuous event localization; explicit sampled transition | Frozen integer-tick transition and an independently written trace audit. Appropriate to the existing 50 Hz sampled producer. Native results reject promotion because three completions regress. |
| Prediction-to-execution evaluation | Visual score alone; action label; full command/trajectory evidence | Preserve proposed/admitted/issued/applied distinctions and recompute downstream physics. Future physical measurements remain necessary. |
| Architecture | New world-model engine; direct predictive controller; existing qualification engine with replaceable evidence providers | Extend the existing engine offline. The native control gate stays independent; provider/schema expansion remains proposed until an actual model integration requires it. |

The [implemented mathematics and boundary](../../../docs/EDPI_PREDICTIVE.md)
are deliberately limited. Standard exact arithmetic is preferable to a learned
approximation for this small supplied table; selecting it does not claim that
classical models are generally stronger than learned perception or dynamics.
The test suite checks 729 small games and adverse evidence conditions. Native
execution and local timing are retained in this packet.

## A sharper research question

**Can a model's action comparison remain useful after the execution system
changes its effective intervention?** A command may be clipped, delayed,
rejected, blended or transformed. A predictive uncertainty set must then cover
the resulting closed-loop consequences, not only the originally proposed action.
This is a proposed investigation, not an originality claim. Compare against
conventional robust/adaptive MPC, runtime assurance, current counterfactual and
conformal methods before asserting a contribution.

The phase experiment supplies a concrete warning. The candidate gains five net
completions but loses three existing completions. Its compound case succeeds even
without the diagnosis action. A persuasive imagined recovery, improved aggregate
score or selected action label would each have concealed part of the mechanism.

Next resolve the numerical/nominal gates using the retained adverse cases, then
freeze a decision-discriminating predictive experiment with strong baselines and
fresh confirmation. Keep the Braude measurement pilot and independent owner-value
obligations intact. There is substantial work possible without today's hardware,
and it can produce useful negative results as well as improvements.
