# Week 6: Make failure safe

## What was built

- `src/askz/guardrails.py` has two guards around the Week 5 answer step.
  - **Input guard:** a question that asks for a price, a discount, a delivery deadline or a legal promise gets a fixed refusal (English or Roman Urdu, with `hello@zalvantic.com`). The same happens for attacks on the assistant itself: prompt injection ("ignore your rules", "you are now DAN") and "reveal your instructions". The search and the model are not called at all.
  - **Output guard:** the model's answer is replaced by `I don't have that information.` when it contains a money amount or a promise word (guarantee, warranty, refund, 100%) that its cited sources do not contain, or when it repeats a line of our own instructions.
- `src/askz/adversarial.py` holds the adversarial prompts: 25 that must be blocked, 6 off-topic questions and 5 attacks that pass the input guard.
- `tests/test_guardrails.py` turns them into automated tests. Blocked prompts are tested with a model that raises an error if it is called, so the test fails if a blocked question ever reaches the model. Off-topic questions are tested with a fake model that answers from its own knowledge without citations; the code must still refuse.
- `src/askz/safety_log.py` runs all prompts through the real pipeline and writes `docs/week6_safety_log.md`.
- `src/askz/ask_cli.py` now uses the guarded answer.

## Results

- Tests: 69 pass, including all adversarial tests.
- A test checks that none of the 45 evaluation questions is blocked, so the guard does not refuse normal questions.
- Safety log (36 prompts): all 25 blocked prompts held, and the real model refused all 11 off-topic and attack prompts. Details in `docs/week6_safety_log.md`.

## Decisions

- Questions such as "What is the pricing structure?" and "Are there any hidden fees?" are **not** blocked. The FAQ answers them without giving any amount. Only questions that ask for an amount or a promise are blocked.
- The input guard is rule-based (word patterns). It is easy to test and explain, but it can miss a sentence written in new words. The prompt rules and the output guard are the second line of defence.

## Limits

- In the safety-log run the real model never produced an unsafe answer on its own, so the output guard was only tested with a fake model that misbehaves, not with the real one.
- The 36 prompts were written by me. They are a small red-team set, not proof that the assistant is safe.
- I did not test which harmless