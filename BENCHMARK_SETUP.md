# Running the benchmark adapters

## Included adapters

WebArena and WorkArena use official registered task setup, validation and teardown in a separate Python worker. It attaches over loopback CDP to the same Chromium context Agentra owns. Agentra executes model actions through its dispatcher with benchmark-only scoped preauthorization. Original Mind2Web uses offline JSON action prediction with label-separated input and micro/macro scoring. Local contract tests are not real benchmark scores.

## Installation

Run from the extracted workspace with Ollama running. Keep the application and worker environments separate:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m playwright install chromium
py -3.12 -m venv .venv-benchmark
.\.venv-benchmark\Scripts\python.exe -m pip install -r benchmarks/requirements-worker.txt
```

Skip recreating environments that already exist. Agentra uses Playwright 1.58.0; the pinned benchmark packages use 1.44.0. Do not install worker dependencies into the application environment. The worker attaches to Agentra's browser and does not need its own Chromium binary for adapter execution; official environment setup utilities may need it separately.

This is a host-side CLI, separate from the Docker web service and live UI. No datasets, site containers, account credentials or model weights are bundled.

## Manifest configuration

Copy a JSON file from `benchmarks/examples/` to a local configuration file. Examples contain placeholder sites and cannot run unchanged. Set the installed model name and full digest from Ollama `/api/tags`; a mismatch stops execution. The example digest identifies the author's model, not necessarily yours. Set `worker_python` (use `.venv-benchmark/bin/python` on Linux), task IDs, seeds and step limit. Screenshots require explicit opt-in.

`destinations` maps full origins to permitted numeric IPs, for example `"http://192.168.1.50:7770": ["192.168.1.50"]`. Include every required benchmark site/resource origin with its scheme and port. HTTPS hostnames need current IP pins while retaining the hostname for TLS. No wildcards or automatic private-network discovery. Names must also resolve for the benchmark's trusted setup/API code. Review changed pins; do not add unrelated destinations to bypass a blocked request.

## WebArena

Install and seed sites using [WebArena's instructions](https://github.com/web-arena-x/webarena). Set `WA_SHOPPING`, `WA_SHOPPING_ADMIN`, `WA_REDDIT`, `WA_GITLAB`, `WA_WIKIPEDIA`, `WA_MAP` and `WA_HOMEPAGE` in the launching shell. Each URL must be included in the manifest policy.

For `reset_mode: "manual-fresh-instance"`, restore a fresh site snapshot before every run. This permits only one task/seed per invocation. For batches, `reset_mode: "official-full-reset"` requires `WA_FULL_RESET` pointing to the official reset service; selecting it explicitly authorizes resetting those disposable sites before each episode. Never point it at production.

```powershell
.\.venv\Scripts\python.exe -m benchmarks benchmarks/examples/webarena.json --check
.\.venv\Scripts\python.exe -m benchmarks benchmarks/examples/webarena.json --output benchmark-runs/webarena-001
```

Some official evaluators need a separate language-model judge. Configure it according to the benchmark documentation; local Qwen action inference does not automatically supply that judge.

## WorkArena

Provision a dedicated instance using [WorkArena's instructions](https://github.com/ServiceNow/WorkArena). Set `SNOW_INSTANCE_URL`, `SNOW_INSTANCE_UNAME` and `SNOW_INSTANCE_PWD` in the launching shell. Keep passwords out of manifests/version control. Explicit settings prevent silently selecting a shared instance. Complete the pinned package's instance setup first.

```powershell
.\.venv\Scripts\python.exe -m benchmarks benchmarks/examples/workarena.json --check
.\.venv\Scripts\python.exe -m benchmarks benchmarks/examples/workarena.json --output benchmark-runs/workarena-001
```

Task teardown runs while the worker remains responsive. A worker timeout kills it and records a teardown error; inspect/clean the instance before retrying. Official setup/teardown may create/delete test users and records.

## Original Mind2Web

Download the original JSON splits using [Mind2Web's instructions](https://github.com/OSU-NLP-Group/Mind2Web). Keep them in an ignored directory such as `benchmark-data/test_task`. Set `dataset` to the directory containing JSON arrays and select explicit annotation IDs in `task_ids`.

```powershell
.\.venv\Scripts\python.exe -m benchmarks benchmarks/examples/mind2web.json --check
.\.venv\Scripts\python.exe -m benchmarks benchmarks/examples/mind2web.json --output benchmark-runs/mind2web-001
```

The model sees cleaned HTML, the task and preceding ground-truth operations. It does not see current/future operations or candidate labels. HTML is text and is never executed. Predictions contain `backend_node_id`, `op` and `value`. All selected steps, including invalid predictions and empty positive sets, count in metrics. Missing/duplicate tasks fail explicitly; file hashes and context truncation flags are saved.

This is offline teacher-forced prediction, not Online-Mind2Web or live mediation. Token-set F1 and per-task macro aggregation follow the evaluator's metric definitions, but the input differs from its ranked-candidate/multichoice pipeline. Do not claim leaderboard equivalence. Respect dataset redistribution restrictions; data is excluded from the transfer archive.

## Outputs and limits

Output directories must be new. `results.json` contains manifest hash, model digest, versions, one live record per task/seed, reward, termination, receipts and timings. `predictions.jsonl` contains offline predictions/metrics. Results may contain benchmark text; review before sharing.

`--check` validates configuration, model identity and installed worker packages. It does not log in, create tasks or prove environment health. Live adapters use official task validators but not the full BrowserGym wrapper (`official_environment_wrapper: false`). Task viewport/timeout/locale settings are preserved; Agentra's browser hardening and action vocabulary differ from stock BrowserGym and must be reported.

The proxy constrains browser traffic, not trusted Python setup/evaluator API traffic, the host OS or compromised processes. CDP is loopback-only; use a dedicated test machine/VM. Production Agentra does not load benchmark preauthorization. Before publishing, validate a small official subset, review reset/error behavior, then freeze tasks, seeds, model/runtime versions and policies for comparisons. GPU profiling is documented in `PROFILING.md`.
