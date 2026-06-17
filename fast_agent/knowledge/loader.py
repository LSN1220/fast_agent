from pathlib import Path

from pydantic import BaseModel

SUPPORTED_TEXT_SUFFIXES = {".txt", ".md", ".markdown"}


class LoadedDocument(BaseModel):
    source: str
    content: str


def load_text_document(path: str | Path) -> LoadedDocument:
    file_path = Path(path)
    if file_path.suffix.lower() not in SUPPORTED_TEXT_SUFFIXES:
        raise ValueError(f"Unsupported text document type: {file_path.suffix}")
    return LoadedDocument(source=str(file_path), content=file_path.read_text(encoding="utf-8"))
