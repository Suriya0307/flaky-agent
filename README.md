# FlakyTest X-Ray Agent (MVP)

Detect flaky tests from JUnit XML, track history in SQLite, score flakiness risk, and (optionally) post an annotated PR comment in GitHub. Includes a minimal VS Code extension UI (sidebar + chat) that shells out to the Python CLI.

## What you get

- **CI mode (GitHub Actions)**: runs pytest, parses `junit.xml`, updates SQLite, comments on PR with a Flaky Test Report (optional fail threshold)
- **CLI mode**: analyze a JUnit XML locally and print a report
- **AI mode (optional)**: explain likely root causes + suggested fixes (requires `HUGGINGFACE_API_KEY` or `HF_TOKEN`)
- **GitHub PR comment mode (optional)**: post the report to a PR comment (requires `GITHUB_TOKEN`, `GITHUB_REPOSITORY`, `PR_NUMBER` or `GITHUB_REF`)
- **VS Code extension (optional)**: view flaky tests + ask “why flaky?” questions

## Quick start (local)

### 1) Create a virtualenv + install deps

```bash
cd flakytest-xray-agent
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 2) Run tests and generate JUnit XML (example)

If you already have a project with pytest, generate a report like:

```bash
pytest -q --junitxml junit.xml
```

### 3) Analyze with the agent

```bash
python -m flakytest_xray.main --junit junit.xml --db .flakytest_xray.sqlite --report-json .flaky_report.json
```

To post a PR comment (optional):

```bash
set GITHUB_TOKEN=...
set GITHUB_REPOSITORY=owner/repo
set PR_NUMBER=123
python -m flakytest_xray.main --junit junit.xml --db .flakytest_xray.sqlite --report-json .flaky_report.json --github
```

To include AI explanations (optional, via Hugging Face Inference Router):

```bash
set HUGGINGFACE_API_KEY=...
python -m flakytest_xray.main --junit junit.xml --db .flakytest_xray.sqlite --report-json .flaky_report.json --ai --top 10
```

Optional: pick a model (default `HF_MODEL` or `Qwen/Qwen2.5-7B-Instruct`):

```bash
python -m flakytest_xray.main --junit junit.xml --db .flakytest_xray.sqlite --report-json .flaky_report.json --ai --hf-model "Qwen/Qwen2.5-7B-Instruct" --ai-top 5
```

Your Hugging Face token needs **Inference Providers** permission (see [HF token settings](https://huggingface.co/settings/tokens)).

## Quick start (CI / GitHub Actions)

1. Copy the workflow from `.github/workflows/flakytest-xray.yml` into your repo.
2. Add repo secrets:
   - **HUGGINGFACE_API_KEY** (optional, for AI explanations)
3. The workflow uses the built-in `GITHUB_TOKEN` to comment on PRs.

## VS Code extension (optional)

The extension lives in `vscode-extension/`.

### Run it in Extension Development Host

```bash
cd vscode-extension
npm install
npm run compile
```

Then press **F5** in VS Code from the extension folder.

The extension runs the Python CLI locally. Configure:
- `FlakyTest X-Ray: Python Path`
- `FlakyTest X-Ray: Workspace DB Path`

## Outputs

- **SQLite DB**: stores historical test runs (default `.flakytest_xray.sqlite`)
- **JSON report**: the CLI can write a report file for the extension to read (`--report-json`)

## Notes / Constraints

- This MVP scores flakiness from historical pass/fail mix and runtime variability; it doesn’t require stack traces, but uses them when present.
- **Auto-fix** is intentionally conservative. It will only print patch suggestions unless you run locally with `--apply-fix` and `--yes`.

