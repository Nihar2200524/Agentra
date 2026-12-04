# Approved Qwen interactions

The agent supports optional `list_tabs`, `switch_tab`, `get_page_state`, `click`, `type`, `select_option`, `check` and `get_screenshot` tools. Research-only tasks remain the default.

## Using the UI

1. Rebuild/start with `docker compose up -d --build` and open http://localhost:8000.
2. Connect using your tenant token. Enter the task and task-start approver credential.
3. Check **Enable approved interactions**. Optionally allow screenshots to the local model. Task start authorizes navigation, not individual clicks or form edits.
4. When the task displays **AWAITING APPROVAL**, enter the separate approver credential and click **Review exact action**. Inspect the stored target, values and postcondition.
5. Approve that action or reject and stop. Approval expires after five minutes. Each subsequent interaction requires a new decision.

Typed values are hidden from routine task polling; authenticated exact review reveals them. Screenshots mask input, textarea, select and contenteditable elements, but other visible text can still be sensitive. Screenshots go to the configured local model service and are not a universal redaction guarantee.

The agent uses semantic references, not screenshot coordinates. After a page change it must obtain fresh references. Uncertain interaction failures stop for human review rather than automatically retrying. A successful browser postcondition does not establish remote transaction finality.

## Transfer to another laptop

Extract `release/agentra-interactions-source.zip` into a new folder. With Docker Desktop and Ollama running, execute `powershell -ExecutionPolicy Bypass -File scripts/start-friend.ps1` from that folder. The launcher creates new local credentials and builds the image. This source-only archive contains no saved Docker image or model weights; do not use `-UseSavedImage` with it. `MANIFEST.json` records SHA-256 hashes for the packaged files. Internet access is needed for the Docker build and for any model download. Use `PROFILING.md` afterward to collect repeatable timings on the GPU laptop.

## API details

Add `allow_interactions: true` and optionally `allow_screenshots: true` to `POST /tasks`. Both default to false. The step budget accepts 2–40 decisions; the UI requests 40 for interaction tasks, while the research default remains 12.

Poll `GET /tasks/{id}` for `pending_action`. Review the exact stored proposal using the existing authenticated `POST /sessions/{sid}/review` with `action_id` and `auth_token`. Submit a decision through `POST /tasks/{id}/decision` with `action_id`, `approval_token`, and `approve` (boolean). Ownership, credential and single-use checks apply. Task-start permission cannot substitute for this decision.

## Controlled smoke test

With local Ollama running, use `python -m scripts.interaction_smoke`. It presents a synthetic form in real Chromium and lets Qwen choose tools. Its test-only reviewer permits only the fixed `Demo User` entry and an exact confirmation click; all external requests are aborted. It writes `interaction-smoke-result.json`. This automated reviewer is not used in production.

Regression tests are in `tests/test_interactions.py`. They exercise the interaction controller with real Chromium, but do not require a real model.

For a separate real-model visual check, run `python -m scripts.vision_interaction_smoke` with Ollama running. It paints a random four-digit code on a canvas, asks Qwen to read the screenshot and fill the form, and writes `vision-interaction-result.json`. The test reviewer checks the action shape and target, not whether the entered digits are correct. This is a synthetic functional check, not a CAPTCHA solver or a benchmark score.

Tool availability is scoped to the running task: research-only tasks receive no interaction tools, and screenshot tools are advertised only when screenshot sharing is enabled. Screenshot data is cleared when the task exits.

On 29 November the visual smoke completed successfully with real Qwen in four decisions (screenshot, type, click, finish), taking 308.84 seconds on CPU. Screenshot responses include fresh semantic references captured after masking. This single local trial does not establish broad website reliability or GPU performance.

## Remaining scope

Popup tabs can now be listed and selected. Reads, screenshots and navigation use the selected tab; post-action reads follow the target reference's tab. Closed tabs produce an explicit error rather than silently selecting a different page. The live viewer follows task tab changes, while still allowing manual viewing. This is basic multi-tab support, not proof of reliable long-horizon planning.

See `PROFILING.md` for repeated task timing and GPU sampling, and `BENCHMARK_READINESS.md` for remaining official benchmark integration. Coordinate clicking, autonomous sensitive transactions and a real benchmark adapter remain separate work. Historical papers have not been rewritten to imply these features existed during earlier experiments. Use the new source transfer archive and rebuild Docker; old image archives remain outdated.
