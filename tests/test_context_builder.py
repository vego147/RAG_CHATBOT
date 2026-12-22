
from app.generation.context_builder import build_context


def test_build_context_includes_source_and_page():
    chunks = [
        {
            "source": "policy.pdf",
            "page_number": 29,
            "content": "Medical certification is required.",
        }
    ]

    context = build_context(chunks)

    assert "policy.pdf" in context
    assert "Page: 29" in context
    assert "Medical certification is required." in context


def test_build_context_empty_chunks():
    assert build_context([]) == ""


def test_build_context_respects_character_limit():
    chunks = [
        {
            "source": "policy.pdf",
            "page_number": 1,
            "content": "A" * 1000,
        }
    ]

    context = build_context(chunks, max_context_chars=100)

    assert context == ""
