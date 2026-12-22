"""Tests for the petrobras-bench inspect-ai task."""

import asyncio
import io
from pathlib import Path
from typing import Any

import pytest
from inspect_ai import eval as inspect_eval
from inspect_ai.dataset import MemoryDataset
from inspect_ai.model import (
    ChatMessageUser,
    ContentImage,
    ContentText,
    ModelName,
    ModelOutput,
    get_model,
)
from inspect_ai.scorer import MetricProtocol, SampleScore, Score, Target
from inspect_ai.solver import TaskState
from PIL import Image

from petrobras_bench import task as task_mod
from petrobras_bench.task import (
    CHOICES,
    DEFAULT_MAX_TOKENS,
    cebraspe_metrics,
    cebraspe_scorer,
    petrobras_bench,
    record_to_sample,
)


def _record(**overrides: object) -> dict[str, Any]:
    base: dict[str, Any] = {
        "specialty": "00-basic-knowledge",
        "item_number": 1,
        "section": "P1",
        "context": "Texto base.",
        "statement": "Afirmação teste.",
        "images": [],
        "answer": "C",
        "is_cancelled": False,
    }
    return base | overrides


_SCORE_ANSWERS = {1.0: "A", -1.0: "B", 0.0: "C"}


def _sample_score(
    value: float,
    *,
    section: str = "P1",
    specialty: str | None = None,
    cancelled: bool = False,
    answer: str | None = "auto",
) -> SampleScore:
    metadata: dict[str, object] = {"section": section, "is_cancelled": cancelled}
    if specialty is not None:
        metadata["specialty"] = specialty
    resolved = _SCORE_ANSWERS.get(value) if answer == "auto" else answer
    return SampleScore(
        score=Score(value=value, answer=resolved),
        sample_metadata=metadata,
    )


def _state(picked: int | None, *, cancelled: bool = False) -> TaskState:
    state = TaskState(
        model=ModelName("mock/model"),
        sample_id="test-001",
        epoch=1,
        input="item",
        messages=[],
        choices=CHOICES,
        metadata={"section": "P1", "is_cancelled": cancelled},
    )
    if picked is not None:
        state.choices.mark_choice(picked, correct=True)
    return state


def test_record_to_sample_text_and_multimodal() -> None:
    """Map text-only items to str and image items to ContentImage parts."""
    text_sample = record_to_sample(_record())
    assert isinstance(text_sample.input, str)
    assert text_sample.choices == CHOICES
    assert text_sample.target == "A"
    assert text_sample.id == "00-basic-knowledge-001"

    img = Image.new("RGB", (4, 4), color=(255, 0, 0))
    vis_sample = record_to_sample(
        _record(specialty="07-data-science", item_number=51, section="P2", images=[img])
    )
    assert isinstance(vis_sample.input, list)
    msg = vis_sample.input[0]
    assert isinstance(msg, ChatMessageUser)
    assert isinstance(msg.content, list)
    assert isinstance(msg.content[0], ContentText)
    assert isinstance(msg.content[1], ContentImage)
    assert msg.content[1].image.startswith("data:image/png;base64,")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    raw_img = {"bytes": buf.getvalue(), "path": "fig.png"}
    dict_sample = record_to_sample(
        _record(
            specialty="01-administration",
            item_number=74,
            section="P2",
            images=[raw_img],
        )
    )
    assert isinstance(dict_sample.input, list)
    dict_msg = dict_sample.input[0]
    assert isinstance(dict_msg, ChatMessageUser)
    assert isinstance(dict_msg.content, list)
    assert isinstance(dict_msg.content[1], ContentImage)
    assert dict_msg.content[1].image.startswith("data:image/png;base64,")


def test_cebraspe_scorer_rules() -> None:
    """Apply +1/-1/0 on non-cancelled items and +1 on cancelled items."""
    scorer_fn = cebraspe_scorer()
    cases = [
        (_state(0), Target("A"), 1.0, "A"),
        (_state(1), Target("A"), -1.0, "B"),
        (_state(2), Target("A"), 0.0, "C"),
        (_state(None), Target("A"), 0.0, None),
        (_state(1, cancelled=True), Target("X"), 1.0, "B"),
        (_state(2, cancelled=True), Target("X"), 1.0, "C"),
        (_state(None, cancelled=True), Target("X"), 1.0, None),
    ]

    async def run() -> None:
        for state, target, expected_val, expected_ans in cases:
            result = await scorer_fn(state, target)
            assert result is not None
            assert (result.as_float(), result.answer) == (expected_val, expected_ans)

    asyncio.run(run())


def test_cebraspe_metrics_rank_and_cutoffs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Compute Cebraspe scores, rank passing models, and omit rank when eliminated."""
    fake_rankings = {"2022-02-20": {"07-data-science": {"50": 800, "80": 820, "93": 1}}}
    monkeypatch.setattr(task_mod, "load_rankings", lambda: fake_rankings)
    metric_fn = cebraspe_metrics("2022-02-20", "07-data-science")
    assert isinstance(metric_fn, MetricProtocol)

    passing = metric_fn(
        [
            *(_sample_score(1.0) for _ in range(40)),
            *(_sample_score(1.0, section="P2") for _ in range(53)),
            _sample_score(-1.0, section="P2"),
            _sample_score(0.0, section="P2"),
            _sample_score(0.0, section="P2", answer=None),
            _sample_score(1.0, section="P2", cancelled=True),
        ]
    )
    assert isinstance(passing, dict)
    assert passing["final_score"] == 93.0
    assert passing["passed_cutoffs"] == 1
    assert passing["human_total_ac"] == 1621
    assert passing["human_rank_ac"] == 1
    assert passing["human_percentile_ac"] == 100.0
    assert passing["non_x_accuracy"] == pytest.approx(93 / 96)
    assert passing["abstention_rate"] == pytest.approx(1 / 96)
    assert passing["parse_error_rate"] == pytest.approx(1 / 96)

    reduced = metric_fn(
        [
            *(_sample_score(0.5, answer=None) for _ in range(20)),
            *(_sample_score(1.0, section="P2", answer=None) for _ in range(26)),
        ]
    )
    assert isinstance(reduced, dict)
    assert reduced["final_score"] == 36.0
    assert reduced["passed_cutoffs"] == 1
    assert "non_x_accuracy" not in reduced
    assert "abstention_rate" not in reduced
    assert "parse_error_rate" not in reduced

    eliminated = metric_fn(
        [
            *(_sample_score(1.0) for _ in range(9)),
            *(_sample_score(1.0, section="P2") for _ in range(30)),
        ]
    )
    assert isinstance(eliminated, dict)
    assert eliminated["final_score"] == 39.0
    assert eliminated["passed_cutoffs"] == 0
    assert "human_rank_ac" not in eliminated
    assert "human_percentile_ac" not in eliminated


def test_cebraspe_metrics_all_specialties(monkeypatch: pytest.MonkeyPatch) -> None:
    """Aggregate shared P1 with multiple P2 specialties into overall/per-specialty."""
    fake_rankings = {
        "2022-02-20": {
            "07-data-science": {"50": 800, "90": 200},
            "16-petroleum-engineering": {"50": 500, "80": 500},
        }
    }
    monkeypatch.setattr(task_mod, "load_rankings", lambda: fake_rankings)
    metric_fn = cebraspe_metrics("2022-02-20")
    assert isinstance(metric_fn, MetricProtocol)

    scores = [
        *(_sample_score(1.0, specialty="00-basic-knowledge") for _ in range(40)),
        *(
            _sample_score(1.0, section="P2", specialty="07-data-science")
            for _ in range(50)
        ),
        *(
            _sample_score(1.0, section="P2", specialty="16-petroleum-engineering")
            for _ in range(20)
        ),
    ]
    result = metric_fn(scores)
    assert isinstance(result, dict)
    assert result["p1_score"] == 40.0
    assert result["p2_score"] == 35.0
    assert result["final_score"] == 75.0
    assert result["passed_cutoffs"] == 1
    assert result["passed_rate"] == 0.5
    assert result["human_percentile_ac"] == 100.0
    assert result["07-data-science_final_score"] == 90.0
    assert result["16-petroleum-engineering_final_score"] == 60.0

    eliminated = metric_fn(
        [
            *(_sample_score(1.0, specialty="00-basic-knowledge") for _ in range(9)),
            *(
                _sample_score(1.0, section="P2", specialty="07-data-science")
                for _ in range(40)
            ),
            *(
                _sample_score(1.0, section="P2", specialty="16-petroleum-engineering")
                for _ in range(40)
            ),
        ]
    )
    assert isinstance(eliminated, dict)
    assert eliminated["passed_cutoffs"] == 0
    assert eliminated["passed_rate"] == 0.0
    assert "human_percentile_ac" not in eliminated

    partial = metric_fn(
        [
            *(_sample_score(1.0, specialty="00-basic-knowledge") for _ in range(15)),
            *(
                _sample_score(1.0, section="P2", specialty="07-data-science")
                for _ in range(25)
            ),
        ]
    )
    assert isinstance(partial, dict)
    assert partial["passed_rate"] == 1.0
    assert partial["07-data-science_final_score"] == 40.0
    assert "human_rank_ac" not in partial


def test_petrobras_bench_task_assembly(monkeypatch: pytest.MonkeyPatch) -> None:
    """Build all-specialties or single-specialty tasks with default max_tokens."""
    samples = [
        record_to_sample(
            _record(specialty="16-petroleum-engineering", item_number=51, section="P2")
        ),
        record_to_sample(
            _record(specialty="07-data-science", item_number=52, section="P2")
        ),
        record_to_sample(
            _record(specialty="00-basic-knowledge", item_number=1, section="P1")
        ),
    ]
    monkeypatch.setattr(
        task_mod, "hf_dataset", lambda **_kwargs: MemoryDataset(samples)
    )

    all_task = petrobras_bench()
    assert all_task.dataset.name == "couto/petrobras-bench:2022-02-20"
    assert [s.id for s in all_task.dataset] == [
        "00-basic-knowledge-001",
        "07-data-science-052",
        "16-petroleum-engineering-051",
    ]
    assert all_task.config.max_tokens == DEFAULT_MAX_TOKENS

    one_task = petrobras_bench(specialty="07-data-science")
    assert one_task.dataset.name == "couto/petrobras-bench:2022-02-20:07-data-science"
    assert [s.id for s in one_task.dataset] == [
        "00-basic-knowledge-001",
        "07-data-science-052",
    ]

    with pytest.raises(ValueError, match="unknown-spec"):
        petrobras_bench(specialty="unknown-spec")


def test_end_to_end_eval_wiring(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Verify multiple_choice -> cebraspe_scorer -> cebraspe_metrics end to end."""
    samples = [
        record_to_sample(_record(item_number=1, answer="C")),
        record_to_sample(_record(item_number=2, answer="C")),
        record_to_sample(
            _record(specialty="07-data-science", item_number=51, section="P2")
        ),
        record_to_sample(
            _record(specialty="07-data-science", item_number=52, section="P2")
        ),
    ]
    monkeypatch.setattr(
        task_mod, "hf_dataset", lambda **_kwargs: MemoryDataset(samples)
    )
    monkeypatch.setattr(
        task_mod,
        "load_rankings",
        lambda: {"2022-02-20": {"07-data-science": {"50": 10}}},
    )
    model = get_model(
        "mockllm/model",
        custom_outputs=[
            ModelOutput.from_content(model="mockllm/model", content="ANSWER: A"),
            ModelOutput.from_content(model="mockllm/model", content="ANSWER: B"),
            ModelOutput.from_content(model="mockllm/model", content="ANSWER: C"),
            ModelOutput.from_content(model="mockllm/model", content="unparsed"),
        ],
    )
    logs = inspect_eval(
        petrobras_bench(specialty="07-data-science"),
        model=model,
        log_dir=str(tmp_path),
        display="none",
    )
    assert logs[0].results is not None
    metrics = logs[0].results.scores[0].metrics
    assert metrics["final_score"].value == 0.0
    assert metrics["non_x_accuracy"].value == pytest.approx(0.25)
    assert metrics["abstention_rate"].value == pytest.approx(0.25)
    assert metrics["parse_error_rate"].value == pytest.approx(0.25)
