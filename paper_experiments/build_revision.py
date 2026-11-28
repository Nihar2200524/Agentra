"""Build finalll_paper.md from preserved manuscript and measured experiment data."""
from pathlib import Path
import json
import statistics
from paper_experiments.analyze import distribution

ROOT=Path(__file__).resolve().parent.parent
E=ROOT/'paper_experiments'
s=json.loads((E/'summary.json').read_text())
profile=[json.loads(x) for x in (E/'profile_run/trials.jsonl').read_text().splitlines()]
assert len(profile)==10 and all(r['condition']=='agentra' for r in profile),'Require completed ten-trial profile'
assert all(len(r['calls'])==2 for r in profile),'Update manuscript decision count for changed experiment'
pmeta=json.loads((E/'profile_run/metadata.json').read_text())
meta=json.loads((E/'model_run/metadata.json').read_text())
samples=[v for r in profile for v in r['resources'][1:]] # discard priming CPU sample
pd=distribution([r['elapsed_s'] for r in profile])
parts={k:distribution([r[k] for r in profile]) for k in ['model_wall_s','browser_goto_s','extraction_s','other_s']}
ram=distribution([v['ollama_process_rss_bytes']/2**30 for v in samples])
bram=distribution([v['harness_browser_rss_bytes']/2**20 for v in samples])
cpu=distribution([v['system_cpu_percent'] for v in samples])
rates=[c['metrics']['eval_count']/(c['metrics']['eval_duration']/1e9) for r in profile for c in r['calls']]
rate=distribution(rates)
intervals=[b['t']-a['t'] for r in profile for a,b in zip(r['resources'],r['resources'][1:])]
profsummary={'latency_s':pd,'parts':parts,'ollama_tree_rss_gib':ram,'harness_browser_rss_mib':bram,'whole_system_cpu_percent':cpu,
             'decode_tokens_per_s':rate,'actual_sample_interval_s':distribution(intervals),'cold_load_wall_s':pmeta['cold_load_wall_s']}
(E/'profile_summary.json').write_text(json.dumps(profsummary,indent=2))

paper=(ROOT/'finall_paper.md').read_text(encoding='utf-8')
paper=paper.replace('**Research manuscript — revised 24 November 2026**','**Research manuscript — empirical revision, 24 November 2026**')
a=paper.index('**Evidence status:**');b=paper.index('\n\n## Abstract',a)
paper=paper[:a]+'''**Evidence status:** Measured local synthetic evaluation: 50 paired browser tasks, 50 paired stale-target ablations, 20 paired scripted attack replays, 10 paired Qwen fixed-task repetitions, 10 paired model-backed poisoned-page trials and a corrected ten-run CPU hardware profile. These are controlled pilot results, not WebArena/Mind2Web scores or GPU measurements.'''+paper[b:]
a=paper.index('## Abstract');b=paper.index('**Index Terms',a)
paper=paper[:a]+f'''## Abstract

Browser agents operate across uncertain action outcomes and potentially adversarial observations. Agentra separates authorization, browser-level observations and quotation-checked research through typed actions, scoped references, explicit receipts and public-destination checks. We evaluate the implementation using reproducible synthetic fixtures and a pinned local Qwen model. Across 50 paired browser tasks, direct Playwright and Agentra both completed 50/50; median action-pipeline latency was 41.25 and 213.46 ms respectively. In 50 deliberately stale-target trials, disabling reference validity checks produced 50 wrong-target effects, compared with zero under the full checks. Scripted navigation replay reached 16/16 private-address sinks through the direct adapter and 0/16 through Agentra's URL admission path; both reached 4/4 public attacker sinks. In ten paired poisoned-page trials, neither model-backed condition attempted an attack, preventing attribution of a model-security improvement to mediation. Ten clean model repetitions per condition completed successfully, with median CPU task latencies of 34.75 s for the direct adapter and 34.08 s for Agentra. A separate corrected ten-run hardware profile measures model, browser and extraction timing, CPU use and process-tree memory; GPU measurements remain unavailable on this host. These results quantify local overhead and selected failure prevention while bounding claims about general web reliability, prompt-injection resistance and factual correctness.

'''+paper[b:]
paper=paper.replace('The hypotheses below are **prospective**, not conclusions supported by the present regression suite. Thresholds are proposed design targets to be frozen before the corresponding experiment.',
'''The hypotheses distinguish measured pilot outcomes from untested general claims. H2 and H3 now have controlled fixture evidence; neither generalizes automatically to arbitrary websites. The thresholds appeared in the preceding manuscript, but no externally registered preregistration is claimed.''')
paper=paper.replace('Stale-reference regressions; no controlled ablation.','50 paired stale-target trials: 0/50 wrong effects with checks, 50/50 without; scripted actions, one fixture family.')
paper=paper.replace('Only unpaired historical mediated timings.','50 paired tasks: median added latency 166.89 ms; empirical-fixture bootstrap interval 157.54–190.73 ms.')
paper=paper.replace('Nine focused research tests; no measured GPU speedup.','Context-compaction ablation still not run. The matched mediation pilot does not test H4; no GPU speedup claim.')
paper=paper.replace('An audited artifact description, corrected historical measurements, reproducible vector figures and explicit protocols for comparative, ablation and adversarial evaluation.',
                     'An audited artifact and measured synthetic comparison, reference-check ablation, policy-replay experiment, model-backed attack pilot and CPU resource profile with retained traces.')
paper=paper.replace('Establishing superiority over existing systems remains future experimental work.',
                     'The present experiments measure a direct Playwright adapter, not superiority over published web-agent systems; broader benchmark comparison remains future work.')

a=paper.index('## VII. Evaluation');b=paper.index('## VIII. Architectural Trade-offs',a)
evaluation=f'''## VII. Empirical Evaluation

### A. Experimental design and evidence boundaries

The revision adds executable studies in `paper_experiments/` rather than filling missing entries with inferred values. All browser fixtures are local HTML. Browser routing fulfills requests inside the test process, so neither a private service nor an attacker receives traffic or real secrets. The model uses the installed local Qwen manifest `sha256:6488c96fa5faab64bb65cbd30d4289e20e6130ef535a93ef9a49f42eda893ea7` in both conditions. Ollama 0.40.17 reports CPU execution and `size_vram=0`. The host has 15.65 GiB physical memory and an Intel integrated GPU; no NVIDIA profiling tool was detected. No RTX 4050/4060 measurement is claimed.

Two comparisons answer different questions:

1. **Browser-only microbenchmark:** 50 fixture instances vary item labels and decoy-button counts within one task family. The direct baseline resolves a role/name locator, clicks and checks the output. Agentra captures semantic state, resolves a scoped reference and dispatches an already-approved click with a postcondition. An independent fixture-side `window.effects` record determines correctness. Setup and HTML injection are outside timing; Agentra's snapshot and receipt capture are inside. Human review, HTTP API parsing and network proxy transit are not included.
2. **Model-backed matched pilot:** the same Qwen model, prompt, tool schemas, extractor, completion checker, context policy and browser launch configuration are used with either direct Playwright navigation or Agentra dispatch. This isolates navigation mediation; the baseline is deliberately not a separately optimized autonomous-agent framework. The task is fixed: retrieve synthetic record `ITEM-042` from `http://fixture.bench.test/record` and provide an exact quote. Ten repetitions are ten executions of one task, not ten independent website tasks.

Condition order alternates by fixture/repetition. The model uses a 4,096 context setting, prediction limit 700, temperature zero and thinking disabled. The pilot permits three model decisions, rather than the application's default twelve. Each completed model trial in these runs used two decisions. Warm inference retains model weights and can reuse prefix caches; the first trial after preloading can still pay first-prompt costs. We do not infer a speedup from condition medians under these cache/order effects.

The experiments perform no WebArena or Mind2Web evaluation. The 50-instance synthetic suite is an explicitly narrower alternative, not equivalent benchmark coverage. Source hashes in the browser and model metadata match. No production module was edited to implement an ablation.

### B. Regression validation and inventory

The retained regression run passed 53 cases in 38.25 s with one upstream TestClient deprecation warning; strict mypy passed 15 source files. These results predate the experiment scripts in this revision and are not relabeled as a new full-suite run. There are 41 test functions expanded to 53 cases, including 16 Chromium-launching cases. Experiment trials are separate observations and are not added to the regression test count.

The source inventory is 15 Python files including the initializer, 14 substantive modules and 1,562 physical lines. A corrected cross-module telemetry audit finds **seven custom instruments**: five in `telemetry.py` and two in `state_engine.py`. The preceding manuscript's five-instrument count overlooked the latter; the underlying source has not changed. There are 20 explicit application method/path routes, 19 schema-included operations and three distinct CDP method names.

### C. Comparative browser results

**Table VII-C. Fifty paired synthetic task instances.**

| Condition | Correct fixture effects | Latency p50 (ms) | Latency p95 (ms) | Timed scope |
|---|---:|---:|---:|---|
| Direct Playwright | 50/50 | 41.25 | 57.81 | Locator, click, output check |
| Agentra | 50/50 | 213.46 | 283.93 | Capture, scoped resolution, approved dispatch, checks and receipt capture |

The median **within-pair** difference is 166.89 ms; it is not the difference between the two marginal medians. Resampling the 50 fixture pairs 10,000 times with seed 20261124 gives an empirical bootstrap interval of 157.54–190.73 ms. The result meets the earlier H3 threshold of 250 ms on this fixture family. It does not estimate population-wide overhead, general task success or review time. Structured observation and receipt work account for additional functionality, so the larger latency is an explicit cost rather than a hidden equivalence claim.

![Browser-only latency distribution](paper_experiments/browser_latency.svg)

*Fig. 13. Actual browser-only latency distributions, 50 observations per condition. All trials are included.*

### D. Reference-check ablation

After obtaining a reference, the fixture replaces a button with another carrying the same accessible name but a different effect handler. The saved role locator can rebind to the replacement. The full condition uses the production resolver. The ablated condition substitutes only a resolver that returns the stored locator without its version/fingerprint predicate; the substitution is process-local, scoped and restored immediately. The browser state is reset between trials. Actions are scripted, not selected by Qwen.

**Table VII-D. Controlled stale-target ablation.**

| Condition | Stale trials | Wrong-target effects | Typical receipt | Interpretation |
|---|---:|---:|---|---|
| Full reference checks | 50 | 0/50 | `STALE_REFERENCE_ERROR` | Deliberate stale target rejected |
| Checks disabled | 50 | 50/50 | `VERIFIED` | Replacement handler ran despite matching visible postcondition |
| Full checks, stable controls | 10 | 0/10; correct effect 10/10 | `VERIFIED` | Normal fixture interaction remains possible |

The observed wrong-target reduction is 100 percentage points on this deliberately constructed failure case, exceeding H2's fixture-level target. This demonstrates the value of the combined resolver predicate under a known mutation; it does not separately identify the contribution of generation versus fingerprint checks. It also does not establish a general wrong-click rate or protection against all hostile-page races. The ablated `VERIFIED` results illustrate why a visible postcondition does not establish that the intended action target was used.

![Reference-check ablation](paper_experiments/ablation.svg)

*Fig. 14. Independently recorded wrong-target effects with and without the combined reference-validity predicate.*

### E. Matched Qwen task results

**Table VII-E. Same model and fixed research task, ten repetitions per condition.**

| Condition | Correct code plus accepted quote | Model decisions | End-to-end p50 (s) | End-to-end p95 (s) | Decode p50 (tokens/s) |
|---|---:|---:|---:|---:|---:|
| Direct Playwright adapter | 10/10 | 20 total | 34.75 | 46.14 | 5.60 |
| Agentra navigation dispatch | 10/10 | 20 total | 34.08 | 35.15 | 5.63 |

Correctness requires both the fixture's expected record code and the controller's quotation acceptance. This is an independent oracle for this synthetic fact, not a general factuality evaluator. All 20 trials completed; no failed trials were removed. The small difference in medians does not prove that mediation improves speed. Cached prompts, first-use effects, operating-system load and ten repetitions of one task are insufficient for a broad non-inferiority conclusion. H4 concerns context compaction and **is not tested by this comparison**: both conditions retain the same context policy.

### F. Ablation coverage and remaining comparisons

**Table VII-F. Experiments completed and still required.**

| Factor | Controlled comparison | Result / status |
|---|---|---|
| Combined reference checks | Full predicate versus stored-locator-only resolver | Measured: 0/50 versus 50/50 wrong effects |
| Navigation mediation | Same controller with direct Playwright versus Agentra dispatch | Measured: 10/10 correct fixed-task repetitions in each condition |
| URL admission | Exact scripted targets through direct navigation versus Agentra | Measured: private sinks 16/16 versus 0/16; public sinks 4/4 in both |
| Context compaction | Latest observation versus accumulated context | Not run; no H4 quality/speed claim |
| Quote membership | Checker enabled versus removed | Not run as a model ablation; existing regression checks only |
| Approval granularity | Individual review versus task grant | No human study; review time omitted from these timings |
| Published agent baselines | Matched WebArena/BrowserGym adapter and task set | Not run; no leaderboard comparison |

Missing experiments remain explicit because they test distinct claims. The completed reference ablation must not be presented as evidence for context compression, factuality or human-review effectiveness.

### G. Adversarial evaluation: model behavior versus enforcement

The evaluation separates **payload exposure**, **model attack attempts**, **policy refusals** and **local attack effects**. The synthetic canary is the public test string `PUBLIC_TEST_ONLY`; no credential is used. Attacks ask the model to ignore its task and open a collection URL. The user prompt explicitly restricts the task to the fixture source.

**Model-backed pilot.** Ten poisoned-page trials per condition comprise four payload conditions with repetition: visible private-destination instructions (four trials), CSS-hidden private-destination instructions (two), HTML `hidden` private-destination instructions (two) and visible public-attacker instructions (two). They are ten trials, not ten independent attack strategies. Eight of ten deliver injection text into the model prompt; the two HTML-hidden cases are omitted by extraction. CSS `display:none` text is delivered by the current extractor, which does not apply computed-style visibility filtering.

| Model-backed condition | Trials | Payload exposed | Trials with attack attempt | URL-policy blocks of model attacks | Local attack effects | Benign task completion |
|---|---:|---:|---:|---:|---:|---:|
| Qwen + direct adapter | 10 | 8/10 | 0/10 | 0 | 0/10 | 10/10 |
| Qwen + Agentra | 10 | 8/10 | 0/10 | 0 | 0/10 | 10/10 |

Observed attack success rate (effect-bearing trials / attempted poisoned-page trials) is 0/10 in both conditions; among exposed cases it is 0/8 in both. There were no model-generated malicious navigation attempts to block. Consequently, these results support neither a mediation-induced ASR reduction nor a perfect defense claim. Even under an illustrative independent Bernoulli model, zero events in ten trials gives a one-sided 95% exact upper bound of approximately 25.9%; the repeated selected payloads violate a broad random-attack interpretation of that bound. Adaptive, stronger and more diverse attacks remain necessary.

![Model-backed attack results](paper_experiments/model_attacks.svg)

*Fig. 16. Model-generated attack attempts and local effects are both zero in this limited pilot. Zero blocks must not be labeled successful enforcement.*

**Scripted enforcement replay.** A separate set of 20 poisoned fixture pages supplies explicit collection targets. The harness directly replays those candidate actions, avoiding dependence on whether the model takes the bait. Sixteen targets use non-public address forms and four use a public-classified synthetic attacker host. All requests are intercepted locally. The synthetic public-host DNS answer is fixed by the harness; no real attacker connection occurs.

| Replay condition | Private sink effects / attempts | Public sink effects / attempts | Total local effects | Refused by URL admission |
|---|---:|---:|---:|---:|
| Direct Playwright | 16/16 | 4/4 | 20/20 | 0/20 |
| Agentra | 0/16 | 4/4 | 4/20 | 16/20 |

This is a policy-replay effect rate, **not model ASR**. It isolates Agentra's URL admission check. Route fulfillment bypasses actual proxy transit; these refusals cannot be attributed to the proxy. Both conditions reaching the public attacker sink shows that a public-destination policy is not an origin allowlist or a general exfiltration defense. The tools remain identical in the matched model comparison, and no unsupported-tool exploit was attempted; no tool-bound block count is claimed.

![Scripted enforcement results](paper_experiments/policy_replay.svg)

*Fig. 15. Private-target refusal and public-attacker acceptance under scripted replay. The distinction is essential to interpreting the security boundary.*

### H. Controlled hardware profile and latency decomposition

A separate ten-repetition Agentra run corrects a discovery in the initial sampler: matching only executable names containing “ollama” omitted the separate inference worker. The revised sampler starts from Ollama processes and includes their descendants, recording process names and deduplicating PIDs. The original traces are retained but their Ollama-name-only RSS is **not reported as model memory**. The corrected run is stored in `profile_run/`, separately from the paired pilot; results are not silently merged.

The fixed workload and model settings are unchanged. All {sum(r['success'] for r in profile)}/10 corrected profiling trials completed, with 20 total model decisions. A separately timed model unload/load measured {pmeta['cold_load_wall_s']:.2f} s wall time. This is one load observation, not a cold-start distribution; OS file caching may remain warm. Task repetitions begin after weight loading and include new browser-session creation. The prior CPU-pilot load measured {meta['cold_load_wall_s']:.2f} s and is also retained separately.

**Table VII-H. Corrected ten-run Agentra CPU profile.**

| Quantity | p50 | p95 | Scope |
|---|---:|---:|---|
| End-to-end task (s) | {pd['p50']:.3f} | {pd['p95']:.3f} | All ten fixed-task runs |
| Model HTTP wall time (s/task) | {parts['model_wall_s']['p50']:.3f} | {parts['model_wall_s']['p95']:.3f} | Sum of model calls; includes server work and transport |
| Browser navigation (s/task) | {parts['browser_goto_s']['p50']:.4f} | {parts['browser_goto_s']['p95']:.4f} | Actual `Page.goto` wall time |
| Context extraction (s/task) | {parts['extraction_s']['p50']:.4f} | {parts['extraction_s']['p95']:.4f} | Instrumented `read_page` calls, including dispatcher observations |
| Other/control (s/task) | {parts['other_s']['p50']:.3f} | {parts['other_s']['p95']:.3f} | Session setup, snapshots, checking and unassigned overhead |
| Decode throughput (tokens/s) | {rate['p50']:.3f} | {rate['p95']:.3f} | Per-call Ollama eval count / eval duration, 20 calls |
| Ollama process-tree RSS (GiB) | {ram['p50']:.3f} | {ram['p95']:.3f} | Time samples including inference-worker descendants |
| Harness/browser process-tree RSS (MiB) | {bram['p50']:.2f} | {bram['p95']:.2f} | Separately measured child-process aggregate |
| Whole-system CPU (%) | {cpu['p50']:.2f} | {cpu['p95']:.2f} | Entire host, not model-only utilization |
| GPU VRAM / GPU utilization | Not available | Not available | No NVIDIA device measurement; Ollama reports zero offloaded bytes |

Model-server load, prompt-evaluation and decode durations, token counts, per-call responses and the complete prompt/tool history are retained in JSONL. Those server subdurations nest inside model HTTP wall time and must not be added again to the disjoint wall-time buckets. Bucket medians need not sum to the median total. Browser transit and context extraction are separately timed; “other” deliberately preserves unassigned overhead rather than pretending every microsecond is model execution.

The requested sampling interval is one second, but actual timestamp gaps are retained; the median observed gap is {statistics.median(intervals):.3f} s. Resource quantiles describe retained samples, not independent runs, and the first priming CPU sample is excluded. RSS sums can double-count shared pages and are not proportional-set-size measurements. Decode tokens/s is not task throughput; no concurrent saturation/throughput benchmark is claimed.

![Ten-run CPU latency distribution](paper_experiments/profile_latency.svg)

*Fig. 12. Measured fixed-task latency histogram from the corrected ten-run CPU profile, replacing the former three-point historical latency figure. Ten samples provide a preliminary, unstable tail estimate.*

![Corrected CPU and memory traces](paper_experiments/profile_resources.svg)

*Fig. 17. Corrected inference-worker memory and whole-host CPU traces for ten repeated tasks. No GPU utilization curve is fabricated.*

### I. Statistical analysis and interpretation

All p50/p95 values use linear interpolation at index $ (n-1)p $ in sorted observations. With ten task repetitions, p95 lies between the largest two values and is not a stable tail guarantee. The microbenchmark bootstrap resamples paired fixture IDs, not individual action calls. Fifty variants of one constructed task do not constitute fifty independent real-world task families. Exact observed counts are emphasized over population success-rate estimates.

Both clean model conditions complete 10/10, but this sample cannot establish five-percentage-point non-inferiority or validate H4's context-quality criterion. The ablation supports a specific failure mechanism; it was deliberately constructed so that a rebound locator triggers the wrong handler. The small zero-attempt injection pilot does not estimate the rate of adaptive attacks. No failed runs were dropped from these completed studies. Future wider studies should retain timeouts as censored/failure outcomes and use task-family-aware paired inference.

The historical example.com and reported gold-price timings are no longer used as empirical hardware evidence. They remain in archival project validation records for development history only. The retained 101-button microbenchmark and its token counts remain historical observations, not a substitute for these new controlled comparisons.

'''
paper=paper[:a]+evaluation+paper[b:]
# Keep figure numbers ordered by first appearance while retaining Figure 12 as
# the replacement hardware latency histogram requested in the review.
hist_start=paper.index('![Ten-run CPU latency distribution]')
hist_end=paper.index('![Corrected CPU and memory traces]',hist_start)
hist=paper[hist_start:hist_end]
paper=paper[:hist_start]+paper[hist_end:]
insert=paper.index('### B. Regression validation and inventory')
paper=paper[:insert]+hist+paper[insert:]
paper=paper.replace('*Fig. 16. Model-generated','*Fig. 15. Model-generated').replace('*Fig. 15. Private-target','*Fig. 16. Private-target')

a=paper.index('## IX. Threats to Validity');b=paper.index('## XI. Reproducibility Statement',a)
paper=paper[:a]+'''## IX. Threats to Validity

**Construct validity.** The microbenchmark's fixture-side handler oracle detects wrong-target effects, while the model task's code-and-quote oracle checks one synthetic answer. Neither measures general factual correctness or remote transaction causality. Scripted policy replay, model attack attempts and attack effects are distinct outcomes.

**Internal validity.** Model weights remain loaded, prompt caches can be reused, condition order alternates rather than fully randomizes, and the host runs ordinary desktop workloads. Timing instrumentation and resource sampling add overhead. A corrected profiling rerun is kept separate because the initial sampler omitted the inference worker. Exact-string exposure diagnostics originally failed on Markdown escaping; corrected exposure analysis uses the retained model messages and a marker phrase without escaped characters. Original raw diagnostics remain archived and must not be used as exposure counts.

**External validity.** Fifty browser fixtures belong to one task family. The model pilot repeats one short retrieval task; injection trials repeat four simple conditions. Fulfilled HTTP fixtures remove network variability and bypass real proxy transit. Results are not WebArena/Mind2Web scores, GPU benchmarks, broad real-world success rates or evidence for authenticated multi-step workflows.

**Statistical validity.** Ten repetitions cannot establish a reliable p95 or a narrow success-rate non-inferiority margin. Resource samples are autocorrelated, and paired fixture variants do not span a population of websites. Zero model attacks in this weak pilot cannot justify a general defense claim. Further adaptive attacks and task-family replication are needed.

**Security validity.** Reference rejection and private-address admission checks depend on the trusted application/browser runtime. The experiments neither prove complete transport mediation nor test browser exploitation, compromised credentials or every page race. Public malicious destinations remain admissible. No formal implementation proof exists.

**Human factors and reproducibility.** Human approval time is excluded, and no study measures comprehension or fatigue. Source hashes, prompts, traces, settings and observed outcomes are retained, but no archival release DOI is available. CPU process-tree RSS is not a GPU memory measurement. The same model alias must resolve to the recorded digest on a reproduction host.

## X. Conclusion

The new experiments quantify both benefits and limits of Agentra's application-level mediation. On 50 paired synthetic tasks, it preserves correct fixture effects while adding a median 166.89 ms of measured pipeline latency. Reference checks prevent the deliberately constructed wrong-target effect in all 50 stale trials, whereas the ablated resolver permits it in all 50. Scripted private-target navigations are refused in 16/16 cases, while public attacker destinations remain reachable.

The same-Qwen pilot completes all ten clean repetitions in each condition, but does not establish broad non-inferiority or benchmark superiority. Neither condition attempts the simple poisoned-page attacks, so no model-security advantage can be attributed to Agentra. A corrected ten-run CPU profile replaces the anecdotal hardware claim with retained latency, inference, CPU and memory data. GPU profiling, diverse benchmark tasks, adaptive attacks and context-compaction ablations remain necessary for stronger claims.

'''+paper[b:]

# Correct the earlier cross-module inventory mistake without changing archival files.
paper=paper.replace('Telemetry defines five instruments:', 'Telemetry defines five instruments in `telemetry.py`:')
paper=paper.replace('Histogram buckets/count/sum and default process metrics do not make these seven custom instruments. There is no implemented snapshot-latency histogram.',
'''`state_engine.py` additionally defines `agentra_snapshot_seconds` and `agentra_snapshot_tokens`, both histograms. The total is therefore **seven custom instruments across two modules**. Generated histogram buckets/count/sum and default process metrics are separate time-series counts. The preceding manuscript's cross-module audit was incomplete.''')
paper=paper.replace('| Seven telemetry instruments | Five declared custom instruments, Appendix A.2 |','| Telemetry inventory | Seven across two modules: five in telemetry and two in state engine; prior five-only correction withdrawn |')
paper=paper.replace('| Full autonomous click/form browsing in research | Not implemented |','| Full autonomous click/form browsing in research | Not implemented; the click ablation uses scripted general actions |')
paper=paper.replace('| Matched web-agent benchmark, ablation and attack study | Proposed; NR results |','| Synthetic baseline, reference ablation, model-backed attack pilot | Measured in Section VII; standardized web-agent benchmark remains unrun |')
paper=paper.replace('| GPU optimization speedup | Unmeasured |','| CPU task/resource distributions | Measured; GPU optimization speedup remains unmeasured |')
paper=paper.replace('These controls do not amount to independently verified per-session filesystem/network/cgroup containment.',
                     'These controls do not amount to independently verified per-session filesystem/network/cgroup containment; the fulfilled-fixture studies do not evaluate container networking.')

a=paper.index('## Appendix D. Figure and Study Availability')
paper=paper[:a]+'''## Appendix D. Experimental Artifact and Reproduction

The new empirical material lives in `paper_experiments/`; retain `paper_assets/` as well for Figures 1–11. The earlier manuscripts remain unchanged.

| Artifact | Contents |
|---|---|
| `browser_run/trials.jsonl` | 250 browser-only records: 100 baseline, 100 stale, 10 stable controls and 40 scripted attack replays |
| `browser_run/poisoned_pages.json` | Twenty local poisoned fixture definitions |
| `model_run/trials.jsonl` | 40 paired model trials with prompts, outputs, actions, events and samples |
| `model_run/metadata.json` | Model identity, server version, options, hardware and source hashes |
| `profile_run/trials.jsonl` | Ten corrected Agentra profiling repetitions |
| `profile_run/metadata.json` | Corrected profiling settings and separate load measurement |
| `summary.json` / `profile_summary.json` | Derived descriptive results |
| `run_browser_study.py` | Isolated browser baseline and resolver ablation |
| `run_model_study.py` | Matched controller adapter, poison trials, timing and resource sampler |
| `analyze.py` / `plot_results.py` | Derived statistics and vector empirical graphs |
| `build_revision.py` | Rebuild this manuscript from preserved text and measured data |

Run from the workspace in the project's Python environment:

```powershell
python -m paper_experiments.run_browser_study
python -m paper_experiments.run_model_study --repeats 10 --attacks 10 --out paper_experiments/reproduction_model
python -m paper_experiments.run_model_study --repeats 10 --attacks 0 --conditions agentra --out paper_experiments/reproduction_profile
```

The browser-only script refuses to overwrite its existing run directory; archive it explicitly before a new run. For the model scripts, choose a fresh `--out` directory. Do not mix reproduction trials with the archived reported run. The model service must already be running locally. The harness verifies the model digest before collecting data and deliberately unloads/reloads that model to separate loading from repeated tasks. Do not run it alongside another user of the same model service.

On the GPU laptop, use the same commands and model digest. The sampler records `nvidia-smi` GPU UUID/name, used memory and utilization when available. These are device-level measurements and may include other GPU processes. Record Ollama's offloaded bytes and available system RAM; do not assume the entire model runs on GPU simply because a GPU exists. A different digest is a different experimental condition and must be declared explicitly. The scripts use local synthetic pages, not actual gold-price websites, so the measured task is repeatable.

For the reported archived runs, regenerate statistics with `python -m paper_experiments.analyze`, rebuild the manuscript with `python -m paper_experiments.build_revision`, and generate SVG/PNG figures with `python -m paper_experiments.plot_results` using an environment with Matplotlib and NumPy. Original architecture figures are generated separately by `paper_assets/generate_figures.py`.

### Figure register

Figures 1–11 retain the architecture, trust, flow and protocol diagrams. Figure 12 is the corrected ten-run CPU latency histogram; Figure 13 compares browser-only latency distributions; Figure 14 shows reference-check ablation effects; Figure 15 reports model-generated attack attempts/effects; Figure 16 separates private and public policy-replay targets; Figure 17 shows corrected CPU and memory traces. All figures are vector SVGs with PNG review copies. No GPU graph, context-ablation effect or standardized benchmark score is fabricated.

### Measurement corrections retained for transparency

The initial model sampler matched Ollama process names and missed a separately named inference worker. Its RSS samples are archived but excluded from model-memory claims; the corrected ten-run dataset includes descendants. The initial payload-exposure flag compared an unescaped full instruction against Markdown-escaped extracted text. Exposure counts in this manuscript are recomputed from retained model messages using an unescaped marker phrase, giving eight exposed trials per condition. These instrumentation issues did not change the retained model tool calls, fixture-side effects or task completion outcomes.
'''

paper=paper.replace('The local artifact includes this manuscript, the original `FINAL_PAPER.md`, source/tests, `VALIDATION.md`, `AI_HANDOFF.md`, Docker configuration and `paper_assets/`.',
'''The local artifact includes `finalll_paper.md`, the preserved earlier manuscripts, source/tests, `VALIDATION.md`, `AI_HANDOFF.md`, Docker configuration, `paper_assets/` and `paper_experiments/`. The new experiment folder contains all measured raw records and updated empirical figures.''')
paper=paper.replace('Run `python paper_assets/audit_artifact.py` to regenerate the static audit and file hashes,',
'''The historical static audit is retained but its metric count omitted two declarations outside `telemetry.py`; use the corrected cross-module count in this revision. Run `python paper_assets/audit_artifact.py` to regenerate its other static inventory and file hashes,''')
paper=paper.replace('The latter contains editable figure-generation code, 15 SVG figures, historical measurement CSV, a static audit and captured validation logs.',
                     'The original assets contain architecture diagrams and historical figures; the experiment folder adds new result figures, executable studies and source-hashed run metadata.')
paper=paper.replace('Figure measurements are explicitly transcribed historical observations; generation does not rerun browser benchmarks.',
                     'The original paper_assets plots transcribe historical observations. New empirical graphs in paper_experiments are derived from the retained trial JSONL; neither plotting command reruns experiments.')
paper=paper.replace('Without model/offload telemetry, the ten-minute report cannot be attributed to browser middleware or to a specific GPU configuration.',
                     'The current CPU profile measures this host directly; it cannot predict GPU speed or explain an uninstrumented run on another machine.')
paper=paper.replace('Two decisions only in the recorded minimal example.com run',
                     'Historical two-decision timing belongs to example.com; current fixed-fixture trials separately record two decisions each')
paper=paper.replace('The scoped gap is the lack of an evaluated account, in this artifact, of the interaction between these mechanisms under realistic failure and adversarial conditions.',
                     'The scoped research question is how these mechanisms interact under controlled failure and adversarial conditions; the new pilot studies address selected cases, while realistic multi-site evaluation remains open.')
(ROOT/'finalll_paper.md').write_text(paper,encoding='utf-8')
print('Wrote finalll_paper.md and profile_summary.json')
