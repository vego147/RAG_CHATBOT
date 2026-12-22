
from typing import Any


def build_context_with_sources(
    retrieved_chunks: list[dict[str, Any]],
    max_context_chars: int = 12000,
) -> tuple[str, dict[str, dict[str, Any]]]:

    if not retrieved_chunks:
        return "", {}

    context_parts = []
    source_map = {}
    total_chars = 0

    for chunk in retrieved_chunks:
        content = (chunk.get("content") or "").strip()

        if not content:
            continue

        source_id = f"S{len(source_map) + 1}"

        source = chunk.get("source") or "Unknown source"
        page = chunk.get("page_number")

        source_text = (
            f"[{source_id}]\n"
            f"Document: {source}\n"
            f"Page: {page if page is not None else 'Unknown'}\n"
            f"Content:\n{content}\n"
        )

        if total_chars + len(source_text) > max_context_chars:
            break

        context_parts.append(source_text)
        total_chars += len(source_text)

        source_map[source_id] = {
            "document": source,
            "page": page,
        }

    return "\n---\n".join(context_parts), source_map


def build_context(
    retrieved_chunks: list[dict[str, Any]],
    max_context_chars: int = 12000,
) -> str:
    context, _ = build_context_with_sources(
        retrieved_chunks,
        max_context_chars,
    )

    return context
