from src.language import detect_language


def test_detect_language_fa() -> None:
    assert detect_language("قیمت پروژه چقدر است؟") == "fa"


def test_detect_language_en() -> None:
    assert detect_language("How long does onboarding take?") == "en"
