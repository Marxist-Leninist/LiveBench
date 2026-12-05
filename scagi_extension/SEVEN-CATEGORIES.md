# Seven-category independent extension

The suite now has generators for all seven LiveBench 2.0 categories: reasoning, data analysis, coding, browser use, design, research, and long-horizon tasks. It does not contain LiveBench's hidden cases and cannot reproduce its leaderboard score.

We validated 160 quiz items and 120 additional task records (24 per agentic category), using a separate development bank, known-good and deliberately wrong outputs. The quiz banks use the unmodified upstream scorer. The other banks use our own checks through LiveBench's sandbox harness. The document design check verifies one-page PDF structure and required content, not subjective visual quality. Browser fixtures are local static pages; research uses a frozen local corpus; long-horizon tasks grade a persistent state at each of three boundaries. This first version has limited task-family diversity, even though all categories are represented.

```sh
python scagi_extension/generate_agentic_banks.py --out original-agentic --seed "$PRIVATE_EVAL_SEED" --count 24
python -m livebench.harness.run \
    --suite scagi_extension.workspace_suite:ScagiWorkspaceSuite \
    --task-file original-agentic/coding --model <model-config> \
    --docker --image <pinned-local-LiveBench-image> --judge
```

Run each task bank with the standard pinned isolated sandbox image; do not pass secrets into the sandbox. Use `browser`, `design`, `research`, and `long_agentic` for the other directories. Keep holdout seeds and answers private until comparison models are locked. Do not score a capacity, tool, sandbox or provider failure as a model error. Until both models complete the same seven banks, leave the overall model comparison unscored.
