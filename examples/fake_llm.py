#!/usr/bin/env python3
"""A fake model for demos and tests. It does not call any model.

It reads a prompt on stdin and prints a short answer made from fixed sentences.
The persona text in the prompt seeds the random choice, so the same persona
always gets the same answer. The answers are random, so they say nothing
about real customers. Use it only to try the scripts without an account.

  python3 fake_llm.py < prompt.txt
  simulate.py ... --llm-cmd "python3 ../../../examples/fake_llm.py"
"""
import random
import sys

# (first sentence, reason) pairs: some positive, some unsure, some negative.
ANSWERS = [
    ("Yes, I would probably buy it.", "It fits how I already drink coffee, and the price feels fair to me."),
    ("Yes, I think I would try one.", "It sounds easy to use, and I like that it saves me a trip to the cafe."),
    ("Maybe, I would need to see it first.", "The idea is good, but I want to read some reviews before I spend the money."),
    ("Maybe, it depends on the price.", "If it costs a bit less than I expect, I would give it a go."),
    ("Probably not.", "I already have a way to make coffee at home, and I do not want another gadget."),
    ("No, I would not buy it.", "It is not something I need right now, and I would rather keep the money."),
]


def persona_text(prompt):
    """Return the text between 'About you:' and the product concept."""
    start = prompt.find("About you:")
    end = prompt.find("The product concept", start + 1)
    if start == -1:
        return prompt  # no persona found: seed with the whole prompt
    return prompt[start:end if end != -1 else len(prompt)]


def main():
    prompt = sys.stdin.read()
    rng = random.Random(persona_text(prompt).strip())
    first, why = rng.choice(ANSWERS)
    print(f"{first} {why}")


if __name__ == "__main__":
    main()
