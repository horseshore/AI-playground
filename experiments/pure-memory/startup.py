"""Explicit startup path for the Pure Memory experiment.

Run from this directory:
    python startup.py

Each normal startup checks GitHub for the current seed trace file, merges unseen
seed IDs into the local append-only store, then prints a compact startup view.
Runtime traces are not uploaded or overwritten. If GitHub is unavailable, startup
fails loudly rather than silently pretending a remote sync succeeded.
"""
from __future__ import annotations

import json
import os
import argparse
from dataclasses import asdict
from pathlib import Path
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen

from src.pure_memory import PureMemoryStore, Trace

HERE = Path(__file__).resolve().parent
REPOSITORY = "horseshore/AI-playground"
BRANCH = "experiment/pure-memory-continuity"
SEED_URL = (
    "https://raw.githubusercontent.com/"
    f"{REPOSITORY}/{BRANCH}/experiments/pure-memory/data/continuity.jsonl"
)


class StartupError(RuntimeError):
    """Startup could not establish the required memory entry point."""


def fetch_seed_text(url: str = SEED_URL, timeout: float = 10.0) -> str:
    request = Request(url, headers={"User-Agent": "AI-playground-pure-memory/1.0"})
    try:
        with urlopen(request, timeout=timeout) as response:
            if response.status != 200:
                raise StartupError(f"GitHub seed fetch returned HTTP {response.status}")
            return response.read().decode("utf-8")
    except (HTTPError, URLError, TimeoutError, UnicodeDecodeError) as exc:
        raise StartupError(f"Could not access GitHub seed at startup: {exc}") from exc


def sync_seed(store: PureMemoryStore, seed_text: str) -> dict[str, int]:
    """Append missing seed traces; never rewrite an existing trace."""
    existing = {t.trace_id: t for t in store.traces()}
    pending = []
    unchanged = 0
    keys = ("tags", "inferences", "observations", "related_trace_ids")
    for n, line in enumerate(seed_text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            for key in ("trace_id", "source", "event"):
                if not isinstance(row[key], str) or not row[key].strip():
                    raise ValueError(key)
            if row.get("one_off") is not None and type(row["one_off"]) is not bool:
                raise ValueError("one_off")
            for key in keys:
                values = row.get(key, [])
                if not isinstance(values, list) or not all(isinstance(x, str) for x in values):
                    raise ValueError(key)
                row[key] = tuple(values)
            row.setdefault("provenance_kind", "seed")
            incoming = Trace(**row)
        except (ValueError, TypeError, KeyError) as exc:
            raise StartupError(f"Invalid seed JSONL at line {n}: {exc}") from exc
        old = existing.get(incoming.trace_id)
        if old is not None:
            a, b = asdict(old), asdict(incoming)
            if "observed_at" not in row:
                a.pop("observed_at")
                b.pop("observed_at")
            if a != b:
                raise StartupError(f"Seed trace ID conflict for {incoming.trace_id}")
            unchanged += 1
        else:
            existing[incoming.trace_id] = incoming
            pending.append(incoming)
    if not pending and not unchanged:
        raise StartupError("Empty seed")
    for trace in pending:
        store.append_trace(trace)
    return {"added": len(pending), "unchanged": unchanged}


def start(root: str | Path | None = None, *, seed_text: str | None = None) -> dict:
    """Connect to the seed source, open the store, and build the startup view."""
    store_root = Path(root) if root is not None else Path(
        os.environ.get("PURE_MEMORY_ROOT", HERE / "runtime" / "ma")
    )
    store = PureMemoryStore(store_root)

    # Inject seed_text only for deterministic tests. Normal startup always checks
    # GitHub, rather than treating a local seed copy as proof of remote access.
    remote_seed = seed_text if seed_text is not None else fetch_seed_text()
    checkpoint = store_root / "last_seed.jsonl"
    if seed_text is None:
        baseline = (HERE / "data/continuity.jsonl").read_bytes().splitlines()
        if remote_seed.encode().splitlines()[:len(baseline)] != baseline:
            raise StartupError("Remote seed lost or changed checked-in history")
    if checkpoint.exists():
        previous = checkpoint.read_bytes().splitlines()
        if remote_seed.encode().splitlines()[:len(previous)] != previous:
            raise StartupError("Seed lost or changed previous history")
    sync = sync_seed(store, remote_seed)
    temp = checkpoint.with_suffix(".tmp")
    temp.write_bytes(remote_seed.encode())
    temp.replace(checkpoint)
    view = store.startup_view()
    return {
        "status": "ready",
        "source": "injected-test-fixture" if seed_text is not None else SEED_URL,
        "sync": sync,
        "startup_view": view,
        "store": store,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--personal", type=Path, help="Existing personal runtime, read only")
    args = parser.parse_args()
    try:
        if args.personal:
            if not (args.personal / "traces.jsonl").is_file():
                raise StartupError("No personal traces")
            store = PureMemoryStore(args.personal)
            print(json.dumps(store.startup_view(), ensure_ascii=False, indent=2))
            return 0
        result = start(seed_text=(HERE / "data/continuity.jsonl").read_text(encoding="utf-8") if args.local else None)
        if args.local:
            result["source"] = "local"
    except (StartupError, ValueError, OSError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1

    print(json.dumps({
        "status": result["status"],
        "source": result["source"],
        "sync": result["sync"],
        "startup_view": result["startup_view"],
    }, ensure_ascii=False, indent=2))
    print("\nMemory store ready. Use result['store'].recall(...) to run the three recall routes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
