"""Core token estimation primitives for tokest.

The estimator deliberately avoids third-party tokenizers. Instead it blends
two cheap signals (characters per token and words per token) and exposes the
result as a frozen dataclass so tests can pin exact numbers.
"""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Sequence

TOKEN_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)
DEFAULT_SUFFIXES = (".py", ".md", ".rst", ".txt", ".toml")
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv"}


@dataclass(frozen=True)
class Heuristic:
    """A deterministic stand-in for a real tokenizer."""

    name: str
    chars_per_token: float
    tokens_per_word: float
    punctuation_weight: float = 0.0
    note: str = ""

    def estimate(self, text: str) -> int:
        """Return an approximate token count for ``text``."""
        if not text:
            return 0
        pieces = TOKEN_RE.findall(text)
        if not pieces:
            return 0
        by_chars = len(text) / self.chars_per_token
        by_words = len(pieces) * self.tokens_per_word
        punctuation = sum(1 for piece in pieces if not piece[0].isalnum())
        blended = 0.5 * by_chars + 0.5 * by_words
        blended += punctuation * self.punctuation_weight
        return max(1, int(round(blended)))


HEURISTICS: dict[str, Heuristic] = {
    "heuristic-v1": Heuristic(
        name="heuristic-v1",
        chars_per_token=4.0,
        tokens_per_word=1.3,
        punctuation_weight=0.25,
        note="balanced default for prose and code",
    ),
    "heuristic-v0": Heuristic(
        name="heuristic-v0",
        chars_per_token=4.5,
        tokens_per_word=1.0,
        punctuation_weight=0.0,
        note="legacy character-only estimate",
    ),
    "code-tight": Heuristic(
        name="code-tight",
        chars_per_token=3.2,
        tokens_per_word=1.6,
        punctuation_weight=0.4,
        note="tuned for dense source files",
    ),
}


def resolve_heuristic(name: str) -> Heuristic:
    """Look up a heuristic by name, listing valid choices on failure."""
    try:
        return HEURISTICS[name]
    except KeyError as exc:
        known = ", ".join(sorted(HEURISTICS))
        raise KeyError(f"unknown model {name!r}; choose one of: {known}") from exc


@dataclass
class FileEstimate:
    """Per-file totals produced by one heuristic run."""

    path: str
    chars: int
    tokens: int

    def as_row(self) -> tuple[str, int, int]:
        return (self.path, self.chars, self.tokens)


@dataclass
class Report:
    """A collection of file estimates for a single model."""

    model: str
    files: list[FileEstimate] = field(default_factory=list)

    @property
    def total_tokens(self) -> int:
        return sum(item.tokens for item in self.files)

    @property
    def total_chars(self) -> int:
        return sum(item.chars for item in self.files)

    def as_dict(self) -> dict:
        return {
            "model": self.model,
            "total_tokens": self.total_tokens,
            "total_chars": self.total_chars,
            "files": [
                {"path": item.path, "chars": item.chars, "tokens": item.tokens}
                for item in self.files
            ],
        }


def iter_files(roots: Sequence[Path], suffixes: Sequence[str]) -> Iterator[Path]:
    """Yield candidate files under each root, honouring suffix filters."""
    for root in roots:
        if root.is_file():
            yield root
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            if suffixes and path.suffix not in suffixes:
                continue
            yield path


def read_text(path: Path) -> str:
    """Read a file as text, replacing undecodable bytes."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def build_report(
    roots: Sequence[Path],
    model: str,
    suffixes: Sequence[str] = DEFAULT_SUFFIXES,
) -> Report:
    """Estimate every matching file under ``roots`` with one heuristic."""
    heuristic = resolve_heuristic(model)
    report = Report(model=heuristic.name)
    for path in iter_files(roots, suffixes):
        text = read_text(path)
        report.files.append(
            FileEstimate(path=str(path), chars=len(text), tokens=heuristic.estimate(text))
        )
    return report


def format_table(report: Report) -> str:
    """Render a report as a fixed-width table with a total row."""
    width = max([len("path")] + [len(item.path) for item in report.files])
    lines = [f"{'path'.ljust(width)}  {'chars':>8}  {'tokens':>8}"]
    lines.append(f"{'-' * width}  {'-' * 8}  {'-' * 8}")
    for item in report.files:
        lines.append(f"{item.path.ljust(width)}  {item.chars:>8}  {item.tokens:>8}")
    lines.append(f"{'total'.ljust(width)}  {report.total_chars:>8}  {report.total_tokens:>8}")
    return "\n".join(lines)


def write_json(report: Report, destination: Path) -> None:
    """Persist a report as indented JSON."""
    destination.write_text(json.dumps(report.as_dict(), indent=2) + "\n", encoding="utf-8")


def write_sqlite(report: Report, destination: Path) -> None:
    """Append one row per file to a SQLite database."""
    connection = sqlite3.connect(destination)
    try:
        with connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS estimates ("
                "model TEXT NOT NULL, path TEXT NOT NULL, "
                "chars INTEGER NOT NULL, tokens INTEGER NOT NULL)"
            )
            connection.executemany(
                "INSERT INTO estimates (model, path, chars, tokens) VALUES (?, ?, ?, ?)",
                [
                    (report.model, item.path, item.chars, item.tokens)
                    for item in report.files
                ],
            )
    finally:
        connection.close()
