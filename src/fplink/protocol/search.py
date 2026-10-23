"""Phase 4 AC-003, AC-010..012: pure search decisions, with no truth access."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_validator

from fplink.config import Model
from fplink.errors import ResourceError


class DecisionPolicy(Model):
    kind: Literal["threshold", "reject_all"]
    value: float | None = Field(default=None, allow_inf_nan=False)

    @model_validator(mode="after")
    def coherent(self):
        if (self.kind == "threshold") != (self.value is not None):
            raise ValueError(
                "Threshold requires finite value; reject-all requires null"
            )
        return self


class OrderedScores(Model):
    probe_ids: list[str]
    gallery_ids: list[str]
    scores: list[
        list[
            Annotated[int, Field(strict=True)]
            | Annotated[float, Field(strict=True, allow_inf_nan=False)]
            | None
        ]
    ]

    @model_validator(mode="after")
    def coherent(self):
        if len(set(self.probe_ids)) != len(self.probe_ids) or len(
            set(self.gallery_ids)
        ) != len(self.gallery_ids):
            raise ValueError("Duplicate score IDs")
        if len(self.scores) != len(self.probe_ids) or any(
            len(row) != len(self.gallery_ids) for row in self.scores
        ):
            raise ValueError("Matrix shape/order mismatch")
        if any(
            type(score) not in {int, float} or (type(score) is int and score < 0)
            for row in self.scores
            for score in row
            if score is not None
        ):
            raise ValueError("Scores must be finite numbers or failed/null")
        return self


class ProbeSummary(Model):
    b_record_id: str
    best_a_record_id: str | None = None
    best_score: int | float | None = None
    runner_up_score: int | float | None = None
    best_tie_count: int = 0
    scoring_status: Literal["success", "failed", "empty_gallery"]


class Prediction(Model):
    b_record_id: str
    predicted_a_record_id: str | None
    best_score: int | float | None
    runner_up_score: int | float | None
    threshold: float | None
    accepted: bool
    scoring_status: Literal["success", "failed", "empty_gallery"]
    best_tie_count: int


def summarize_search(scores: OrderedScores) -> list[ProbeSummary]:
    results = []
    for probe, row in zip(scores.probe_ids, scores.scores, strict=True):
        if not scores.gallery_ids:
            results.append(
                ProbeSummary(b_record_id=probe, scoring_status="empty_gallery")
            )
        elif any(score is None for score in row):
            results.append(ProbeSummary(b_record_id=probe, scoring_status="failed"))
        else:
            ranked = sorted(
                (
                    (key, score)
                    for key, score in zip(scores.gallery_ids, row, strict=True)
                    if score is not None
                ),
                key=lambda pair: (-pair[1], pair[0]),
            )
            best = ranked[0][1]
            results.append(
                ProbeSummary(
                    b_record_id=probe,
                    best_a_record_id=ranked[0][0],
                    best_score=best,
                    runner_up_score=ranked[1][1] if len(ranked) > 1 else None,
                    best_tie_count=sum(score == best for score in row),
                    scoring_status="success",
                )
            )
    return results


def apply_policy(
    probes: list[ProbeSummary], policy: DecisionPolicy
) -> list[Prediction]:
    result = []
    for probe in probes:
        accepted = (
            probe.scoring_status == "success"
            and policy.kind == "threshold"
            and probe.best_score is not None
            and policy.value is not None
            and probe.best_score >= policy.value
        )
        result.append(
            Prediction(
                b_record_id=probe.b_record_id,
                predicted_a_record_id=probe.best_a_record_id if accepted else None,
                best_score=probe.best_score,
                runner_up_score=probe.runner_up_score,
                threshold=policy.value,
                accepted=accepted,
                scoring_status=probe.scoring_status,
                best_tie_count=probe.best_tie_count,
            )
        )
    return result


def load_scores(csv_path, metadata: dict) -> OrderedScores:
    import csv

    from fplink.resource_io import digest

    if digest(csv_path) != metadata["csv_sha256"]:
        raise ResourceError("Score artifact hash mismatch")
    probes, gallery = metadata["probe_ids"], metadata["gallery_ids"]
    rows = []
    with csv_path.open(newline="") as stream:
        records = list(csv.DictReader(stream))
    if len(records) != len(probes) * len(gallery) or metadata["shape"] != [
        len(probes),
        len(gallery),
    ]:
        raise ResourceError("Score matrix shape mismatch")
    offset = 0
    for probe in probes:
        values = []
        for candidate in gallery:
            record = records[offset]
            offset += 1
            if record["probe_id"] != probe or record["gallery_id"] != candidate:
                raise ResourceError("Score matrix order mismatch")
            if record["status"] == "success":
                values.append(
                    float(record["score"])
                    if metadata.get("metric") != "BOZORTH3 similarity"
                    else int(record["score"])
                )
            elif record["status"] == "failed" and not record["score"]:
                values.append(None)
            else:
                raise ResourceError("Invalid score status/value")
        rows.append(values)
    return OrderedScores(probe_ids=probes, gallery_ids=gallery, scores=rows)
