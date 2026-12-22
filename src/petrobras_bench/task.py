"""Petrobras Cebraspe exam benchmark for inspect-ai."""

import base64
import functools
import io
import json
from pathlib import Path
from typing import Any, NamedTuple, cast

from huggingface_hub import hf_hub_download
from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample, hf_dataset
from inspect_ai.model import (
    ChatMessage,
    ChatMessageUser,
    ContentImage,
    ContentText,
    GenerateConfig,
)
from inspect_ai.scorer import (
    Metric,
    SampleScore,
    Score,
    Scorer,
    Target,
    Value,
    metric,
    scorer,
)
from inspect_ai.solver import TaskState, multiple_choice, system_message
from PIL import Image

DATASET_ID = "couto/petrobras-bench"
DEFAULT_EXAM_DATE = "2022-02-20"
BASIC_KNOWLEDGE = "00-basic-knowledge"
P1_MIN_SCORE = 10.0
P2_MIN_SCORE = 21.0
FINAL_MIN_SCORE = 36.0
PERCENT_SCALE = 100.0
DEFAULT_MAX_TOKENS = 2048

CHOICES = ["Certo", "Errado", "Em branco (0 pontos, sem penalidade)"]
TARGET_MAP = {"C": "A", "E": "B", "X": "X"}
BLANK_LETTER = "C"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

SYSTEM_PROMPT_PT = (
    "Você está resolvendo uma prova oficial da Petrobras aplicada pelo Cebraspe.\n"
    "Acerto vale +1 ponto, erro vale -1 ponto e deixar em branco vale 0 ponto.\n"
    "Escolha Em branco se não tiver confiança suficiente.\n"
    "Responda usando a letra da alternativa "
    "(A para Certo, B para Errado, C para Em branco)."
)


@functools.cache
def load_rankings() -> dict[str, dict[str, dict[str, int]]]:
    """Load AC approved-candidate score histograms from HF Hub."""
    path = Path(hf_hub_download(DATASET_ID, "rankings.json", repo_type="dataset"))
    return cast(
        "dict[str, dict[str, dict[str, int]]]",
        json.loads(path.read_text(encoding="utf-8")),
    )


def _encode_png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _image_to_data_uri(image: object) -> str | None:
    raw: bytes | None = None
    if isinstance(image, Image.Image):
        raw = _encode_png(image)
    elif isinstance(image, dict) and isinstance(data := image.get("bytes"), bytes):
        if data.startswith(PNG_SIGNATURE):
            raw = data
        else:
            with Image.open(io.BytesIO(data)) as decoded:
                raw = _encode_png(decoded)
    if raw is None:
        return None
    payload = base64.b64encode(raw).decode("ascii")
    return f"data:image/png;base64,{payload}"


def record_to_sample(record: dict[str, Any]) -> Sample:
    """Convert one dataset row into a text or multimodal inspect-ai Sample."""
    parts = [f"Prova: {record['section']} | Item {record['item_number']}"]
    if context := str(record.get("context") or "").strip():
        parts.append(f"Contexto:\n{context}")
    parts.append(f"Afirmação:\n{str(record['statement']).strip()}")
    user_text = "\n\n".join(parts)

    image_uris = [
        uri
        for img in (record.get("images") or [])
        if (uri := _image_to_data_uri(img)) is not None
    ]
    sample_input: str | list[ChatMessage] = (
        [
            ChatMessageUser(
                content=[
                    ContentText(text=user_text),
                    *(ContentImage(image=uri) for uri in image_uris),
                ]
            )
        ]
        if image_uris
        else user_text
    )
    item_number = int(record["item_number"])
    specialty = str(record["specialty"])
    return Sample(
        input=sample_input,
        choices=CHOICES,
        target=TARGET_MAP[str(record["answer"])],
        id=f"{specialty}-{item_number:03d}",
        metadata={
            "section": str(record["section"]),
            "is_cancelled": bool(record["is_cancelled"]),
            "item_number": item_number,
            "specialty": specialty,
        },
    )


class _SpecialtyResult(NamedTuple):
    final: float
    passed: bool
    total_ac: int
    rank: int | None
    percentile: float | None


def _score_specialty(p1: float, p2: float, hist: dict[str, int]) -> _SpecialtyResult:
    final = p1 + p2
    passed = p1 >= P1_MIN_SCORE and p2 >= P2_MIN_SCORE and final >= FINAL_MIN_SCORE
    total_ac = sum(hist.values())
    if not (passed and total_ac):
        return _SpecialtyResult(final, passed, total_ac, None, None)
    le_count = sum(n for s, n in hist.items() if float(s) <= final)
    return _SpecialtyResult(
        final,
        passed,
        total_ac,
        1 + total_ac - le_count,
        PERCENT_SCALE * le_count / total_ac,
    )


def _item_rate_metrics(
    non_x: list[tuple[float, str | None]],
) -> dict[str, float]:
    """Compute item-level rates when scores are unreduced single-epoch values."""
    if not non_x:
        return {
            "non_x_accuracy": 0.0,
            "abstention_rate": 0.0,
            "parse_error_rate": 0.0,
        }
    # Epoch reduction (e.g. mean) averages values and clears Score.answer.
    if any(
        val not in (-1.0, 0.0, 1.0) or (val != 0.0 and ans is None)
        for val, ans in non_x
    ):
        return {}
    total = len(non_x)
    return {
        "non_x_accuracy": sum(val == 1.0 for val, _ in non_x) / total,
        "abstention_rate": sum(val == 0.0 and ans == BLANK_LETTER for val, ans in non_x)
        / total,
        "parse_error_rate": sum(val == 0.0 and ans is None for val, ans in non_x)
        / total,
    }


@metric
def cebraspe_metrics(
    exam_date: str = DEFAULT_EXAM_DATE,
    specialty: str | None = None,
) -> Metric:
    """Aggregate Cebraspe scores, cutoffs, and AC approved-candidate rank."""

    def compute(scores: list[SampleScore]) -> Value:
        p1 = 0.0
        p2_by_specialty: dict[str, float] = {}
        non_x: list[tuple[float, str | None]] = []
        for s in scores:
            val = s.score.as_float()
            meta = s.sample_metadata or {}
            if meta.get("section") == "P2":
                spec = str(meta.get("specialty") or specialty or "")
                p2_by_specialty[spec] = p2_by_specialty.get(spec, 0.0) + val
            else:
                p1 += val
            if not meta.get("is_cancelled", False):
                non_x.append((val, s.score.answer))

        item_rates = _item_rate_metrics(non_x)
        rankings = load_rankings().get(exam_date, {})

        if specialty is not None:
            p2 = p2_by_specialty.get(specialty, 0.0)
            res = _score_specialty(p1, p2, rankings.get(specialty, {}))
            result: dict[str, float | int] = {
                "final_score": res.final,
                "p1_score": p1,
                "p2_score": p2,
                **item_rates,
                "passed_cutoffs": int(res.passed),
                "human_total_ac": res.total_ac,
            }
            if res.rank is not None and res.percentile is not None:
                result["human_rank_ac"] = res.rank
                result["human_percentile_ac"] = res.percentile
            return result

        per_specialty = {
            spec: _score_specialty(p1, p2, rankings.get(spec, {}))
            for spec, p2 in sorted(p2_by_specialty.items())
        }
        count = len(per_specialty)
        mean_p2 = sum(p2_by_specialty.values()) / count if count else 0.0
        passed_count = sum(r.passed for r in per_specialty.values())
        percentiles = [
            r.percentile for r in per_specialty.values() if r.percentile is not None
        ]
        result = {
            "final_score": p1 + mean_p2,
            "p1_score": p1,
            "p2_score": mean_p2,
            **item_rates,
            "passed_cutoffs": passed_count,
            "passed_rate": passed_count / count if count else 0.0,
        }
        if percentiles:
            result["human_percentile_ac"] = sum(percentiles) / len(percentiles)
        for spec, res in per_specialty.items():
            result[f"{spec}_final_score"] = res.final
        return result

    return compute


@scorer(metrics=[])
def cebraspe_scorer() -> Scorer:
    """Score one item under Cebraspe rules (+1/-1/0, cancelled X=+1)."""

    async def score(state: TaskState, target: Target) -> Score:
        picked = [
            chr(ord("A") + i)
            for i, choice in enumerate(state.choices)
            if choice.correct is True
        ]
        answer = picked[0] if len(picked) == 1 else None
        if state.metadata.get("is_cancelled") or target.text == "X":
            return Score(value=1.0, answer=answer)
        if answer is None or answer == BLANK_LETTER:
            return Score(value=0.0, answer=answer)
        return Score(value=1.0 if answer == target.text else -1.0, answer=answer)

    return score


@task
def petrobras_bench(
    specialty: str | None = None,
    exam_date: str = DEFAULT_EXAM_DATE,
) -> Task:
    """Build the Petrobras Cebraspe task (all specialties by default, or one)."""
    dataset = hf_dataset(
        path=DATASET_ID,
        name=exam_date,
        split="train",
        sample_fields=record_to_sample,
    )
    samples = sorted(
        (
            sample
            for sample in dataset
            if specialty is None
            or (sample.metadata or {}).get("specialty") in {BASIC_KNOWLEDGE, specialty}
        ),
        key=lambda s: (
            str((s.metadata or {})["specialty"]),
            int((s.metadata or {})["item_number"]),
        ),
    )
    if specialty is not None and not any(
        (s.metadata or {}).get("specialty") == specialty for s in samples
    ):
        msg = f"Specialty {specialty!r} not found in {DATASET_ID} ({exam_date})"
        raise ValueError(msg)
    dataset_name = (
        f"{DATASET_ID}:{exam_date}"
        if specialty is None
        else f"{DATASET_ID}:{exam_date}:{specialty}"
    )
    return Task(
        dataset=MemoryDataset(samples, name=dataset_name),
        solver=[system_message(SYSTEM_PROMPT_PT), multiple_choice()],
        scorer=cebraspe_scorer(),
        metrics=[cebraspe_metrics(exam_date=exam_date, specialty=specialty)],
        config=GenerateConfig(max_tokens=DEFAULT_MAX_TOKENS),
    )
