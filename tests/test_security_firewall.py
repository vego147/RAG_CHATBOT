
import pytest

from app.security.firewall import (
    validate_question,
    validate_generation_result,
)


def test_valid_question():
    assert validate_question("  What is the leave policy?  ") == (
        "What is the leave policy?"
    )


def test_empty_question():
    with pytest.raises(ValueError):
        validate_question("   ")


def test_question_too_long():
    with pytest.raises(ValueError):
        validate_question("a" * 2001)


def test_invalid_control_characters():
    with pytest.raises(ValueError):
        validate_question("hello\x00world")


def test_valid_generation_result():
    result = {
        "claims": [
            {
                "text": "Certification is required.",
                "source_ids": ["S1"],
            }
        ],
        "insufficient_information": False,
    }

    assert validate_generation_result(result) == result


def test_invalid_claim_structure():
    result = {
        "claims": ["invalid claim"],
        "insufficient_information": False,
    }

    with pytest.raises(RuntimeError):
        validate_generation_result(result)


def test_invalid_source_ids():
    result = {
        "claims": [
            {
                "text": "Certification is required.",
                "source_ids": "S1",
            }
        ],
        "insufficient_information": False,
    }

    with pytest.raises(RuntimeError):
        validate_generation_result(result)


def test_missing_insufficient_information():
    result = {"claims": []}

    with pytest.raises(RuntimeError):
        validate_generation_result(result)
