# Reproducibility check: fresh clone

A new clone of the GitHub branch, running only the documented commands (README → Quick start and Reproduce the ML pipeline,
`docs/HOW_TO_RUN.md`), with no files copied from the working repository.

| | |
| --- | --- |
| Date | 1 December 2026 |
| Source | `git clone --branch cp3-keras-baseline https://github.com/JeanGabrieldeMontigny/dti_6302_pii_redaction.git` (commit `95a3ec7`) |
| Machine | Mac mini (Apple M6), macOS, Python 3.12 via uv, Node.js 22 |

| Step | Command | Result | Time |
| --- | --- | --- | ---: |
| Environment | `make setup` | 210 packages installed from `uv.lock` | 1 s |
| Lint | `make lint` | passed | <1 s |
| Fast tests | `make test-fast` | 165 passed | 46 s |
| Web dependencies | `make web-setup` | `npm ci` from `web/package-lock.json` | 1 s |
| Data | `make data` | downloaded from Hugging Face at the pinned revision, validated, preprocessed: **`data_version` 658e29cded93**, identical to the committed evidence | 25 s |
| Train E1 | `make train CONFIG=configs/experiments/e1_small_cnn_subset.yaml` | recall **0.5594**, char precision **0.9413**, `git_dirty=false`: identical to the committed E1 | 86 s |
| Selected model | `make fetch-model` | `e2_dilated_cnn-c248229c` downloaded from the GitHub Release, SHA-256 verified | 1 s |
| Web tests | `REQUIRE_WEB_TESTS=1 uv run pytest -m web` | 9 passed (TF.js parity with Keras and Python, browser and chat tests) | 11 s |
| Serve + browser | `make serve MODEL=e2_dilated_cnn-c248229c`, then `node web/scripts/browser_smoke.mjs` | the page loads the model, redacts and sends text-free telemetry: pass | 2 s |

**Result:** everything passed. The data version and the E1 metrics match the committed evidence
exactly.

**What the check found and fixed:**
- Report summaries recorded the MLflow store as an absolute path, which included the local user
  name. They now record it relative to the repository (`6ccc299`).
- E1's committed decode sweep predated the extended threshold grid. It was refreshed: the rows
  both versions share are identical, and the recommended setting is unchanged.

**Caveats:**
- The check ran on the machine of record, so uv's package cache, the Playwright browser and
  possibly the Hugging Face download cache were warm. Expect longer installs and downloads on a
  new machine.
- Another OS or GPU gives slightly different floating-point results (`docs/HOW_TO_RUN.md`,
  section 13).
- E2 takes about 2 hours on this CPU, so it was not retrained here. Its exact reproduction on
  this machine is shown by the clean retrain, `950d112`.
