# Manuscript supporting artifacts

These files accompany `../finall_paper.md`. Keep this directory alongside the manuscript so its relative image links work.

- `generate_figures.py`: editable diagram definitions and Matplotlib plots. Rebuild with `python paper_assets/generate_figures.py` from the workspace, using an interpreter with Matplotlib installed. The generation environment version is recorded in `figure_environment.txt`.
- Fifteen SVG files: eleven architecture/protocol diagrams and four descriptive historical plots. SVGs are vector originals; PNG plots and `figure_review.png` support visual review.
- `historical_measurements.csv`: three single observations transcribed from `VALIDATION.md`; not new benchmark results. RSS is in bytes, CPU is accumulated seconds, and tokens use the fixture's cl100k counting convention.
- `audit_artifact.py`: regenerate the static source/test/route/metric inventory, dependency versions and selected source hashes. Run with the project virtual environment to capture its installed versions.
- `artifact_audit.json`: audit output. Test expansion is computed from the current literal parameterizations, not a general pytest collection engine. Chromium case count is a separately documented manual call-path audit.
- `validation_pytest.txt`, `validation_mypy.txt`: actual validation output retained for the 24 November 2026 manuscript revision. The suite passed 53 cases in 38.25 seconds with one upstream deprecation warning; mypy passed 15 files.

No comparative agent benchmark, controlled ablation, prompt-injection success-rate dataset, latency distribution or GPU utilization trace is present. The manuscript labels those studies as not run rather than treating missing values as zeros.

The diagrams describe implemented structure with explicit limitations; they are not formal proofs. The original paper and application source were not rewritten by this documentation task. No repository publication or archival DOI is implied.
