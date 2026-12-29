#!/usr/bin/env python3
"""Ask an LLM to answer a survey question as each synthetic consumer, in free text.

Every persona gets its own fresh LLM call, so answers don't influence each other.
It uses whichever agent CLI is installed: claude (Claude Code), codex (Codex) or gemini (Gemini CLI).
In Cursor, Antigravity or anywhere else, pass --llm-cmd with any command that reads a prompt on stdin.

usage:
  simulate.py --concept concept.md --personas personas.jsonl [--question "..."]
              [--samples 2] [--model sonnet] [--workers 8] [--out responses.jsonl]
              [--retries 3] [--dry-run]
  simulate.py ... --llm-cmd 'llm -m gpt-4o'   # any command that reads a prompt on stdin
  simulate.py ... --dry-run                   # show the size of the run and the first prompt, call no model
  simulate.py ... --retries 0                 # give up on the first error, no retries

A failed call is retried up to --retries times (default 3), waiting 2, 4 and 8 seconds.

personas.jsonl: one JSON object per line, e.g.
  {"id": "p01", "age": 34, "age_band": "25-34", "gender": "female", "income": "middle", "region": "Pune, India"}
Every field except "id" is shown to the model as the consumer's profile.
"""
import argparse, contextlib, io, json, os, shlex, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

SYSTEM = "Reply briefly to any questions posed to you."  # the paper's system prompt

PROMPT = """You are taking part in a consumer research survey. Answer as this real person would,
with their budget, habits and priorities. Do not mention that you are an AI.

About you:
{profile}

The product concept you are shown:
---
{concept}
---

Question: {question}

{system} Start with one short sentence that answers the question directly, then add one or two sentences on why. Use your own words. Do not give a number or a rating."""


def default_cmd(model):
    if shutil.which("claude"):
        return ["claude", "-p"] + (["--model", model] if model else [])
    if shutil.which("codex"):
        return ["codex", "exec", "--skip-git-repo-check", "-"] + (["-m", model] if model else [])
    if shutil.which("gemini"):
        return ["gemini"] + (["-m", model] if model else [])
    sys.exit("No agent CLI found (claude, codex or gemini). Pass --llm-cmd, e.g. --llm-cmd 'llm -m gpt-4o'")


def resolve_cmd(llm_cmd, model):
    """Build the model command and check it can be found before any call is made.
    interview.py uses this too, so both scripts give the same message."""
    cmd = shlex.split(llm_cmd) if llm_cmd else default_cmd(model)
    if not cmd:
        sys.exit("The model command is empty. Pass a command with --llm-cmd, e.g. --llm-cmd 'llm -m gpt-4o'")
    if not shutil.which(cmd[0]):
        sys.exit(f"Model command not found: {cmd[0]}. Check the spelling, or install the tool it names.")
    return cmd


def ask(cmd, prompt, retries=3):
    """Run the model command. A failed call is retried up to `retries` times,
    waiting 2, 4, 8 ... seconds. With retries=0 it gives up on the first error."""
    for attempt in range(retries + 1):
        try:
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=300)
            if r.returncode:
                raise RuntimeError(r.stderr.strip()[:300])
            return r.stdout.strip()
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            if attempt == retries:
                tries = attempt + 1
                raise RuntimeError(f"{e} (gave up after {tries} attempt{'s' if tries > 1 else ''})") from e
            wait = 2 ** (attempt + 1)
            print(f"  call failed: {e}; retry {attempt + 1} of {retries} in {wait}s", file=sys.stderr)
            time.sleep(wait)


def main():
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--concept", required=True, help="text or markdown file describing the product")
    ap.add_argument("--personas", required=True)
    ap.add_argument("--question", default="How likely are you to purchase the product?")
    ap.add_argument("--samples", type=int, default=2, help="answers per persona (the paper used 2)")
    ap.add_argument("--model", help="model name passed to the detected CLI, e.g. sonnet or haiku for claude")
    ap.add_argument("--llm-cmd", help="any command that reads the prompt on stdin, instead of the detected CLI")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default="responses.jsonl")
    ap.add_argument("--retries", type=int, default=3,
                    help="how many times to retry a failed call, waiting 2, 4 and 8 seconds (default 3, 0 turns retries off)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the number of personas, answers per persona, total model calls and the first prompt, then exit without calling any model")
    a = ap.parse_args()
    a.retries = max(a.retries, 0)
    if a.samples < 1:
        ap.error("--samples must be at least 1")
    if a.workers < 1:
        ap.error("--workers must be at least 1")

    concept = open(a.concept).read().strip()
    personas = [json.loads(l) for l in open(a.personas) if l.strip()]
    jobs = []
    for i, p in enumerate(personas):
        p.setdefault("id", f"p{i + 1:03d}")
        profile = "\n".join(f"- {k.replace('_', ' ')}: {v}" for k, v in p.items() if k != "id")
        prompt = PROMPT.format(profile=profile, concept=concept, question=a.question, system=SYSTEM)
        jobs += [(p, s, prompt) for s in range(a.samples)]

    if a.dry_run:
        print(f"Personas: {len(personas)}")
        print(f"Answers per persona: {a.samples}")
        print(f"Total model calls: {len(jobs)}")
        if jobs:
            print("\nFirst prompt:")
            print("-" * 60)
            print(jobs[0][2])
            print("-" * 60)
        print("Dry run: no model was called and no file was written.")
        return

    cmd = resolve_cmd(a.llm_cmd, a.model)

    def run(job):
        p, s, prompt = job
        try:
            return {**p, "sample": s, "question": a.question, "response": ask(cmd, prompt, a.retries)}
        except Exception as e:
            print(f"  {p['id']} sample {s} failed: {e}", file=sys.stderr)
            return None

    done = 0
    with open(a.out, "w") as f, ThreadPoolExecutor(a.workers) as pool:
        for row in pool.map(run, jobs):
            if row:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                done += 1
    print(f"{done}/{len(jobs)} answers saved to {a.out}")
    if done == 0:
        sys.exit(1)



def selftest() -> None:
    def run_main(argv):
        old_argv = sys.argv
        sys.argv = ["simulate.py"] + argv
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                main()
        finally:
            sys.argv = old_argv

    def expect_error(argv):
        try:
            run_main(argv)
        except SystemExit as e:
            assert e.code == 2, (argv, e.code)
        else:
            raise AssertionError(f"{argv} should have stopped with an error")

    # A model command that cannot be found stops with one clear message.
    try:
        resolve_cmd("no-such-model-tool", None)
    except SystemExit as e:
        assert "no-such-model-tool" in str(e.code), e.code
    else:
        raise AssertionError("a missing model command should have stopped with an error")
    assert resolve_cmd(shlex.quote(sys.executable), None) == [sys.executable]

    with tempfile.TemporaryDirectory() as tmp:
        old_cwd = os.getcwd()
        os.chdir(tmp)
        try:
            # Below-one counts stop before any output file is touched.
            expect_error(["--concept", "c.md", "--personas", "p.jsonl", "--samples", "0"])
            expect_error(["--concept", "c.md", "--personas", "p.jsonl", "--workers", "0", "--out", "test.jsonl"])
            expect_error(["--concept", "c.md", "--personas", "p.jsonl", "--workers", "0", "--dry-run"])
            assert not os.path.exists("test.jsonl")
            with open("test.jsonl", "w") as f:
                f.write("keep me\n")
            expect_error(["--concept", "c.md", "--personas", "p.jsonl", "--workers", "0", "--out", "test.jsonl"])
            with open("test.jsonl") as f:
                assert f.read() == "keep me\n"
            # A command that always fails saves nothing and exits non-zero.
            with open("concept.md", "w") as f:
                f.write("A bottle.\n")
            with open("personas.jsonl", "w") as f:
                f.write('{"id": "p01"}\n')
            try:
                run_main(["--concept", "concept.md", "--personas", "personas.jsonl",
                          "--samples", "1", "--retries", "0", "--out", "out.jsonl",
                          "--llm-cmd", f"{shlex.quote(sys.executable)} -c 'raise SystemExit(1)'"])
            except SystemExit as e:
                assert e.code == 1, e.code
            else:
                raise AssertionError("a run that saves no answers should exit non-zero")
        finally:
            os.chdir(old_cwd)
    print("selftest ok")


if __name__ == "__main__":
    main()