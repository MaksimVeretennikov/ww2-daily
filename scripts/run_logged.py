"""Run one routine step and persist its outcome independently of publication state."""
import argparse
import os
import subprocess

import _bootstrap
from ww2daily.runlog import record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot", choices=["morning", "quiz", "evening"])
    parser.add_argument("stage", choices=["setup", "memory", "sources", "draft", "photo",
                                         "publish", "save"])
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    os.environ.update(WW2_LOG_SLOT=args.slot, WW2_LOG_STAGE=args.stage)
    record("started")
    if not args.command:
        return
    try:
        result = subprocess.run(args.command)
    except OSError as exc:
        record("failed", error=type(exc).__name__)
        raise SystemExit(1) from None
    record("completed" if result.returncode == 0 else "failed", exit_code=result.returncode)
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
