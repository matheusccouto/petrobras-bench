# petrobras-bench

[`inspect-ai`](https://inspect.aisi.org.uk/) benchmark for all 24 official Petrobras Cebraspe 2022-02-20 exams ([`couto/petrobras-bench`](https://huggingface.co/datasets/couto/petrobras-bench)), with official `+1 / -1 / 0` scoring, elimination cutoffs, and approved-candidate rankings.

## Leaderboard (`2022-02-20`)

Full 24-specialty runs (1,730 unique items: `00-basic-knowledge` `P1` once + 24 `P2` specialties; `temperature=0`, `max_tokens=2048`):

| Model | Final (mean / 120) | P1 (/ 50) | P2 (mean / 70) | Non-X Acc | Passed Cutoffs | Mean AC Percentile |
| --- | ---: | ---: | ---: | ---: | :---: | ---: |
| `google/gemma-4-31B-it` | **97.00** | 42.0 | 55.00 | 88.7% | 24 / 24 | 99.8% |
| `google/gemma-4-26B-A4B-it` | **91.46** | 38.0 | 53.46 | 87.4% | 24 / 24 | 99.7% |
| `Qwen/Qwen3-VL-8B-Instruct` | **65.21** | 30.0 | 35.21 | 73.6% | 21 / 24 | 84.4% |

## Run

```bash
export HF_TOKEN=hf_...
uv run --with openai inspect eval petrobras_bench/petrobras_bench \
  --model hf-inference-providers/google/gemma-4-26B-A4B-it \
  --temperature 0
```

Defaults to all 24 specialties and `max_tokens=2048` (pass `--max-tokens 16384` for thinking models). Pass `-T specialty=07-data-science` to run a single 120-item exam.

## Scoring Rules

Matches `2022-02-20/results.pdf` (Edital n.º 8, 16 Mar 2022):

- Non-cancelled items: `+1` match, `-1` mismatch, `0` blank (`Em branco`).
- Cancelled items (`answer = "X"`): `+1` regardless of prediction; excluded from `non_x_accuracy` and `abstention_rate`.
- Elimination cutoffs: `P1 >= 10`, `P2 >= 21`, and `final_score >= 36`.
- `human_rank_ac` and `human_percentile_ac` rank passing exams against approved *Ampla Concorrência* candidates in `rankings.json` (omitted when eliminated).

## Publish Scores

Open a PR on the evaluated model's Hugging Face repo adding `.eval_results/petrobras-bench.yaml`:

```yaml
- dataset:
    id: couto/petrobras-bench
    task_id: petrobras-2022-02-20
  value: 97.00
  date: '2026-12-21'
  source:
    url: https://github.com/matheusccouto/petrobras-bench
    name: Petrobras Bench (inspect-ai)
```

## Verification

```bash
uv run ruff format --check && uv run ruff check && uv run ty check && uv run pytest
```
