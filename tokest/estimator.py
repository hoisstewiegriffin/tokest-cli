from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class FileEstimate:
    path: str
    chars: int
    words: int
    lines: int
    tokens: int


@dataclass(frozen=True)
class ScanResult:
    model: str
    files: list[FileEstimate] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)

    @property
    def total_tokens(self) -> int:
        return sum(item.tokens for item in self.files)


class Heuristic:
    name = 'base'

    def estimate(self, text: str) -> int:
        raise NotImplementedError


class HeuristicV1(Heuristic):
    name = 'heuristic-v1'

    def estimate(self, text: str) -> int:
        return (len(text) + 3) // 4


class WordRatioV1(Heuristic):
    name = 'word-ratio-v1'

    def estimate(self, text: str) -> int:
        words = len(text.split())
        return max(1, round(words / 0.75)) if words else 0


HEURISTICS = {item.name: item for item in (HeuristicV1(), WordRatioV1())}


def get_heuristic(name: str) -> Heuristic:
    try:
        return HEURISTICS[name]
    except KeyError as exc:
        raise ValueError(f'unknown model: {name}') from exc


def _excluded(rel: str, patterns: Iterable[str]) -> bool:
    return any(fnmatch.fnmatch(rel, pattern) for pattern in patterns)


def _iter_paths(paths: Iterable[Path]) -> Iterable[Path]:
    for path in paths:
        if path.is_dir():
            yield from sorted(item for item in path.rglob('*') if item.is_file())
        elif path.is_file():
            yield path


def estimate_text(path: str, text: str, heuristic: Heuristic) -> FileEstimate:
    lines = text.count('\n')
    if text and not text.endswith('\n'):
        lines += 1
    return FileEstimate(
        path=path,
        chars=len(text),
        words=len(text.split()),
        lines=lines,
        tokens=heuristic.estimate(text),
    )


def scan(paths: Iterable[Path], model: str = 'heuristic-v1', exclude: Iterable[str] = ()) -> ScanResult:
    heuristic = get_heuristic(model)
    result = ScanResult(model=model)
    for path in _iter_paths(paths):
        rel = path.as_posix()
        if _excluded(rel, exclude):
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            result.skipped.append(rel)
            continue
        result.files.append(estimate_text(rel, text, heuristic))
    result.files.sort(key=lambda item: item.path)
    result.skipped.sort()
    return result
