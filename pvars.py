'''Scan prompt files for template variables and report mismatches.'''

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

VAR_RE = re.compile(r'\[\[\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*\]\]')
FRONTMATTER_RE = re.compile(r'\A---\r?\n(.*?)\r?\n---\r?\n', re.DOTALL)
VARS_LINE_RE = re.compile(r'^\s*vars\s*:\s*(.*?)\s*$', re.MULTILINE)
QUOTE_CHARS = chr(39) + chr(34)


class ScanError(RuntimeError):
    '''Raised when an input path cannot be read.'''


@dataclass
class ScanResult:
    path: Path
    declared: set[str] = field(default_factory=set)
    used: set[str] = field(default_factory=set)

    @property
    def unused(self) -> set[str]:
        return self.declared - self.used

    @property
    def undeclared(self) -> set[str]:
        if not self.declared:
            return set()
        return self.used - self.declared

    @property
    def has_findings(self) -> bool:
        return bool(self.unused or self.undeclared)


def parse_vars_value(raw: str) -> set[str]:
    value = raw.strip()
    if not value:
        return set()
    if value.startswith('[') and value.endswith(']'):
        value = value[1:-1]
    names: set[str] = set()
    for part in re.split(r'[,\s]+', value):
        name = part.strip().strip(QUOTE_CHARS)
        if name:
            names.add(name)
    return names


def split_frontmatter(text: str) -> tuple[str, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return '', text
    return match.group(1), text[match.end():]


def declared_vars(frontmatter: str) -> set[str]:
    names: set[str] = set()
    for match in VARS_LINE_RE.finditer(frontmatter):
        names.update(parse_vars_value(match.group(1)))
    return names


def scan_text(path: Path, text: str) -> ScanResult:
    frontmatter, body = split_frontmatter(text)
    return ScanResult(
        path=path,
        declared=declared_vars(frontmatter),
        used=set(VAR_RE.findall(body)),
    )


def scan_paths(paths: Iterable[str]) -> list[ScanResult]:
    results: list[ScanResult] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files = sorted(p for p in path.rglob('*.md') if p.is_file())
        else:
            files = [path]
        for file_path in files:
            try:
                text = file_path.read_text(encoding='utf-8')
            except OSError as exc:
                raise ScanError(f'{file_path}: {exc}') from exc
            results.append(scan_text(file_path, text))
    return sorted(results, key=lambda item: str(item.path))


def csv_names(values: Iterable[str]) -> str:
    return ', '.join(sorted(values)) or '-'


def format_text(results: Sequence[ScanResult], strict: bool, quiet: bool) -> str:
    lines: list[str] = []
    for result in results:
        if result.has_findings or not quiet:
            lines.append(str(result.path))
            lines.append(f'  declared: {csv_names(result.declared)}')
            lines.append(f'  used:     {csv_names(result.used)}')
            if result.unused:
                lines.append(f'  unused:   {csv_names(result.unused)}')
            if result.undeclared:
                lines.append(f'  missing:  {csv_names(result.undeclared)}')
    findings = sum(1 for result in results if result.has_findings)
    if not quiet:
        lines.append(f'scanned {len(results)} file(s); {findings} with findings')
    if strict and findings:
        lines.append('strict mode: findings present')
    return chr(10).join(lines)


def format_json(results: Sequence[ScanResult]) -> str:
    payload = []
    for result in results:
        payload.append(
            {
                'path': str(result.path),
                'declared': sorted(result.declared),
                'used': sorted(result.used),
                'unused': sorted(result.unused),
                'undeclared': sorted(result.undeclared),
            }
        )
    return json.dumps(payload, indent=2, sort_keys=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='pvars',
        description='Scan Markdown prompt files for template variable mismatches.',
    )
    parser.add_argument('paths', nargs='+', help='prompt files or directories')
    parser.add_argument('--strict', action='store_true', help='exit 1 when findings exist')
    parser.add_argument('--json', action='store_true', help='emit machine-readable JSON')
    parser.add_argument('--quiet', action='store_true', help='suppress clean files and summary')
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        results = scan_paths(args.paths)
    except ScanError as exc:
        print(f'pvars: {exc}', file=sys.stderr)
        return 2
    if not results:
        print('pvars: no prompt files matched', file=sys.stderr)
        return 2
    output = format_json(results) if args.json else format_text(results, args.strict, args.quiet)
    if output:
        print(output)
    if args.strict and any(result.has_findings for result in results):
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
