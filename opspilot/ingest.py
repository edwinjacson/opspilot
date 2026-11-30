"""Split markdown runbooks into sections that can be retrieved and cited on their own."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_HEADING = re.compile(r"^(#{1,3})\s+(.*)$")


@dataclass(frozen=True)
class Chunk:
    doc: str  # file stem, e.g. "rotate-acm-certificate"
    title: str  # the runbook's H1
    section: str  # the H2/H3 the text sits under
    text: str

    @property
    def source_id(self) -> str:
        return f"{self.doc}#{_slug(self.section)}"

    def as_context(self) -> str:
        return f"[{self.source_id}] {self.title} > {self.section}\n{self.text}"


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def chunk_markdown(doc: str, markdown: str, max_chars: int = 1500) -> list[Chunk]:
    title = doc
    section = "Overview"
    buffer: list[str] = []
    chunks: list[Chunk] = []

    def flush() -> None:
        body = "\n".join(buffer).strip()
        buffer.clear()
        if not body:
            return
        # Long sections are split on blank lines so one chunk never swamps the prompt.
        parts, current = [], ""
        for para in body.split("\n\n"):
            if current and len(current) + len(para) > max_chars:
                parts.append(current)
                current = para
            else:
                current = f"{current}\n\n{para}" if current else para
        if current:
            parts.append(current)
        for part in parts:
            chunks.append(Chunk(doc=doc, title=title, section=section, text=part.strip()))

    for line in markdown.splitlines():
        match = _HEADING.match(line)
        if match:
            level, heading = len(match.group(1)), match.group(2).strip()
            if level == 1:
                flush()
                title = heading
                section = "Overview"
            else:
                flush()
                section = heading
            continue
        buffer.append(line)
    flush()
    return chunks


def load_runbooks(folder: Path) -> list[Chunk]:
    if not folder.exists():
        raise FileNotFoundError(f"Runbooks folder not found: {folder}")
    chunks: list[Chunk] = []
    for path in sorted(folder.glob("*.md")):
        chunks.extend(chunk_markdown(path.stem, path.read_text(encoding="utf-8")))
    if not chunks:
        raise ValueError(f"No markdown runbooks found in {folder}")
    return chunks
