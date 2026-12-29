# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- A line in `CONTRIBUTING.md` asking contributors to add a short entry under "Unreleased". (#60)

## [1.0.0] - 2026-11-21

### Added
- `SKILL.md` that works in Claude Code, Codex, Cursor, Google Antigravity and Gemini CLI.
- `simulate.py` to ask each persona the survey question in a separate LLM call. It detects `claude`, `codex` or `gemini`, or takes any command with `--llm-cmd`.
- `ssr.py` for Semantic Similarity Rating (arXiv 2510.08338), using the Python standard library only. It works with OpenAI `text-embedding-3-small` or a free local embedding model.
- Six reference sentence sets for purchase intent and six for agree/disagree questions.
- `--human` option in `ssr.py` to compare against real survey counts with KS similarity.
- Worked example: a $29 cold brew bottle tested on 8 personas.

### Changed
- India and UK example persona files. (#4, #5)
- `--dry-run` in `simulate.py` to show the size of a run before it starts. (#9, #15)
- `scored.csv` export next to the other `ssr.py` outputs, for Excel or Google Sheets. (#8, #24)
- `--retries` option in `simulate.py` to retry failed model calls (default 3). (#11, #30)
- `examples/fake_llm.py` for offline demos and tests with no real model. (#18, #31)

### Fixed
- `simulate.py` stops early with a clear message when `--samples` or `--workers` is below 1. (#33, #40)
- `interview.py` prints a clear message when `scored.jsonl` is missing or empty. (#47, #48)
- `simulate.py` and `interview.py` print a clear message when the model command cannot be found. (#34, #49)
