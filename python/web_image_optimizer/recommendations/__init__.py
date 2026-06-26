"""Recommendation engine functionality."""

from web_image_optimizer.recommendations.engine import (
    Classification,
    RecommendationResult,
    SourceRecommendationInput,
    classify_source,
    recommend,
    recommend_formats,
    recommend_widths,
)

__all__ = [
    "Classification",
    "RecommendationResult",
    "SourceRecommendationInput",
    "classify_source",
    "recommend",
    "recommend_formats",
    "recommend_widths",
]
