from pathlib import Path

from pydantic import BaseModel


class LoadedDocument(BaseModel):
    source: str
    content: str


def load_text_document(path: str | Path) -> LoadedDocument:
    file_path = Path(path)
    return LoadedDocument(source=str(file_path), content=file_path.read_text(encoding="utf-8"))
