# AGENTS.md

## Verification

Run before finishing any change:

```bash
uv run ruff format --check
uv run ruff check
uv run ty check
uv run pytest
```

Entry point: `uv run inspect eval petrobras_bench/petrobras_bench` (add `--with openai` for `hf-inference-providers/`).

## Rules

- Do not weaken `ruff` or `ty` rules in `pyproject.toml` or add `# noqa` / `# type: ignore` suppressions without a specific reason.
- Keep raw source PDFs under `2022-02-20/` read-only; remove generated `logs/` after smoke tests.
- Preserve Cebraspe scoring semantics: `+1/-1/0` on non-cancelled items, `X=+1` on cancelled items, cutoffs `P1 >= 10`, `P2 >= 21`, `final >= 36`, and omit `human_rank_ac`/`human_percentile_ac` when eliminated.
- Use idiomatic Python 3.15: no `from __future__ import annotations` and no unnecessary `TYPE_CHECKING`.

## Docs

- inspect-ai: https://inspect.aisi.org.uk/
- uv: https://docs.astral.sh/uv/llms.txt
- ruff: https://docs.astral.sh/ruff/llms.txt
- ty: https://docs.astral.sh/ty/llms.txt
- pytest: https://docs.pytest.org/en/stable/_sources/index.rst.txt
- Hugging Face Datasets: https://huggingface.co/docs/datasets/en/index
