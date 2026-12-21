# petrobras-bench

[`inspect-ai`](https://inspect.aisi.org.uk/) benchmark built from official Petrobras Cebraspe exams ([`couto/petrobras-bench`](https://huggingface.co/datasets/couto/petrobras-bench)), with official `+1 / -1 / 0` scoring, cancelled (`X`) handling, elimination cutoffs, and simulated ranking against real approved candidates.

## Run

By default, the task evaluates all 24 `2022-02-20` specialties in a single run (1,730 unique items: `00-basic-knowledge` `P1` once + 24 `P2` specialties), reporting both the overall mean `final_score` and each specialty's `final_score`:

```bash
export HF_TOKEN=hf_...
uv run --with openai inspect eval petrobras_bench/petrobras_bench \
  --model hf-inference-providers/Qwen/Qwen4-35B-A3B \
  --temperature 0
```

Defaults to `max_tokens=2048` (pass `--max-tokens 16384` for thinking models). To run a single 120-item specialty exam, pass `-T specialty=<name>` (e.g. `-T specialty=07-data-science`).

Available `2022-02-20` specialties:

- `01-administration`
- `02-analysis-commerce-and-supply`
- `03-analysis-maritime-transport`
- `04-systems-analyst-software-engineering`
- `05-systems-analyst-infrastructure`
- `06-systems-analyst-business-processes`
- `07-data-science`
- `08-economics`
- `09-environmental-engineering`
- `10-civil-engineering`
- `11-equipment-engineering-electrical`
- `12-equipment-engineering-electronics`
- `13-equipment-engineering-inspection`
- `14-equipment-engineering-mechanical`
- `15-equipment-engineering-terminals-and-pipelines`
- `16-petroleum-engineering`
- `17-processing-engineering`
- `18-production-engineering`
- `19-process-safety-engineering`
- `20-occupational-safety-engineering`
- `21-naval-engineering`
- `22-geophysics-physics`
- `23-geophysics-geology`
- `24-geology`

Each specialty exam combines `00-basic-knowledge` (`P1`, items 1–50, text-only) with the selected specialty (`P2`, items 51–120, text + embedded PNG figures/tables) into a 120-item multimodal Portuguese exam.

## Scoring Rules

Matches `2022-02-20/results.pdf` (Edital n.º 8, 16 Mar 2022):

- Non-cancelled items: match `+1`, mismatch `-1`, `Em branco` `0`.
- Cancelled items (`answer = "X"`): `+1` regardless of prediction; excluded from `non_x_accuracy` and `abstention_rate`.
- Elimination cutoffs: `P1 >= 10`, `P2 >= 21`, and `final_score >= 36`.
- `human_rank_ac` and `human_percentile_ac` rank passing models against approved `AC` (*Ampla Concorrência*) candidates from `rankings.json` on `couto/petrobras-bench` (omitted when eliminated).

## Publish Scores (Hugging Face Community Evals)

`couto/petrobras-bench` includes `eval.yaml` with `task_id: petrobras-2022-02-20`. After running the full 24-specialty benchmark, submit the overall `final_score` to a model repository via a PR adding `.eval_results/petrobras-bench.yaml`:

```yaml
- dataset:
    id: couto/petrobras-bench
    task_id: petrobras-2022-02-20
  value: 98.5
  date: "2026-12-21"
  source:
    url: https://huggingface.co/datasets/couto/petrobras-bench
    name: Petrobras Bench (inspect-ai)
```

## Verification

```bash
uv run ruff format --check
uv run ruff check
uv run ty check
uv run pytest
```
