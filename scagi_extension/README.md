# ScAGI quiz extension

These are **original procedural questions**, not the private LiveBench tasks or an official leaderboard reproduction. The extension currently covers two task families: spatial grid counting and CSV-to-JSON tabular conversion. Other LiveBench 2.0 categories are not covered. Reuse the upstream quiz runner and grader without modifications.

The pinned upstream grader revision for the first validation was `f292e1ba9e49343f851169a7e9a490b9ed4948ee`. Its six quiz tests passed. Separately, the extension passed 416 grader checks: correct control and deliberately incorrect control on each of 48 development items and 160 disjoint final items. These are grader checks, not model performance. Keep the final bank and seed private until the compared models are locked; never train on this bank.

```sh
python scagi_extension/generate_quiz_banks.py --seed "$PRIVATE_EVAL_SEED" --count 80 --out generated
mkdir -p extension-run/reasoning/spatial extension-run/data_analysis/tablereformat
cp generated/reasoning.jsonl extension-run/reasoning/spatial/records.jsonl
cp generated/data_analysis.jsonl extension-run/data_analysis/tablereformat/records.jsonl
python -m livebench.runners.quiz --suite reasoning --task-file extension-run/reasoning --model YOUR_MODEL_CONFIG --label scagi-extension
python -m livebench.runners.quiz --suite data_analysis --task-file extension-run/data_analysis --model YOUR_MODEL_CONFIG --label scagi-extension
```

For comparisons, freeze task hashes, model identity/precision, provider, reasoning mode, and limits. Publish per-bank grades, failed/censored rows, token counts and actual cost separately. Report no combined score for untested categories. See [upstream reproducibility guidance](https://github.com/LiveBench/LiveBench#reproducing-a-score).
