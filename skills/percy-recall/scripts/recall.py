"""Read bounded visible passages from one explicitly selected transcript."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def target(raw):
    p = Path(raw).absolute()
    full = p.with_name('transcript_full.jsonl')
    if p.name not in ('transcript.jsonl', full.name) or any(
        x.resolve(strict=True) != x or not x.is_file() for x in (p, full)
    ):
        raise ValueError()
    return full


def visible(path):
    previous = None
    seen = set()
    with path.open('rb') as stream:
        end = os.fstat(stream.fileno()).st_size
        while stream.tell() < end:
            line = stream.readline(end - stream.tell())
            if not line.endswith(b'\n'):
                break
            producer, previous = previous, None
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    continue
                i, kind = row['step_index'], row['type']
                if type(i) != int or i < 0 or i in seen:
                    continue
                seen.add(i)
                calls, text = row.get('tool_calls'), row.get('content')
                if kind == 'PLANNER_RESPONSE' and isinstance(calls, list) and len(calls) == 1:
                    if isinstance(calls[0], dict):
                        previous = calls[0].get('name')
                if kind == 'GENERIC':
                    if producer != 'read_file' or row.get('source') != producer:
                        continue
                elif kind != 'USER_INPUT' and not (kind == 'PLANNER_RESPONSE' and (calls is None or calls == [])):
                    continue
                if isinstance(text, str):
                    text.encode('utf-8')  # Skip lone surrogates before producing output.
                    yield i, kind, text
            except (KeyError, ValueError, RecursionError):
                continue


def page(text, start, byte_limit, line_limit):
    if not 0 <= start <= len(text):
        raise ValueError()
    end, size, lines = start, 0, 1
    for ch in text[start:start + byte_limit]:
        cost = len(encode(ch)) - 2
        if size + cost > byte_limit or (ch == '\n' and lines == line_limit):
            break
        end += 1
        size += cost
        lines += ch == '\n'
    return {'text': text[start:end], 'next': end if end < len(text) else None}


def step_range(value):
    match = re.fullmatch(r'([0-9]*)-([0-9]*)', value)
    if not match or value == '-':
        raise argparse.ArgumentTypeError('expected N-M, N-, or -M with ASCII decimal digits')
    start = int(match[1] or '0')
    end = int(match[2]) if match[2] else None
    if end is not None and start > end:
        raise argparse.ArgumentTypeError('range ends before it starts')
    return start, end


def lookup(args):
    path = target(args.transcript)
    is_page = args.command == 'page'
    if args.offset < 0:
        raise ValueError()
    if is_page or getattr(args, 'first_page', False):
        if not (6 <= args.max_bytes <= 8000 and 2 <= args.max_lines <= 150):
            raise ValueError()
    pattern = None
    if args.command == 'search':
        if not args.literal.strip() or len(args.literal) > 256:
            raise ValueError()
        pattern = re.compile(re.escape(args.literal), re.I)
    matches = []
    skip = args.offset
    start, end = (0, None) if is_page else args.range
    for i, kind, text in visible(path):
        if i < start or (end is not None and i > end):
            continue
        if is_page and not args.handle.startswith(f'{i}:'):
            continue
        hit = pattern.search(text) if pattern else None
        if pattern and hit is None:
            continue
        if not is_page and skip:
            skip -= 1
            continue
        if len(matches) == 8:
            return {'matches': matches, 'next': args.offset + 8}
        digest = hashlib.sha256(encode([str(path), i, kind, text])).hexdigest()[:32]
        handle = f'{i}:{digest}'
        if is_page:
            if handle != args.handle:
                break
            return page(text, args.offset, args.max_bytes, args.max_lines)
        pos = hit.start() if hit else 0
        if getattr(args, 'first_page', False):
            return {'id': handle, 'offset': pos, **page(text, pos, args.max_bytes, args.max_lines)}
        matches.append({'id': handle, 'kind': kind, 'offset': pos, 'preview': text[pos:pos+120]})
    if is_page or getattr(args, 'first_page', False):
        raise ValueError()
    return {'matches': matches, 'next': None}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--transcript', required=True)
    subs = cli.add_subparsers(dest='command', required=True)
    for name in ('catalog', 'search', 'page'):
        cmd = subs.add_parser(name)
        cmd.add_argument('--offset', type=int, default=0)
        if name == 'search':
            cmd.add_argument('literal')
            cmd.add_argument('--first-page', action='store_true')
        if name == 'page':
            cmd.add_argument('handle')
        else:
            cmd.add_argument('--range', type=step_range, default=(0, None),
                             help='inclusive step indices: N-M, N-, or -M')
        if name != 'catalog':
            cmd.add_argument('--max-bytes', type=int, default=8000)
            cmd.add_argument('--max-lines', type=int, default=150)
    try:
        sys.stdout.buffer.write(encode(lookup(cli.parse_args())) + b'\n')
    except (ValueError, OSError, RuntimeError):
        sys.exit('Unavailable transcript, match, handle, or bounds.')


if __name__ == '__main__':
    main()
