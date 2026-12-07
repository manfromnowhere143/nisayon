# Learning from contribution outcomes

A merged correction can be useful without proving that the procedure that found
it will help on the next problem. Nisayon now retains those two questions
separately. Its [first catalogue](contributions/learning/2026-12-06/README.md)
binds a 64-row portfolio snapshot, eight contrasting cases and five candidate
procedures to existing evidence. This extends the existing notes, focused source
search and [bounded investigator](ENGAGEMENT_INVESTIGATIONS.md).

The [7 December successor](contributions/learning/2026-12-07/README.md) records
Linfeng's acceptance of Retriever #29, with an exact merge receipt. Select its
dated catalogue explicitly for later tasks. The 6 December snapshot and its
source bindings remain unchanged; all five procedures are still candidates.

The implementation verifies source bindings and prepares selected evidence.
It does not establish autonomous discovery, learned improvements, owner savings
or superiority over another memory system. The existing experiment and delivery
boundaries remain responsible for consequential actions.

```mermaid
flowchart TB
    accTitle: Contribution evidence and proposed procedure reuse
    accDescr: Retained observations support source-bound case records and candidate procedures. A bounded selection enters the existing investigator. Future comparison on later and unrelated cases is required before a procedure is promoted. No memory record authorizes execution.
    A["Retained source, runs and review receipts"] --> B["Case records<br/>technical result · adoption · limits"]
    B --> C["Candidate procedures<br/>applicability · counterexamples"]
    C --> D{"Source bytes, task date<br/>and family exclusions valid?"}
    D -- no --> E["Refuse selection<br/>retain the record"]
    D -- yes --> F["Bounded evidence packet"]
    F --> G["Existing investigator<br/>proposal requires review"]
    C -. "future evaluation" .-> H["Later related cases<br/>and unrelated interference cases"]
    H -. "equal information and full cost" .-> I["Compare previous procedure<br/>retain adverse results"]
    I -. "separate qualification" .-> J["Accept scoped reuse or reject"]
```

## What is retained

The catalogue records why a case was selected, its original author and role,
linked investigation family, source references, technical outcome, adoption or
closure, costs and remaining limitations. An author's adoption, upstream merge,
current source presence, independent replication and measured owner benefit are
different observations. They must not collapse into a single success label.

Retriever #3/#23 share a record/replay family; Linfeng's #25/#26 remain his work.
Retriever #29 retains the initial finite-timestamp correction and the NaN
counterexample that required a second change. LeRobot #5627 retains author
adoption and a rerun on exposed fixtures. GR00T #819 retains delivery without
assuming adoption. LeRobot #5295 records historical maintainer acceptance;
#4943 records architectural supersession. MuJoCo #3717 preserves the mistaken
assumption that agreement with the C reference established physical correctness.

All eight owner-value fields remain `unmeasured`. The 64-row portfolio is a
dated snapshot of the audited set, including internal and reference-only work;
it is not 64 independent external successes. The additional GR00T qualification
is identified separately. Other sessions and experiments remain in their source
packets and shared memory; this catalogue is a curated starting set, not an
exhaustive transcription of the workspace.

## Retention and retrieval

Raw evidence remains at its original path. Case records carry SHA-256 bindings;
procedures reference the cases, including adverse outcomes. Corrections use a
new dated catalogue and a superseding note. Preserve earlier catalogues and their
source bytes. Git history and the existing append-only note writer provide
continuity; hashes alone do not authenticate an author or establish truth.

The small [memory index](../memory/INDEX.md) points to the catalogue. Existing
`nisayon start --focus` and source search locate the underlying work. A ranker
may later propose procedure IDs, but the selection interface remains unchanged:
it verifies every source binding, includes every origin of the selected procedure,
and refuses an excluded family. It never removes an inconvenient counterexample
to fit a proposed lesson.

```sh
uv run --frozen python -m nisayon.contribution_memory verify

# Use the actual task's UTC cutoff. A catalogue written later is refused.
uv run --frozen python -m nisayon.contribution_memory select \
  --procedure verify-consumer-contract \
  --as-of 2026-12-07T00:00:00Z \
  --exclude-family held-out-owner-case \
  --output .nisayon/contribution-evidence.json
```

The example date and excluded family are placeholders for a future task, not an
executed evaluation. Output publication refuses overwrite. The selected JSON can
be supplied as an explicit `--evidence` file to `nisayon.engagement_agent`; include
the relevant original source files within its existing total packet bound.
Preparing evidence makes no model call. The investigator still requires its
fresh live thread, runtime checks and separate invocation.

Catalogue and selected packets are limited to 256 KiB; individual source reads
to 4 MiB and total verified sources to 16 MiB. This version uses the existing
strict JSON decoder and atomic writer, adds no dependency and runs locally on
Apple Silicon. A larger record set can be partitioned into dated catalogues.
Partitioning and query relevance have not been benchmarked at workspace scale.

`recorded_at` is when the lesson became available, not when the old PR happened.
This prevents newly inferred retrospective knowledge entering earlier tasks
through this selector. Case-family exclusion blocks declared linked cases.
Neither metadata check is a security or evaluation-isolation boundary: incorrect
dates, missing family links, external files and exposed answers can still spoil
a study. Test isolation must be established independently. Text from a source
remains untrusted data even when its hash matches.

## Contemporary alternatives and the selected boundary

Assessment: 6 December 2026. Literature cutoff: 3 December 2026. Dates were
checked against original publications; live implementation inspections are dated
separately in the [source assessment](contributions/learning/2026-12-06/sources.json).
These are relevant comparators, not an exhaustive ranking or replications.

| Primary source | Relevant evidence and maturity | Decision for Nisayon |
| --- | --- | --- |
| [Anthropic: components of agent memory](https://www.anthropic.com/research/components-of-agent-memory), 6 Nov 2026 | Publisher experiments separate transcripts, notes, representations and injected context. Wikis help some multi-source tasks; other tasks gain little or accumulate larger representations than the corpus. | Preserve source search beneath a small index. Curated procedures can be revised without rewriting raw observations. Do not restrict learning to failures alone. |
| [OpenAI: Performance Factory](https://openai.com/index/how-openai-performance-factory-keeps-chatgpt-fast/), 19 Nov 2026 | Production workflow report: durable tasks, challenges to diagnoses, deployment recovery checks and incident backtests. Authors explicitly exclude resolution-bearing memories from diagnostic backtests. | Separate proposal, adoption and realized outcome. Test investigation quality and handoff quality separately; charge owner attention. |
| [ACE v3](https://arxiv.org/abs/2510.04618v3), 29 Mar 2026 | ICLR 2026 context adaptation; incremental playbook updates avoid repeated summary collapse. Reflector errors can damage memory. Official `playbook_utils.py` was inspected at blob `a457ba9`; several mutation operations remain TODO in that inspected implementation. | Preserve incremental, inspectable procedures. Model curation remains a proposal; helpful/harmful counters alone do not qualify engineering reuse. |
| [Meta-Harness v1](https://arxiv.org/abs/2603.28052v1), 30 Mar 2026 | Searches harness code using source, scores and traces; holds test results away from the proposer. Published Terminal-Bench artifact exposes a discovered harness, not a complete reproduction of every search experiment. | Preserve unsuccessful candidates and traces. Defer automatic harness search until a valid target evaluation and full search budget exist. |
| [AgentCL v3](https://arxiv.org/abs/2606.02461v3), 26 Sep 2026 | Compares non-parametric memory on dependent, conventional and independent task streams. Its evaluation exposes interference and memory-induced degradation. This is independent academic comparative evidence, not a Nisayon replication. | Require later reuse and unrelated interference controls; retrieval accuracy alone is insufficient. |
| [Jetriever v2](https://arxiv.org/abs/2611.21478v2), 18 Nov 2026 | Utility scoring addresses implicit relevance missed by similarity. The paper reports 84.8% rank-one retrieval on 125 InMind tasks; full-pool scoring scales linearly and the broader MAB sample contains 60 questions. | Retain as a learned retrieval comparator. Current explicit selection is a bounded fallback, not evidence that keywords are best. A replacement must improve later engineering decisions at measured total cost. |
| [Ask, Forget, Repair v1](https://arxiv.org/abs/2611.36401v1), 26 Nov 2026 | Six-model synthetic study distinguishes displayed provenance from runtime enforcement and measures utility costs. Simulated users and non-adaptive attacks limit transfer. | Memory never grants execution or communication authority. Preserve source lineage through curation; this module does not claim to enforce a general anti-poisoning policy. |
| [LongMemOS v1](https://arxiv.org/abs/2612.04831v1), 3 Dec 2026 | Deterministic writes, supersession and published audit records are relevant prior art. Its official audit-kit README identifies the retrieval core as closed source; source-level builds and raw binaries are unavailable there. | Keep local portable records; do not import published benchmark scores as a qualification of this machine or task. Blind service evaluation remains a possible later comparison. |
| [AML Cycle 2](https://agentmemories.ai/blog?post=phase2-results-20261119), 19 Nov 2026 | Organizers report 150 coding tasks under relevant and noisy memory conditions, 300 scored executions. Tracks have different metrics; endpoint submissions and organizer review do not establish Nisayon owner value. | Use relevant/noisy conditions as an evaluation comparator; do not rank candidates across incompatible tracks. |

The selected implementation solves retention, provenance checking and explicit
selection now. It leaves learned retrieval, consolidation and harness optimization
replaceable. Those methods require task-specific evaluation; installing a popular
memory framework would not establish their value here. This is a research-facing
component with deterministic controls, not deployment-qualified autonomous learning.

## What would demonstrate improvement

Freeze one candidate procedure and the current workflow before later cases arrive.
Compare source search alone, source search plus existing notes, and the selected
procedure at the same model, tools, verifier and total resource cap. Evaluate
decision correctness, harmful acceptance, missed useful work, abstention,
duplicate activity and complete cost. Preserve unknown measurements as unknown.
Include a later case with relevant reusable structure and an unrelated case where
extra memory might distract. Count related PRs as one investigation family.

All currently curated cases have already informed the procedures, so they are
development evidence. None is an untouched confirmation set. Hold evaluation
answers outside the investigator's reachable evidence, audit what it actually
saw, and retain failures. A claimed advantage must survive these comparisons and
an independent owner outcome; no such advantage is reported by this addition.

The [verification record](contributions/learning/2026-12-06/verification.json)
covers serialization, changed-source refusal, date/family exclusions, unsupported
promotion refusal, and compatibility with the existing evidence reader. It does
not check semantic truth, completeness, ranking quality or sustained autonomous
behavior. These limits remain explicit in the engineering decision register.
