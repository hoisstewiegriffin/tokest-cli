from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .estimator import ScanResult, scan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='tokest', description='Estimate token counts for text files.')
    parser.add_argument('paths', nargs='+', type=Path)
    parser.add_argument('--model', default='heuristic-v1')
    parser.add_argument('--json', action='store_true', dest='as_json')
    parser.add_argument('--min-tokens', type=int, default=0)
    parser.add_argument('--exclude', action='append', default=[], metavar='GLOB')
    return parser


def _payload(result: ScanResult) -> dict:
    return {
        'model': result.model,
        'total_tokens': result.total_tokens,
        'files': [asdict(item) for item in result.files],
        'skipped': list(result.skipped),
    }


def render_text(result: ScanResult, min_tokens: int) -> str:
    visible = [item for item in result.files if item.tokens >= min_tokens]
    lines = [f'{item.path}  {item.tokens}' for item in visible]
    lines.append(f'TOTAL  {result.total_tokens} tokens across {len(result.files)} files ({result.model})')
    if result.skipped:
        lines.append('skipped  ' + ', '.join(result.skipped))
    return '\n'.join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.min_tokens < 0:
        parser.error('--min-tokens must be >= 0')
    missing = [str(path) for path in args.paths if not path.exists()]
    if missing:
        parser.error('path not found: ' + ', '.join(missing))
    try:
        result = scan(args.paths, model=args.model, exclude=args.exclude)
    except ValueError as exc:
        parser.error(str(exc))
    if args.as_json:
        print(json.dumps(_payload(result), indent=2, sort_keys=True))
    else:
        print(render_text(result, args.min_tokens))
    return 0 if result.files else 1
