# Benchmark adapter readiness

Adapters are implemented under `benchmarks/`. Use `BENCHMARK_SETUP.md` for installation, manifests and commands.

| Suite | Implemented path | Validation boundary |
| --- | --- | --- |
| WebArena | Official registered task setup/validate/teardown through a separate worker; same browser controlled by Agentra | Local lifecycle/transport test; real sites and official task runs still needed |
| WorkArena | Registered WorkArena task lifecycle through the same worker protocol | Local lifecycle/transport test; configured ServiceNow test instance still needed |
| Original Mind2Web | Offline JSON loader, label-separated observations, Qwen predictions, per-step records, micro/macro metrics | Synthetic data tests; official dataset still needed; no live browser execution or ranked-candidate pipeline |

The live adapters call official task interfaces directly, not BrowserGym's full environment wrapper. Output records this distinction. Browser ownership, semantic references, dispatcher, target freshness checks and receipts remain Agentra's. Worker setup/validation is trusted benchmark code with separate dependencies. The browser uses an exact-origin, IP-pinned benchmark proxy; ordinary sessions retain their public-only policy. The benchmark CLI is not exposed as a production API feature.

Runs explicitly opt into `benchmark-preauthorized`: supported actions are approved only inside configured disposable sites. This differs from the application's human-reviewed mode and must be reported. Do not use personal/production accounts. Model completion and evaluator reward are recorded separately. Setup/evaluator errors have null reward, not a fabricated zero or success. Attempted tasks remain in results.

Pending external validation: real environment setup, authentication, actual evaluator outcomes, GPU trials, matched baselines and statistical/adversarial studies. Supported action limits still apply: no arbitrary code, uploads, coordinate clicks or unrestricted keyboard actions. A working adapter does not imply every benchmark task is solvable.
