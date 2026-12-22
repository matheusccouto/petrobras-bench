# Petrobras Bench

Petrobras Bench evaluates multimodal models on all 24 official Petrobras Cebraspe 2022-02-20 exams (1,730 unique Portuguese text-and-image items) and ranks passing scores against real approved candidates.

## Leaderboard (`2022-02-20`)

All runs evaluate `00-basic-knowledge` (`P1`, 50 items) once plus all 24 specialties (`P2`, 70 items each) at `temperature=0` and `max_tokens=2048`.

| Model | Mean Final (/ 120) | P1 (/ 50) | Passed Cutoffs | Mean AC Percentile |
| --- | ---: | ---: | :---: | ---: |
| `google/gemma-4-31B-it` | **97.0** | 42 | 24 / 24 | 99.8% |
| `google/gemma-4-26B-A4B-it` | **91.5** | 38 | 24 / 24 | 99.7% |
| `Qwen/Qwen3-VL-8B-Instruct` | **65.2** | 30 | 21 / 24 | 84.4% |

### Scores by Specialty

Final score per exam (`P1 + P2`, max 120). Bold marks the highest score in each specialty; `*` marks eliminated exams (`P2 < 21`).

| Specialty | Gemma 4 31B | Gemma 4 26B-A4B | Qwen3-VL 8B |
| --- | ---: | ---: | ---: |
| `01-administration` | **92** | 86 | 70 |
| `02-analysis-commerce-and-supply` | **98** | 96 | 52 |
| `03-analysis-maritime-transport` | **84** | 74 | 60 |
| `04-systems-analyst-software-engineering` | **96** | 94 | 70 |
| `05-systems-analyst-infrastructure` | **100** | 92 | 74 |
| `06-systems-analyst-business-processes` | **106** | 100 | 74 |
| `07-data-science` | **100** | 98 | 72 |
| `08-economics` | **92** | 84 | 42* |
| `09-environmental-engineering` | **96** | 94 | 74 |
| `10-civil-engineering` | **100** | 90 | 66 |
| `11-equipment-engineering-electrical` | **102** | **102** | 72 |
| `12-equipment-engineering-electronics` | **104** | 86 | 60 |
| `13-equipment-engineering-inspection` | **106** | 98 | 62 |
| `14-equipment-engineering-mechanical` | **106** | 94 | 74 |
| `15-equipment-engineering-terminals-and-pipelines` | **102** | 95 | 67 |
| `16-petroleum-engineering` | **100** | 98 | 45* |
| `17-processing-engineering` | **96** | 90 | 64 |
| `18-production-engineering` | **92** | 90 | 67 |
| `19-process-safety-engineering` | **104** | 102 | 70 |
| `20-occupational-safety-engineering` | **110** | 98 | 88 |
| `21-naval-engineering` | **82** | **82** | 54 |
| `22-geophysics-physics` | **102** | 100 | 80 |
| `23-geophysics-geology` | **84** | 70 | 42* |
| `24-geology` | 74 | **82** | 66 |

## Scoring Rules

Matches Edital n.º 8 (16 Mar 2022):

- Non-cancelled items: `+1` match, `-1` mismatch, `0` blank (`Em branco`).
- Cancelled items (`answer = "X"`): `+1` regardless of prediction; excluded from accuracy and abstention.
- Elimination cutoffs per specialty: `P1 >= 10`, `P2 >= 21`, and `final >= 36`.
- `AC Percentile` ranks passing exams against approved *Ampla Concorrência* candidates in `rankings.json` (omitted when eliminated).

## Run

```bash
uv run --with openai inspect eval petrobras_bench/petrobras_bench \
  --model hf-inference-providers/google/gemma-4-26B-A4B-it \
  --temperature 0
```

Pass `-T specialty=07-data-science` to run a single 120-item exam, or `--max-tokens 16384` for thinking models.

## Verification

```bash
uv run ruff format --check && uv run ruff check && uv run ty check && uv run pytest
```
