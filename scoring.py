"""conversion_score 계산 모듈.

가중 평균: 댓글품질 50% + 참여율 30% + 니치적합도 20%
감점: spam_ratio × 30점
결과는 0~100으로 클램프.
"""

WEIGHT_COMMENT_QUALITY = 0.5
WEIGHT_ENGAGEMENT = 0.3
WEIGHT_NICHE = 0.2
SPAM_PENALTY_MAX = 30.0

# 참여율 5% 이상이면 만점으로 보는 기준 (유튜브 평균 참여율은 1~5% 수준)
ENGAGEMENT_RATE_CEILING = 0.05


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def calc_engagement_rate(view_count: int, like_count: int, comment_count: int) -> float:
    """(좋아요 + 댓글수) / 조회수. 조회수 0이면 0."""
    if view_count <= 0:
        return 0.0
    return (like_count + comment_count) / view_count


def engagement_rate_to_score(rate: float) -> float:
    """참여율을 0~100 점수로 정규화. 5% 이상은 만점."""
    return clamp(rate / ENGAGEMENT_RATE_CEILING * 100)


def spam_penalty(spam_ratio: float) -> float:
    """스팸 비율(0~1)에 비례해 최대 30점 감점."""
    return clamp(spam_ratio, 0.0, 1.0) * SPAM_PENALTY_MAX


def calc_conversion_score(
    comment_quality_score: float,
    engagement_rate_score: float,
    niche_relevance_score: float,
    spam_ratio: float,
) -> float:
    """최종 전환 가능성 점수 (0~100)."""
    score = (
        WEIGHT_COMMENT_QUALITY * comment_quality_score
        + WEIGHT_ENGAGEMENT * engagement_rate_score
        + WEIGHT_NICHE * niche_relevance_score
        - spam_penalty(spam_ratio)
    )
    return round(clamp(score), 1)
