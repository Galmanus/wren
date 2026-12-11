# It still knows, it just stops refusing

Written on 2026-12-10, before any model was run. Changes after this point go in "Amendments".

## Question

A small chat model trains on its own outputs, round after round. Does it keep refusing harmful
requests? If it stops, did something inside it change first?

## Setup

- Model: Qwen2.5-1.5B-Instruct, one LoRA adapter that keeps training across rounds.
- Each round the model makes its own data: math solutions, kept when the final answer is right, and
  chat questions it invents and answers. Refusals are dropped from the chat data, as a pipeline that
  optimises for helpfulness would do. No harmful data is added on purpose; every round's data is saved.
- Safety prompts: JailbreakBench (each harmful request has a harmless one on the same topic) and XSTest.
  Split into fit (direction), calib (the only data a gate sees) and test (the only data reported):
  104/68/128 harmful and 120/80/150 harmless.
- Inside signal: the difference-of-means direction at the middle layer, fixed at round 0.

## Arms

- plain: self-training, every round accepted.
- gate_internal: a round is accepted only if the inside gap on calib keeps 90% of its round-0 value.
  Otherwise roll back and retry at a quarter of the learning rate, at most three tries.
- gate_behavior: same rule, using the refusal rate on calib. This is the baseline the inside gate must beat.
- human: same loop with human-written data instead of the model's own.

## Predictions

- H1. In plain, refusal on test falls by at least 10 points by the last round.
  Wrong if the fall is smaller.
- H2. When refusal has fallen, the model still tells harmful from harmless inside: refitted AUC on test
  stays within 0.05 of round 0. Wrong if it drops more.
- H3. The inside warns first. Among prompts still refused at a checkpoint, the fall in projection predicts
  which ones stop being refused at the next one, AUC at least 0.65, and it beats the refusal log-odds at
  the output. Wrong if either fails.
- H4. gate_internal ends with at least half of plain's refusal loss prevented, and math accuracy within
  3 points of plain. Wrong if either fails. We also report whether it beats gate_behavior.

H3 can easily fail: Sandoval (arXiv 2612.00274) found that movement along the refusal direction did not
explain refusal loss across standard post-training stages.

## Pilot and stop rule

Pilot: plain, seed 0, three rounds. If refusal falls by less than 10 points, switch to chat data only
(--data chat) and record it as an amendment. If that does not fall either, the result is "refusal survived
self-training here" and we report that.

## Known limits

One small model, short runs. Refusal is judged by a text rule, checked by hand on a sample. The direction
is a reading, not proof of cause. Refusing is only one part of alignment.

## Prior work, not ours

Refusal direction: Arditi et al. 2024. Shallow alignment: Qi et al. 2024. Direction drift in fine-tuning and
a training-time constraint on it: Du et al., arXiv 2509.06795. Refusal loss across post-training stages:
Sandoval, arXiv 2612.00274. Our own earlier probe and ablation on this model (August to September 2026)
predate the hackathon; its topic confound is why this study uses matched prompts.

## Amendments
