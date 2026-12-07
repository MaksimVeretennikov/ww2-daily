"""Small, append-only journal shared by the scheduled publishing routines."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REF = "refs/heads/telegram-run-log"


def git(*args, data=None):
    return subprocess.run(
        ["git", *args], cwd=ROOT, input=data, text=True, capture_output=True,
        check=True, timeout=12,
    ).stdout.strip()


def record(event, **details):
    slot = os.getenv("WW2_LOG_SLOT")
    if slot not in {"morning", "quiz", "evening"}:
        return
    row = dict(time=datetime.now(timezone.utc).isoformat(), slot=slot,
               stage=os.environ.get("WW2_LOG_STAGE"), event=event, **details)
    line = json.dumps(row, ensure_ascii=False)
    print(line, flush=True)
    try:
        path = ROOT / "run" / "publication.jsonl"
        path.parent.mkdir(exist_ok=True)
        with path.open("a", encoding="utf-8") as file:
            file.write(line + "\n")
        blob = git("hash-object", "-w", "--stdin", data=line + "\n")
        tree = git("mktree", data=f"100644 blob {blob}\tlatest.json\n")
        for attempt in range(2):
            remote = git("ls-remote", "--heads", "origin", REF)
            parents = []
            if remote:
                git("fetch", "--quiet", "--no-tags", "origin", REF)
                parents = ["-p", remote.split()[0]]
            commit = git("commit-tree", tree, *parents, "-m", line)
            try:
                git("push", "--quiet", "origin", f"{commit}:{REF}")
                break
            except subprocess.CalledProcessError:
                if attempt:
                    raise
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"Publication journal write failed ({type(exc).__name__})", file=sys.stderr)
