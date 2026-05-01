from __future__ import annotations

from dataclasses import dataclass, field
from math import exp

from .health import ArrayStateInput, DiskHealthAssessment, DiskHealthClass, DiskRole


@dataclass(slots=True)
class TargetPolicy:
    min_health_score: int = 80
    allow_warning_class: bool = True
    hard_max_fill_fraction: float = 0.85
    preferred_fill_fraction: float = 0.70
    fill_tolerance: float = 0.15
    min_free_fraction_after_move: float = 0.10
    min_free_bytes_after_move: int = 500 * 1024**3
    health_weight: float = 0.45
    fill_weight: float = 0.25
    headroom_weight: float = 0.20
    size_weight: float = 0.10
    churn_penalty_weight: float = 0.15
    small_disk_penalty_weight: float = 0.15


@dataclass(slots=True)
class TargetCandidate:
    disk_name: str
    total_bytes: int
    free_bytes: int
    assessment: DiskHealthAssessment
    recent_write_bytes: int = 0
    tags: set[str] = field(default_factory=set)


@dataclass(slots=True)
class TargetEligibility:
    eligible: bool
    reasons: list[str]
    post_fill_fraction: float | None
    post_free_fraction: float | None
    post_free_bytes: int | None


@dataclass(slots=True)
class TargetRecommendation:
    disk_name: str
    score: float
    post_fill_fraction: float
    post_free_fraction: float
    post_free_bytes: int
    components: dict[str, float]
    reasons: list[str]
    assessment: DiskHealthAssessment


class TargetSelector:
    def __init__(self, policy: TargetPolicy | None = None):
        self.policy = policy or TargetPolicy()

    def evaluate_candidate(self, candidate: TargetCandidate, move_size_bytes: int, array_state: ArrayStateInput) -> TargetEligibility:
        reasons: list[str] = []
        a = candidate.assessment

        if candidate.total_bytes <= 0:
            reasons.append("missing_total_bytes")
            return TargetEligibility(False, reasons, None, None, None)

        if a.role != DiskRole.ARRAY_DATA:
            reasons.append(f"role_not_array_data:{a.role}")
        if not a.should_be_move_target:
            reasons.append("health_model_rejected_target")
        if a.health_class == DiskHealthClass.HEALTHY:
            pass
        elif a.health_class == DiskHealthClass.WARNING and self.policy.allow_warning_class:
            reasons.append("warning_class_allowed")
        else:
            reasons.append(f"health_class_blocked:{a.health_class}")

        if a.score < self.policy.min_health_score:
            reasons.append(f"health_score_below_threshold:{a.score}")

        if any(r.severity == "critical" for r in a.reasons):
            reasons.append("critical_health_reason_present")

        if array_state.parity_check_running:
            reasons.append("array_parity_check_active")
        if array_state.rebuild_running:
            reasons.append("array_rebuild_active")
        if array_state.degraded:
            reasons.append("array_degraded")

        post_free_bytes = candidate.free_bytes - move_size_bytes
        post_fill_fraction = 1 - (post_free_bytes / candidate.total_bytes)
        post_free_fraction = post_free_bytes / candidate.total_bytes

        if post_free_bytes < 0:
            reasons.append("insufficient_space")
        if post_fill_fraction > self.policy.hard_max_fill_fraction:
            reasons.append(f"post_fill_exceeds_hard_max:{post_fill_fraction:.4f}")
        if post_free_fraction < self.policy.min_free_fraction_after_move:
            reasons.append(f"post_free_fraction_below_min:{post_free_fraction:.4f}")
        if post_free_bytes < self.policy.min_free_bytes_after_move:
            reasons.append("post_free_bytes_below_min")

        blocked = any(
            r.startswith((
                "role_not_array_data",
                "health_model_rejected_target",
                "health_class_blocked",
                "health_score_below_threshold",
                "critical_health_reason_present",
                "array_parity_check_active",
                "array_rebuild_active",
                "array_degraded",
                "insufficient_space",
                "post_fill_exceeds_hard_max",
                "post_free_fraction_below_min",
                "post_free_bytes_below_min",
            ))
            for r in reasons
        )

        return TargetEligibility(
            eligible=not blocked,
            reasons=reasons,
            post_fill_fraction=post_fill_fraction,
            post_free_fraction=post_free_fraction,
            post_free_bytes=post_free_bytes,
        )

    def score_candidate(self, candidate: TargetCandidate, move_size_bytes: int, array_state: ArrayStateInput) -> TargetRecommendation | None:
        eligibility = self.evaluate_candidate(candidate, move_size_bytes, array_state)
        if not eligibility.eligible:
            return None

        assert eligibility.post_fill_fraction is not None
        assert eligibility.post_free_fraction is not None
        assert eligibility.post_free_bytes is not None

        a = candidate.assessment
        health_component = min(max(a.score / 100.0, 0.0), 1.0)
        fill_component = self._fill_component(eligibility.post_fill_fraction)
        headroom_component = min(max(eligibility.post_free_fraction / (1 - self.policy.min_free_fraction_after_move), 0.0), 1.0)
        size_component = self._size_component(candidate.total_bytes)
        churn_penalty = self._churn_penalty(candidate.recent_write_bytes, move_size_bytes)
        small_disk_penalty = self._small_disk_penalty(candidate.total_bytes)

        score = (
            self.policy.health_weight * health_component
            + self.policy.fill_weight * fill_component
            + self.policy.headroom_weight * headroom_component
            + self.policy.size_weight * size_component
            - self.policy.churn_penalty_weight * churn_penalty
            - self.policy.small_disk_penalty_weight * small_disk_penalty
        )

        reasons = [
            f"health_score={a.score}",
            f"post_fill={eligibility.post_fill_fraction:.4f}",
            f"post_free_fraction={eligibility.post_free_fraction:.4f}",
            f"post_free_bytes={eligibility.post_free_bytes}",
        ]
        reasons.extend(eligibility.reasons)

        return TargetRecommendation(
            disk_name=candidate.disk_name,
            score=score,
            post_fill_fraction=eligibility.post_fill_fraction,
            post_free_fraction=eligibility.post_free_fraction,
            post_free_bytes=eligibility.post_free_bytes,
            components={
                "health": health_component,
                "fill": fill_component,
                "headroom": headroom_component,
                "size": size_component,
                "churn_penalty": churn_penalty,
                "small_disk_penalty": small_disk_penalty,
            },
            reasons=reasons,
            assessment=a,
        )

    def recommend_targets(
        self,
        candidates: list[TargetCandidate],
        move_size_bytes: int,
        array_state: ArrayStateInput,
        limit: int | None = None,
    ) -> list[TargetRecommendation]:
        recommendations = [
            rec
            for candidate in candidates
            if (rec := self.score_candidate(candidate, move_size_bytes, array_state)) is not None
        ]
        recommendations.sort(key=lambda rec: rec.score, reverse=True)
        if limit is not None:
            return recommendations[:limit]
        return recommendations

    def _fill_component(self, post_fill_fraction: float) -> float:
        distance = abs(post_fill_fraction - self.policy.preferred_fill_fraction)
        sigma = max(self.policy.fill_tolerance / 2, 0.01)
        return exp(-((distance**2) / (2 * sigma**2)))

    def _size_component(self, total_bytes: int) -> float:
        tebibytes = total_bytes / 1024**4
        return min(max(tebibytes / 16.0, 0.0), 1.0)

    def _churn_penalty(self, recent_write_bytes: int, move_size_bytes: int) -> float:
        if move_size_bytes <= 0:
            return 0.0
        return min(max(recent_write_bytes / max(move_size_bytes, 1), 0.0), 1.0)

    def _small_disk_penalty(self, total_bytes: int) -> float:
        tebibytes = total_bytes / 1024**4
        if tebibytes >= 12:
            return 0.0
        if tebibytes <= 4:
            return 1.0
        return max(0.0, min(1.0, (12 - tebibytes) / 8.0))
