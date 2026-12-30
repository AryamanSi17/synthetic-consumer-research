# Contributing

Thanks for wanting to help. This project is small on purpose, and these rules keep it that way.

## Before you start

1. **Star the repo first. This is mandatory.** Issues are only assigned to people who have starred the repo, and a pull request is only merged once its author has starred it. Stars help other people find the project.
2. **Pick an issue and ask for it.** Comment on the issue to say you want it, and wait until it is assigned to you. If someone already asked, pick another one. Issues marked `good first issue` are a good place to begin.
3. **One issue per pull request.** Keep each pull request to one change. Write `Closes #N` in the description.

## Rules for code

- **Python standard library only.** No pip packages in the scripts. The one exception is the optional local embedding model in `ssr.py`, which is already handled there.
- **Keep it small.** Change only what the issue needs. No reformatting of untouched code and no new frameworks.
- **Work in any agent or a plain terminal.** The scripts must keep running without Claude Code, Codex or any other agent installed.
- **Never call a model in a test.** Tests must run offline, with no API key and no model download.
- **Run the self-tests before you open the pull request:**

  ```
  cd skills/synthetic-consumer-research/scripts
  python3 ssr.py --selftest
  python3 compare.py --selftest
  ```

  Run the unit tests from the repo root with `python3 -m unittest discover -s tests` (or one file, for example `python3 -m unittest tests.test_interview`).

  If you add logic, add a check for it to the matching `selftest()`.

## Rules for data and text

- **Example personas** are JSON lines with `id`, `age`, `age_band`, `gender`, `income`, `region` and `occupation`. Use real places and a realistic mix of people. Leave out product-specific fields unless the issue asks for them.
- **Reference sentences** (in `anchors/`) come in six sets of five sentences, from 1 (most negative) to 5 (most positive). Write natural sentences a real person would say.
- **Write in plain, simple English** in code comments, docs and output messages. No hype words.
- **Never invent numbers or results.** If you report how something performed, say how you ran it so anyone can repeat it.

## Pull request checklist

- [ ] I starred the repo.
- [ ] The issue was assigned to me.
- [ ] The pull request covers one issue and says `Closes #N`.
- [ ] Standard library only.
- [ ] The self-tests pass.
- [ ] I described what I changed and how I tested it.

## Licence

By contributing, you agree that your work is shared under this project's [licence](LICENSE).
