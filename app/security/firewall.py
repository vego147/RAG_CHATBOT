
from typing import Any


MAX_QUESTION_LENGTH = 2000
MAX_CLAIM_LENGTH = 2000
MAX_CLAIMS = 30
MAX_SOURCE_IDS_PER_CLAIM = 10


def validate_question(question: str) -> str:
    """Validate and normalize a customer question."""

    if not isinstance(question, str):
        raise ValueError("Question must be a string.")

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    if len(question) > MAX_QUESTION_LENGTH:
        raise ValueError(
            f"Question cannot exceed {MAX_QUESTION_LENGTH} characters."
        )

    if any(ord(char) < 32 and char not in "\n\t" for char in question):
        raise ValueError("Question contains invalid control characters.")

    return question



def validate_generation_result(result: Any) -> dict:
    """Validate the structure and consistency of the LLM response."""

    if not isinstance(result, dict):
        raise RuntimeError("LLM returned an invalid response structure.")

    claims = result.get("claims")
    insufficient = result.get("insufficient_information")

    if not isinstance(claims, list):
        raise RuntimeError("LLM response is missing a valid claims array.")

    if len(claims) > MAX_CLAIMS:
        raise RuntimeError("LLM returned too many claims.")

    if not isinstance(insufficient, bool):
        raise RuntimeError(
            "LLM response has an invalid insufficient_information field."
        )

    if insufficient and claims:
        raise RuntimeError(
            "Insufficient response must not contain factual claims."
        )

    if not insufficient and not claims:
        raise RuntimeError(
            "Generated response must contain at least one claim."
        )

    for claim in claims:
        if not isinstance(claim, dict):
            raise RuntimeError("LLM returned an invalid claim.")

        text = claim.get("text")
        source_ids = claim.get("source_ids")

        if not isinstance(text, str) or not text.strip():
            raise RuntimeError("LLM returned invalid claim text.")

        if len(text) > MAX_CLAIM_LENGTH:
            raise RuntimeError("LLM returned an excessively long claim.")

        if not isinstance(source_ids, list) or not source_ids:
            raise RuntimeError(
                "Every factual claim must have source references."
            )

        if len(source_ids) > MAX_SOURCE_IDS_PER_CLAIM:
            raise RuntimeError("LLM returned too many source references.")

        if not all(
            isinstance(source_id, str) and source_id.strip()
            for source_id in source_ids
        ):
            raise RuntimeError("LLM returned an invalid source ID.")

        if len(set(source_ids)) != len(source_ids):
            raise RuntimeError("LLM returned duplicate source IDs.")

    return result

