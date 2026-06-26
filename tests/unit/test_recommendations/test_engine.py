from web_image_optimizer.config import Settings
from web_image_optimizer.recommendations.engine import (
    SourceRecommendationInput,
    classify_source,
    recommend,
    recommend_formats,
    recommend_widths,
)


def test_format_recommendation_transparency_rule() -> None:
    formats, codes = recommend_formats(
        "png",
        classification="unknown",
        meaningful_transparency=True,
    )

    assert formats == ["avif", "webp", "png"]
    assert codes == ["transparency_preserved"]


def test_format_recommendation_likely_photo_rule() -> None:
    formats, codes = recommend_formats(
        "jpeg",
        classification="likely_photograph",
        meaningful_transparency=False,
    )

    assert formats == ["avif", "webp", "jpeg"]
    assert codes == ["photo_modern_with_fallback"]


def test_format_recommendation_likely_graphic_rule() -> None:
    formats, codes = recommend_formats(
        "png",
        classification="likely_graphic",
        meaningful_transparency=False,
    )

    assert formats == ["webp", "png"]
    assert codes == ["graphic_lossless_fallback"]


def test_format_recommendation_unknown_opaque_jpeg_rule() -> None:
    formats, codes = recommend_formats(
        "jpeg",
        classification="unknown",
        meaningful_transparency=False,
    )

    assert formats == ["avif", "webp", "jpeg"]
    assert codes == ["opaque_jpeg_modern_with_fallback"]


def test_format_recommendation_unknown_opaque_png_rule() -> None:
    formats, codes = recommend_formats(
        "png",
        classification="unknown",
        meaningful_transparency=False,
    )

    assert formats == ["webp", "png"]
    assert codes == ["opaque_png_lossless_fallback"]


def test_format_recommendation_unknown_opaque_webp_rule() -> None:
    formats, codes = recommend_formats(
        "webp",
        classification="unknown",
        meaningful_transparency=False,
    )

    assert formats == ["webp"]
    assert codes == ["classification_uncertain"]


def test_width_recommendation_examples() -> None:
    assert recommend_widths(320) == [320]
    assert recommend_widths(800) == [400, 800]
    assert recommend_widths(850) == [400, 850]
    assert recommend_widths(1000) == [400, 800, 1000]
    assert recommend_widths(2400) == [400, 800, 1200, 1600, 2400]


def test_classification_jpeg_is_likely_photograph() -> None:
    assert classify_source("jpeg", meaningful_transparency=False) == "likely_photograph"


def test_transparent_png_is_not_auto_classified_as_graphic() -> None:
    assert classify_source("png", meaningful_transparency=True) == "unknown"


def test_recommendation_result_includes_quality_and_messages() -> None:
    result = recommend(
        SourceRecommendationInput(
            source_format="jpeg",
            source_width=2400,
            meaningful_transparency=False,
        ),
        Settings(),
    )

    assert result["rule_version"] == "1"
    assert result["formats"] == ["avif", "webp", "jpeg"]
    assert result["quality"] == {"avif": 50, "webp": 75, "jpeg": 80}
    assert result["classification"] == "likely_photograph"
    assert result["messages"][0]["severity"] == "recommended"
