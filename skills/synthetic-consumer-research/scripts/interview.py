#!/usr/bin/env python3
"""Turn the strongest objections from a scored run into questions for real customer interviews.

Optional add-on after ssr.py. It reads results/scored.jsonl, takes the most negative answers,
and asks the same agent CLI as simulate.py to write open interview questions that test them.

usage:
  interview.py results [--answers 15] [--questions 6] [--model sonnet] [--llm-cmd '...']
  interview.py --selftest   (runs pick_answers on made-up rows; no model is called)
Writes results/interview-questions.md.
"""
import argparse, json, os, shlex, sys
from simulate import ask, default_cmd

PROMPT = """Below are the most negative answers from a simulated consumer survey about a product concept.
They are from AI personas, not real people, so treat them as guesses to check.

Write {n} open questions a founder can ask real customers in an interview to find out whether these
objections are real. Rules: one objection per question, ask about past behaviour and real situations,
never ask "would you buy", no leading questions, plain words. After each question, add in brackets the
objection it tests. Return only the numbered list.

Answers:
{answers}"""


def pick_answers(rows, k):
    rows = sorted(rows, key=lambda r: r["expected_rating"])
    seen, out = set(), []
    for i, r in enumerate(rows):  # skip repeated answers from the same persona
        if len(out) >= k:
            break
        # Rows without an id come from real survey answers, not from a persona
        # that answered twice, so each of them is its own row.
        key = r["id"] if r.get("id") is not None else ("row", i)
        if key not in seen:
            seen.add(key)
            out.append(r["response"])
    return out


def selftest():
    # the same persona twice: one answer is enough
    rows = [
        {"id": "p2", "response": "Looks good.", "expected_rating": 4.0},
        {"id": "p1", "response": "Too pricey.", "expected_rating": 2.0},
        {"id": "p1", "response": "Too pricey, again.", "expected_rating": 2.0},
    ]
    assert pick_answers(rows, 5) == ["Too pricey.", "Looks good."], pick_answers(rows, 5)
    assert pick_answers(rows, 1) == ["Too pricey."]
    assert pick_answers(rows, 0) == []
    # rows without an id are real survey answers, not one repeated persona
    real = [
        {"response": "I would buy it.", "expected_rating": 4.5},
        {"response": "Not for me.", "expected_rating": 1.5},
        {"response": "Maybe later.", "expected_rating": 3.0},
    ]
    assert pick_answers(real, 2) == ["Not for me.", "Maybe later."], pick_answers(real, 2)
    assert pick_answers(real, 10) == ["Not for me.", "Maybe later.", "I would buy it."]
    assert pick_answers([], 3) == []
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", nargs="?", help="the folder ssr.py wrote, with scored.jsonl")
    ap.add_argument("--selftest", action="store_true", help="run the checks on made-up rows and exit")
    ap.add_argument("--answers", type=int, default=15, help="how many negative answers to read")
    ap.add_argument("--questions", type=int, default=6)
    ap.add_argument("--model")
    ap.add_argument("--llm-cmd")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.results:
        ap.error("give the folder ssr.py wrote, or use --selftest")
    scored = os.path.join(a.results, "scored.jsonl")
    if not os.path.isfile(scored):
        print(f"No scored.jsonl found in {a.results}. Run ssr.py first to score the survey.", file=sys.stderr)
        return 1
    with open(scored) as f:
        rows = [json.loads(l) for l in f if l.strip()]
    if not rows:
        print(f"scored.jsonl in {a.results} is empty. Run ssr.py first to score the survey.", file=sys.stderr)
        return 1
    answers = pick_answers(rows, a.answers)
    cmd = shlex.split(a.llm_cmd) if a.llm_cmd else default_cmd(a.model)
    text = ask(cmd, PROMPT.format(n=a.questions, answers="\n".join(f"- {x}" for x in answers)))
    out = os.path.join(a.results, "interview-questions.md")
    open(out, "w").write("# Questions for real customer interviews\n\n"
                         "Built from the most negative simulated answers. Use them to check the objections with real people.\n\n"
                         + text + "\n")
    print(text + f"\n\nSaved to {out}")


if __name__ == "__main__":
    sys.exit(main())
