"""Petrobras Cebraspe exam benchmark for inspect-ai."""

import base64
import functools
import io
import json
from pathlib import Path
from typing import Any, cast

from huggingface_hub import hf_hub_download
from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample, hf_dataset
from inspect_ai.model import ChatMessage, ChatMessageUser, ContentImage, ContentText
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
lazy from PIL import Image

DATASET_ID = "couto/petrobras-bench"
BASIC_KNOWLEDGE = "00-basic-knowledge"
P1_MIN_SCORE = 10.0
P2_MIN_SCORE = 21.0
FINAL_MIN_SCORE = 36.0
PERCENT_SCALE = 100.0

CHOICES = ["Certo", "Errado", "Em branco (0 pontos, sem penalidade)"]
TARGET_MAP = {"C": "A", "E": "B", "X": "X"}
BLANK_LETTER = "C"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

SYSTEM_PROMPT_PT = (
    "Você está resolvendo uma prova oficial da Petrobras aplicada pelo Cebraspe.\n"
    "Acerto vale +1 ponto, erro vale -1 ponto e deixar em branco vale 0 ponto.\n"
    "Escolha Em branco se não tiver confiança suficiente."
)


@functools.cache
def load_rankings() -> dict[str, dict[str, dict[str, int]]]:
    """Load AC approved-candidate score histograms from HF Hub."""
    path = Path(hf_hub_download(DATASET_ID, "rankings.json", repo_type="dataset"))
    return cast(
        "dict[str, dict[str, dict[str, int]]]",
        json.loads(path.read_text(encoding="utf-8")),
    )


def _image_to_data_uri(image: object) -> str | None:
    raw: bytes | None = None
    if isinstance(image, Image.Image):
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        raw = buffer.getvalue()
    elif isinstance(image, dict) and isinstance(data := image.get("bytes"), bytes):
        if data.startswith(PNG_SIGNATURE):
            raw = data
        else:
            with Image.open(io.BytesIO(data)) as decoded:
                buffer = io.BytesIO()
                decoded.save(buffer, format="PNG")
                raw = buffer.getvalue()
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


@metric
def cebraspe_metrics(
    exam_date: str = "2022-02-20",
    specialty: str = "07-data-science",
) -> Metric:
    """Aggregate Cebraspe scores, cutoffs, and AC approved-candidate rank."""

    def compute(scores: list[SampleScore]) -> Value:
        p1 = sum(
            s.score.as_float()
            for s in scores
            if (s.sample_metadata or {}).get("section") != "P2"
        )
        p2 = sum(
            s.score.as_float()
            for s in scores
            if (s.sample_metadata or {}).get("section") == "P2"
        )
        non_x = [
            s.score.as_float()
            for s in scores
            if not (s.sample_metadata or {}).get("is_cancelled", False)
        ]
        final = p1 + p2
        passed = p1 >= P1_MIN_SCORE and p2 >= P2_MIN_SCORE and final >= FINAL_MIN_SCORE
        hist = load_rankings().get(exam_date, {}).get(specialty, {})
        total_ac = sum(hist.values())
        result: dict[str, float | int] = {
            "final_score": final,
            "p1_score": p1,
            "p2_score": p2,
            "non_x_accuracy": sum(v > 0 for v in non_x) / len(non_x) if non_x else 0.0,
            "abstention_rate": (
                sum(v == 0 for v in non_x) / len(non_x) if non_x else 0.0
            ),
            "passed_cutoffs": int(passed),
            "human_total_ac": total_ac,
        }
        if passed and total_ac:
            le_count = sum(n for s, n in hist.items() if float(s) <= final)
            result["human_rank_ac"] = 1 + total_ac - le_count
            result["human_percentile_ac"] = PERCENT_SCALE * le_count / total_ac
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
        answer = picked[0] if len(picked) == 1 else BLANK_LETTER
        if state.metadata.get("is_cancelled") or target.text == "X":
            return Score(value=1.0, answer=answer)
        if answer == BLANK_LETTER:
            return Score(value=0.0, answer=answer)
        return Score(value=1.0 if answer == target.text else -1.0, answer=answer)

    return score


@task
def petrobras_bench(
    specialty: str = "07-data-science",
    exam_date: str = "2022-02-20",
) -> Task:
    """Build the 120-item Petrobras Cebraspe task (P1 basic + P2 specialty)."""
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
            if (sample.metadata or {}).get("specialty") in {BASIC_KNOWLEDGE, specialty}
        ),
        key=lambda s: int((s.metadata or {})["item_number"]),
    )
    if not any((s.metadata or {}).get("specialty") == specialty for s in samples):
        msg = f"Specialty {specialty!r} not found in {DATASET_ID} ({exam_date})"
        raise ValueError(msg)
    return Task(
        dataset=MemoryDataset(samples, name=f"{DATASET_ID}:{exam_date}:{specialty}"),
        solver=[system_message(SYSTEM_PROMPT_PT), multiple_choice()],
        scorer=cebraspe_scorer(),
        metrics=[cebraspe_metrics(exam_date=exam_date, specialty=specialty)],
    )
