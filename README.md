# Healthforce Selenium Scripts

Python Selenium/API automation project using the Page Object Model, `unittest`, and `requests`.

## Getting Started

### Setup

```bash
git clone https://github.com/Watson9023/Healthforce-Selenium-Scripts.git
cd Healthforce-Selenium-Scripts
pip install -r requirements.txt
```

### Running UI and API tests

The original test commands remain available:

```bash
python -m unittest discover -s tests
python tests/api_test_factorial.py
```

## AI-Assisted Failure Analysis

This project includes an optional AI-assisted failure-analysis capability layered on top of the existing automation suite. It is designed to help an engineer investigate failures rather than automatically change or self-heal the tests.

When a test fails, the analysis can use:

- UI test name, exception, traceback, screenshot, current URL, and page HTML
- API URL, method, payload, status code, response body, and assertion context

The analyser returns a structured diagnosis containing a failure category, probable root cause, suggested fix, confidence, flaky indication, evidence, and an analysis mode of `AI` or `HEURISTIC`.

### Safe fallback

AI is optional. If there is no API key/model configuration, the network call fails, or the AI response is invalid, deterministic heuristic analysis is used instead. The original test failure is never hidden by the AI layer.

### Offline demo

The demo needs no application server, browser, API key, or internet connection:

```bash
python -m ai_analysis.demo
```

It replays the documented factorial API HTTP 500 failure and a simulated Selenium timeout/locator failure, then writes:

`artifacts/ai_failure_analysis_demo_report.html`

### Analyse failures from the existing unittest suite

The existing tests are not migrated or replaced. For a run that also generates an analysis report when a test fails, use:

```bash
python -m ai_analysis.unittest_runner
```

You can also specify unittest module names:

```bash
python -m ai_analysis.unittest_runner tests.test_factorial tests.api_test_factorial
```

The report is written to:

`artifacts/ai_failure_analysis_report.html`

The command preserves the original test result and exits non-zero when the underlying test suite fails.

### Optional Claude configuration

Copy `.env.example` to `.env` or export the variables in your shell. The project deliberately does not contain a real key or hard-code a model name.

```bash
export ANTHROPIC_API_KEY="your-key"
export ANTHROPIC_MODEL="your-supported-model"
```

The current model name is intentionally supplied by configuration so the repository does not depend on a potentially outdated provider model identifier.

## Project Structure

```text
Healthforce-Selenium-Scripts/
├── ai_analysis/
│   ├── failure_analyzer.py
│   ├── report_generator.py
│   ├── unittest_runner.py
│   └── demo.py
├── base/
├── pages/
├── tests/
├── test_cases/
├── documentation/
├── artifacts/
├── bug_report.txt
├── test_coverage_summary.md
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Existing Documentation

See `/test_cases`, `/documentation`, `/bug_report.txt`, and `/test_coverage_summary.md` for the original automation artefacts.

## Scope

This is an AI-assisted automation failure-analysis capability. It is not presented as an autonomous testing platform, self-healing locator engine, or production deployment.
