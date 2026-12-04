# Repeated task profiling

Run on the same laptop as Ollama for meaningful hardware samples. Start Agentra and Ollama first. The script uses the local `.env` credentials, or `AGENTRA_PROFILE_TOKEN` and `AGENTRA_APPROVER_TOKEN`. It does not log them. It deliberately runs research-only tasks and never automatically approves clicks or form edits.

From the workspace in PowerShell:

```powershell
python -m pip install -e ".[dev]"
python -m scripts.profile_tasks --runs 10 --output profile-example
```

For the original research task:

```powershell
python -m scripts.profile_tasks --runs 10 --output profile-gold --prompt "Find today's gold rate in Hyderabad. Report the source date, INR per gram, and 22K and 24K rates with exact source quotes."
```

The output directory must be new. `report.json` contains all attempted runs, completion flags, timing samples, p50/p95 summaries and installed Ollama model digests. `hardware-N.jsonl` contains sampled CPU/RAM use, NVIDIA device memory/utilization when available, and Ollama loaded-model information. Missing NVIDIA tooling is recorded, not replaced with zero GPU usage. Keep the same model, task, context settings and background load across comparisons.

Task API `metrics` contains:

- `elapsed_seconds`: server task wall time, finalized when the task exits.
- `model_seconds`: wall time spent waiting for Ollama, including failed calls.
- `tool_seconds`: tool handling, browser work, extraction and validation, excluding approval waits.
- `approval_seconds`: time waiting for per-action human decisions.
- `model_calls`: Ollama's load, prompt-evaluation and generation durations (nanoseconds), and token counts, when reported.
- `model`: model identifier returned by Ollama. Match this to the saved installed-model digest; mutable tags alone are insufficient for reproducibility.

Generation tokens/second is `eval_count / (eval_duration / 1e9)` when duration is positive. Model load time is not the entire first-request overhead. The script does not forcibly unload models, so the first run is not guaranteed to be cold. Ollama's internal durations and server wall timings overlap; do not add them together. Tool time is not a pure browser-execution measurement. System hardware samples include other applications, and GPU samples are device-wide, not exclusive to Agentra. Fixed external websites can also change between runs.

Both failed and successful attempts are retained. Successful-task latency is summarized separately to avoid disguising failures as fast performance. Completion is still the model's assessment with checked quotations, not a benchmark evaluator's success score. Run the supplied unit/integration tests for instrumentation correctness; actual GPU measurements must be collected on the GPU laptop.
