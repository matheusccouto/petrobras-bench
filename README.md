# Petrobras Bench

Petrobras Bench evaluates multimodal models on all 24 official Petrobras Cebraspe 2022-02-20 exams (1,730 unique Portuguese text-and-image items) and ranks passing scores against real approved candidates.

Each specialty exam has **120 items** (`50` shared Basic Knowledge `P1` + `70` specialty `P2`, max score **120**).

## Leaderboard (`2022-02-20`)

Evaluated at `temperature=0` across all 24 specialties (`max_tokens=2048` and `reasoning_effort=none` unless noted):

| Model | Avg Score (max 120) | P1 (max 50) | Passed Cutoffs | #1 Ranks | Median Human Rank (passed) |
| --- | ---: | ---: | :---: | :---: | ---: |
| `deepseek-ai/DeepSeek-V4.1-Flash-1214` (`low`, 16k) | **103.3 (86.1%)** | 46 (92%) | 24 / 24 | 23 / 24 | #1 |
| `google/gemma-4-31B-it` | **97.0 (80.8%)** | 42 (84%) | 24 / 24 | 21 / 24 | #1 |
| `google/gemma-4-26B-A4B-it` | **91.5 (76.2%)** | 38 (76%) | 24 / 24 | 16 / 24 | #1 |
| `deepseek-ai/DeepSeek-V4.1-Flash-1214` (`none`) | **89.3 (74.4%)** | 38 (76%) | 24 / 24 | 15 / 24 | #1 |
| `Qwen/Qwen4-35B-A3B` (`none`) | **69.1 (57.6%)** | 30 (60%) | 21 / 24 | 1 / 24 | #43 |
| `Qwen/Qwen3-VL-8B-Instruct` | **65.2 (54.3%)** | 30 (60%) | 21 / 24 | 0 / 24 | #86 |

### Scores & Human Rank by Specialty

Each cell shows `score (#rank)` out of **120** against approved *Ampla Concorrência* (AC) candidates. Bold marks the top model per specialty; `*` marks eliminated exams (`P2 < 21`).

| Specialty | Approved Humans | DeepSeek-V4.1-Flash (`low`) | Gemma 4 31B | Gemma 4 26B-A4B | DeepSeek-V4.1-Flash (`none`) | Qwen4 35B-A3B | Qwen3-VL 8B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `01-administration` | 3,754 | **104 (#1)** | 92 (#1) | 86 (#4) | 92 (#1) | 66 (#172) | 70 (#86) |
| `02-analysis-commerce-and-supply` | 797 | **110 (#1)** | 98 (#1) | 96 (#1) | 94 (#1) | 58 (#208) | 52 (#379) |
| `03-analysis-maritime-transport` | 184 | **92 (#1)** | 84 (#3) | 74 (#8) | 67 (#24) | 48* | 60 (#46) |
| `04-systems-analyst-software-engineering` | 1,149 | **104 (#1)** | 96 (#1) | 94 (#1) | 95 (#1) | 82 (#1) | 70 (#25) |
| `05-systems-analyst-infrastructure` | 609 | **100 (#1)** | **100 (#1)** | 92 (#1) | 94 (#1) | 72 (#15) | 74 (#10) |
| `06-systems-analyst-business-processes` | 623 | **110 (#1)** | 106 (#1) | 100 (#1) | 100 (#1) | 82 (#6) | 74 (#24) |
| `07-data-science` | 1,621 | **110 (#1)** | 100 (#1) | 98 (#1) | 96 (#1) | 74 (#63) | 72 (#94) |
| `08-economics` | 136 | **98 (#1)** | 92 (#1) | 84 (#1) | 77 (#1) | 54 (#66) | 42* |
| `09-environmental-engineering` | 1,257 | **108 (#1)** | 96 (#1) | 94 (#1) | 90 (#1) | 70 (#88) | 74 (#48) |
| `10-civil-engineering` | 2,810 | **105 (#1)** | 100 (#1) | 90 (#1) | 92 (#1) | 76 (#69) | 66 (#317) |
| `11-equipment-engineering-electrical` | 1,937 | **108 (#1)** | 102 (#1) | 102 (#1) | 94 (#1) | 74 (#37) | 72 (#55) |
| `12-equipment-engineering-electronics` | 974 | **106 (#1)** | 104 (#1) | 86 (#11) | 86 (#11) | 76 (#33) | 60 (#270) |
| `13-equipment-engineering-inspection` | 1,009 | **112 (#1)** | 106 (#1) | 98 (#1) | 102 (#1) | 90 (#10) | 62 (#350) |
| `14-equipment-engineering-mechanical` | 4,819 | **110 (#1)** | 106 (#1) | 94 (#2) | 88 (#9) | 82 (#43) | 74 (#185) |
| `15-equipment-engineering-terminals-and-pipelines` | 29 | **107 (#1)** | 102 (#1) | 95 (#1) | 95 (#1) | 68 (#3) | 67 (#3) |
| `16-petroleum-engineering` | 1,252 | **106 (#1)** | 100 (#1) | 98 (#1) | 82 (#8) | 44* | 45* |
| `17-processing-engineering` | 1,813 | **96 (#2)** | **96 (#2)** | 90 (#3) | 78 (#79) | 61 (#632) | 64 (#515) |
| `18-production-engineering` | 2,978 | **102 (#1)** | 92 (#1) | 90 (#1) | 92 (#1) | 62 (#400) | 67 (#188) |
| `19-process-safety-engineering` | 171† | 102 (#1) | **104 (#1)** | 102 (#1) | 100 (#1) | 82 (#10) | 70 (#78) |
| `20-occupational-safety-engineering` | 2,648 | 102 (#1) | **110 (#1)** | 98 (#5) | 96 (#7) | 76 (#238) | 88 (#33) |
| `21-naval-engineering` | 257 | **89 (#1)** | 82 (#1) | 82 (#1) | 75 (#5) | 66 (#34) | 54 (#131) |
| `22-geophysics-physics` | 473 | **112 (#1)** | 102 (#1) | 100 (#1) | 98 (#2) | 76 (#30) | 80 (#23) |
| `23-geophysics-geology` | 152 | **94 (#1)** | 84 (#1) | 70 (#4) | 78 (#1) | 50* | 42* |
| `24-geology` | 1,145 | **92 (#1)** | 74 (#42) | 82 (#9) | 82 (#9) | 70 (#89) | 66 (#162) |

† For `19-process-safety-engineering`, Edital n.º 8 published only the 171 AC candidates called for *avaliação de títulos* (`final >= 64`), not all approved candidates (`final >= 36`).

## Scoring Rules

Matches Edital n.º 8 (16 Mar 2022):

- Non-cancelled items: `+1` match, `-1` mismatch, `0` blank (`Em branco`).
- Cancelled items (`answer = "X"`): `+1` regardless of prediction; excluded from accuracy and abstention.
- Elimination cutoffs per specialty: `P1 >= 10`, `P2 >= 21`, and `final >= 36`.
- Human ranks compare passing exams against approved *Ampla Concorrência* candidates in `rankings.json` (omitted when eliminated).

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
