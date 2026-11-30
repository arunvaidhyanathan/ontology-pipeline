"""Runs the Rust mailparse binary and streams its JSON lines."""

import asyncio
import json
import tempfile
from collections.abc import Iterator
from pathlib import Path

from src.config import get_settings
from src.exceptions import AppError


def list_mailboxes() -> list[tuple[str, int]]:
    root = get_settings().data_dir
    if not root.is_dir():
        raise AppError(f"DATA_DIR does not exist: {root}", "data_dir_missing")
    return [(d.name, sum(1 for f in d.iterdir() if f.is_dir()))
            for d in sorted(root.iterdir()) if d.is_dir() and not d.name.startswith(".")]


async def parse_to_file(mailboxes: list[str], limit: int) -> Path:
    s = get_settings()
    out = Path(tempfile.mkstemp(prefix="mailparse-", suffix=".jsonl")[1])
    args = [s.mailparse_path, str(s.data_dir), "--out", str(out), "--limit", str(limit)]
    if mailboxes:
        args += ["--mailboxes", ",".join(mailboxes)]
    proc = await asyncio.create_subprocess_exec(*args, stderr=asyncio.subprocess.PIPE)
    _, err = await proc.communicate()
    if proc.returncode != 0:
        raise AppError(f"mailparse failed: {err.decode(errors='replace')[-500:]}", "parse_failed")
    return out


def count_lines(path: Path) -> int:
    with path.open("rb") as f:
        return sum(1 for _ in f)


def read_batches(path: Path, size: int) -> Iterator[list[dict]]:
    batch: list[dict] = []
    with path.open() as f:
        for line in f:
            batch.append(json.loads(line))
            if len(batch) >= size:
                yield batch
                batch = []
    if batch:
        yield batch
