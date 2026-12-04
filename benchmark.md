# Test Agentra with WebArena, WorkArena or Mind2Web

Use this guide from **Windows PowerShell**, in the Agentra source folder containing `pyproject.toml` and `benchmarks/`. The benchmark runner starts on the host. You can leave the Agentra Docker UI closed. Run one task first so you can verify model identity, site access and scoring before committing the GPU to a batch.

| What do you want to measure? | Choose | What you need to supply |
| --- | --- | --- |
| Can Agentra complete a task across realistic websites? | WebArena | Seeded WebArena sites, their URLs and a way to restore their initial state |
| Can Agentra complete a workplace workflow such as creating an incident? | WorkArena | A dedicated ServiceNow test instance configured for WorkArena and its test credentials |
| Can Qwen select the next element and action from a recorded page? | Original Mind2Web | An extracted JSON dataset split and one or more annotation IDs |

## 1. Prepare the tester machine

Use an existing Agentra environment if available. For a fresh checkout, install Python 3.12, start Ollama with your chosen Qwen model installed, and run:

```powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -e ".[dev]"
(Invoke-RestMethod 'http://127.0.0.1:11434/api/tags').models | Select-Object name, digest | Format-List
```

For **WebArena or WorkArena**, also run:

```powershell
& $python -m playwright install chromium
py -3.12 -m venv .venv-benchmark
.\.venv-benchmark\Scripts\python.exe -m pip install -r benchmarks/requirements-worker.txt
.\.venv-benchmark\Scripts\python.exe -m pip check
```

Agentra uses Playwright 1.58.0 to control Chromium. The evaluator worker uses 1.44.0 to observe that same browser. Keep the two Python environments separate. Mind2Web uses the main environment and Ollama only.

## 2. Make a local configuration

Choose **one** suite name in the first line. Run the following once per new configuration, then edit the copy. Keep this PowerShell window open for the remaining commands.

```powershell
$suite = 'webarena'  # or 'workarena' or 'mind2web'
$python = '.\.venv\Scripts\python.exe'
New-Item -ItemType Directory -Force benchmark-runs/config | Out-Null
$config = "benchmark-runs/config/$suite.json"
if (!(Test-Path $config)) { Copy-Item "benchmarks/examples/$suite.json" $config }
notepad $config
```

Set `model` and `model_digest` to the exact name and full 64-character digest printed by Ollama. Set `ollama_url` to the service used for that lookup. Keep credentials out of the JSON. Complete the matching subsection below before running the check.

### WebArena — live website tasks

1. Install and seed the official sites. Verify that a test account can reach them from the machine running the adapter. [WebArena setup](https://github.com/web-arena-x/webarena)
2. Set all seven site URLs in this PowerShell session. The following prompts use your actual installation addresses:

   ```powershell
   foreach ($site in 'SHOPPING','SHOPPING_ADMIN','REDDIT','GITLAB','WIKIPEDIA','MAP','HOMEPAGE') {
       Set-Item -Path "Env:WA_$site" -Value (Read-Host "URL for $site")
   }
   ```

3. In `destinations`, map each site's origin (scheme, hostname and port) to its actual IP addresses. For example, a site hosted at `http://192.168.1.50:7770` would have the entry `"http://192.168.1.50:7770": ["192.168.1.50"]`. Replace the example site in the template. Include resources required by your benchmark installation.
4. Start with `task_ids: ["browsergym/webarena.0"]`, `seeds: [0]` and `reset_mode: "manual-fresh-instance"`. Restore the seeded state before the run. This mode accepts exactly one task and seed per invocation.
5. For a batch, use `official-full-reset` only with the disposable benchmark installation. Set `WA_FULL_RESET` to its official reset service. The runner requests a reset before **each episode**. Some tasks also require a separately configured evaluator model.

### WorkArena — live ServiceNow workflows

1. Prepare a dedicated instance using the pinned WorkArena package's setup procedure. Task setup and teardown can create or delete test users and records. [WorkArena setup](https://github.com/ServiceNow/WorkArena)
2. Set credentials locally in the launching shell. The password prompt hides typed characters:

   ```powershell
   $env:SNOW_INSTANCE_URL = Read-Host 'Dedicated test instance URL'
   $credential = Get-Credential -Message 'WorkArena test account'
   $env:SNOW_INSTANCE_UNAME = $credential.UserName
   $env:SNOW_INSTANCE_PWD = $credential.GetNetworkCredential().Password
   ```

3. Replace the example `destinations` entry with the HTTPS origin of that instance and its verified IP addresses. Keep the hostname in the origin for TLS. Start with `browsergym/workarena.servicenow.create-incident` and seed `0`.

For both live suites, the example sets `approval_mode` to `benchmark-preauthorized`. Supported clicks and form edits run without waiting for a person on the configured test sites. Record that policy, the step limit and whether screenshots were enabled when reporting results.

### Mind2Web — offline action prediction

1. Extract an original Mind2Web split such as `test_task` into `benchmark-data/test_task`. Point `dataset` at the directory **directly containing** the JSON arrays. [Mind2Web dataset instructions](https://github.com/OSU-NLP-Group/Mind2Web)
2. To find a real annotation ID in the first split file:

   ```powershell
   $part = Get-ChildItem benchmark-data/test_task -Filter *.json -File | Sort-Object Name | Select-Object -First 1
   (Get-Content -Raw -LiteralPath $part.FullName | ConvertFrom-Json) | Select-Object -First 3 annotation_id,confirmed_task
   ```

3. Put a chosen ID in `task_ids`. Keep `max_chars` fixed across comparisons. Each step gives Qwen the task, cleaned HTML and preceding recorded operations. It predicts the element ID, operation and value. This measures offline prediction under that input protocol. It does not measure live browser task completion or reproduce the official ranked-candidate leaderboard.

## 3. Check, run and locate the output

Use the same commands for any of the three suites:

```powershell
& $python -m benchmarks $config --check
if ($LASTEXITCODE -ne 0) { throw 'Preflight failed. Fix the reported configuration issue first.' }
$run = "benchmark-runs/$suite-$(Get-Date -Format yyyyMMdd-HHmmss)"
& $python -m benchmarks $config --output $run
if (Test-Path "$run/results.json") {
    $report = Get-Content -Raw "$run/results.json" | ConvertFrom-Json
    if ($suite -eq 'mind2web') { $report.results[0].metrics | ConvertTo-Json -Depth 5 }
    else { $report.summary; $report.results | Select-Object task_id,seed,status,reward,evaluator_terminated,evaluator_success,error_stage,teardown_error_type }
}
```

Preflight checks the configuration and installed model identity. For live suites it also checks environment variables and worker package availability. Site login, task setup, evaluator behavior and Mind2Web annotation lookup are exercised during the actual run. Always use a fresh output directory.

## 4. Decide what the result establishes

| Observation | Interpretation and next action |
| --- | --- |
| Live record has `evaluator_terminated: true` and `reward >= 1.0` | The runner counts the episode as successful. Inspect its task ID, seed and receipts. The official task validator supplies the reward through Agentra's adapter. |
| Live record has a numeric reward below the success threshold | A score was obtained. Keep the record, including partial credit, even if Qwen claimed completion. |
| `ADAPTER_ERROR` with null reward | The episode could not be scored. Inspect `error_stage` and `error_type`; check the worker path, configured sites, login and reset state as applicable. Report it among attempts. |
| `teardown_error_type` present | Inspect the disposable site for leftover test records or users before repeating the trial. |
| Mind2Web run completes | Open `predictions.jsonl` for individual steps. In `results.json`, micro metrics weight each step equally and macro metrics weight each task equally. Check prediction errors and context truncation when explaining results. |
| Digest mismatch or destination refusal | Recheck the exact Ollama digest or the configured site's scheme, port and IP pins. Keep the chosen model and destination policy explicit. |

For a handoff, keep the edited manifest without secrets, the output folder, the hardware description and the benchmark site snapshot or dataset revision. Report live attempts, scored episodes and successes separately. Use the same tasks, seeds, reset conditions, model digest, action budget and approval policy for a comparison. A passing preflight or local fixture test alone supplies no official task score. For GPU and latency measurements, follow [PROFILING.md](PROFILING.md).
