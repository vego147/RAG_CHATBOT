
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import re
from html.parser import HTMLParser

import pymupdf
from docx import Document as DocxDocument
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.text.paragraph import Paragraph
from docx.table import Table


@dataclass
class LoadedDocument:
    content: str
    source: str
    title: str
    page_number: Optional[int] = None
    metadata: dict = field(default_factory=dict)


SUPPORTED_FORMATS = {
    ".pdf",
    ".docx",
    ".html",
    ".htm",
    ".txt",
    ".md",
}


def clean_text(text: str) -> str:
    """
    Normalize extracted text without destroying
    meaningful paragraph and line boundaries.
    """

    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove excessive spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def load_pdf(file_path: Path) -> list[LoadedDocument]:
    documents = []

    with pymupdf.open(file_path) as pdf:

        pdf_title = pdf.metadata.get("title") or file_path.stem

        for page_index, page in enumerate(pdf):

            text = clean_text(page.get_text("text"))

            if not text:
                continue

            documents.append(
                LoadedDocument(
                    content=text,
                    source=str(file_path),
                    title=pdf_title,
                    page_number=page_index + 1,
                    metadata={
                        "format": "pdf",
                        "total_pages": len(pdf),
                    },
                )
            )

    return documents


def load_docx(file_path: Path) -> list[LoadedDocument]:
    doc = DocxDocument(file_path)

    content_parts = []

    # Preserve the order of paragraphs and tables
    for element in doc.element.body.iterchildren():

        if isinstance(element, CT_P):
            paragraph = Paragraph(element, doc)

            if paragraph.text.strip():
                content_parts.append(paragraph.text)

        elif isinstance(element, CT_Tbl):
            table = Table(element, doc)

            for row in table.rows:
                cells = [
                    cell.text.strip()
                    for cell in row.cells
                ]

                content_parts.append(" | ".join(cells))

    content = clean_text("\n\n".join(content_parts))

    if not content:
        return []

    title = (
        doc.core_properties.title
        or file_path.stem
    )

    return [
        LoadedDocument(
            content=content,
            source=str(file_path),
            title=title,
            metadata={
                "format": "docx",
            },
        )
    ]


def load_text(file_path: Path) -> list[LoadedDocument]:
    content = file_path.read_text(
        encoding="utf-8-sig",
        errors="replace",
    )

    content = clean_text(content)

    if not content:
        return []

    return [
        LoadedDocument(
            content=content,
            source=str(file_path),
            title=file_path.stem,
            metadata={
                "format": file_path.suffix.lstrip("."),
            },
        )
    ]




class _HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self.skip_depth += 1
        elif tag.lower() in {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "section"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag.lower() in {"script", "style", "noscript", "svg"} and self.skip_depth:
            self.skip_depth -= 1
        elif tag.lower() in {"p", "div", "li", "tr", "h1", "h2", "h3", "h4", "section"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip_depth and data.strip():
            self.parts.append(data)


def load_html(file_path: Path) -> list[LoadedDocument]:
    raw = file_path.read_text(encoding="utf-8-sig", errors="replace")
    parser = _HTMLTextExtractor()
    parser.feed(raw)
    content = clean_text(" ".join(parser.parts))
    if not content:
        return []
    return [LoadedDocument(
        content=content,
        source=str(file_path),
        title=file_path.stem,
        metadata={"format": "html"},
    )]


def load_file(file_path: str | Path) -> list[LoadedDocument]:
    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Document not found: {file_path}"
        )

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

    if extension == ".pdf":
        return load_pdf(file_path)

    if extension == ".docx":
        return load_docx(file_path)

    if extension in {".txt", ".md"}:
        return load_text(file_path)

    if extension in {".html", ".htm"}:
        return load_html(file_path)

    raise ValueError(f"Unsupported format: {extension}")



def load_documents(
    directory: str | Path,
) -> list[LoadedDocument]:

    directory = Path(directory)

    if not directory.is_dir():
        raise NotADirectoryError(
            f"Directory not found: {directory}"
        )

    documents = []

    for file_path in sorted(directory.rglob("*")):

        if not file_path.is_file():
            continue

        if file_path.name.startswith("."):
            continue

        if file_path.suffix.lower() not in SUPPORTED_FORMATS:
            continue

        loaded = load_file(file_path)
        documents.extend(loaded)

    return documents
