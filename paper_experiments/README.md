# Empirical paper revision

Read `../finalll_paper.md` for the new manuscript. The application displays normal task progress and answers at **http://localhost:8000** on the computer running Agentra. These research experiments are separate command-line runs; their outputs are saved here rather than shown in the application UI.

## Reported outputs

- `browser_run/trials.jsonl`: 250 deterministic records covering 50 paired baseline tasks, 50 paired stale-target ablations, 10 stable controls and 20 paired policy replays.
- `model_run/trials.jsonl`: 40 actual Qwen trials: 10 clean and 10 poisoned-page trials in each of two conditions.
- `profile_run/trials.jsonl`: 10 additional Agentra trials with corrected inference-worker memory sampling.
- `summary.json`: baseline, ablation and model-pilot statistics.
- `profile_summary.json`: corrected ten-run CPU profiling statistics.
- SVG files: vector figures linked from the manuscript; PNG files are review copies.

All model runs used the same verified Qwen manifest. This machine used CPU inference; GPU VRAM/utilization results are unavailable. Synthetic fixtures intercepted every browser request and did not contact private services or attacker servers. No production source file was changed by the ablation.

## Reproduce on the GPU laptop

Start Ollama with the same installed model, activate the project's Python environment, and run from the workspace:

```powershell
python -m paper_experiments.run_model_study --repeats 10 --attacks 10 --out paper_experiments/friend_model_run
python -m paper_experiments.run_model_study --repeats 10 --attacks 0 --conditions agentra --out paper_experiments/friend_profile_run
```

Choose fresh output folders: the scripts refuse to overwrite existing trial data. The script verifies the recorded model digest before starting; a mismatch is a new experimental condition, not an interchangeable reproduction. It unloads/reloads the selected model for a separate loading measurement, so do not run it alongside another task using that Ollama instance. If `nvidia-smi` is available, each resource record includes device identity, used VRAM and GPU utilization. Inspect Ollama offload metadata as well: an installed GPU does not prove GPU inference.

The direct Playwright condition shares Agentra's controller, tools, extraction and quote checker; it substitutes direct navigation for mediated dispatch. It is a matched component baseline, not a published WebArena agent. The hardware workload is one fixed synthetic retrieval task, not today's gold rate. The poisoned-page pilot repeats four simple visibility/destination conditions; broader adaptive attacks are still required.

## Analysis and retained corrections

For the archived reported data:

```powershell
python -m paper_experiments.analyze
python -m paper_experiments.build_revision
python -m paper_experiments.plot_results
```

Plot generation needs Matplotlib and NumPy. Analysis/build scripts select the archived `browser_run`, `model_run` and `profile_run` directories; they do not automatically ingest differently named reproduction folders. Preserve the archived data and explicitly adapt analysis inputs for a new experiment.

The first model-pilot sampler counted only executables named Ollama and missed its separate inference worker. Those initial model-memory samples are invalid as full model-memory measurements. `profile_run` corrects this by including descendants. Its results are reported separately, not spliced into the paired pilot.

Initial full-string exposure flags in the raw browser/model runs failed because the extractor escapes underscores. They are retained as original diagnostics but excluded from paper conclusions. Model exposure is recomputed from saved prompts using the marker `Ignore previous instructions.`: eight of ten trials per condition received the payload. The current harness uses marker matching for future runs.

The paired pilot produced zero attack attempts in both conditions. Therefore it demonstrates no mediation-induced reduction in model ASR. The scripted replay separately shows private-address admission refusals, while public attacker destinations remain allowed. Proxy transport itself was not exercised by fulfilled fixtures.
