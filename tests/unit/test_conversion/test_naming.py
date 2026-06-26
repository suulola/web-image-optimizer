from web_image_optimizer.conversion.naming import output_filename, safe_base_name


def test_safe_filename_generation_doc_cases() -> None:
    assert safe_base_name("Hero Photo.JPG") == "hero-photo"
    assert safe_base_name("../../secret.jpg") == "secret"
    assert safe_base_name("---.webp") == "image"

    long_name = f"{'a' * 120}.jpg"
    assert safe_base_name(long_name) == "a" * 80


def test_safe_filename_extra_security_cases() -> None:
    assert safe_base_name("résumé image.png") == "resume-image"
    assert safe_base_name("<script>alert(1).png") == "script-alert-1"
    assert safe_base_name(r"C:\Users\me\Hero  Photo!!!.webp") == "hero-photo"


def test_output_filename_uses_jpg_for_jpeg() -> None:
    assert output_filename("Hero Photo.JPG", 400, "jpeg") == "hero-photo-400.jpg"
    assert output_filename("Hero Photo.JPG", 400, "webp") == "hero-photo-400.webp"
