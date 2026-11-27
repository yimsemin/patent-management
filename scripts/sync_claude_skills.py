"""Copy .agents/skills (canonical) to .claude/skills so Claude Code discovers them."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / ".agents" / "skills"
TARGET = ROOT / ".claude" / "skills"


def main() -> int:
    if not SOURCE.is_dir():
        print("원본 .agents/skills가 없습니다.")
        return 1
    names = sorted(path.name for path in SOURCE.iterdir() if path.is_dir())
    TARGET.mkdir(parents=True, exist_ok=True)
    for stale in TARGET.iterdir():
        if stale.is_dir() and stale.name not in names:
            shutil.rmtree(stale)
    for name in names:
        destination = TARGET / name
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(SOURCE / name, destination, ignore=shutil.ignore_patterns("__pycache__"))
    print(f"스킬 {len(names)}개를 .claude/skills로 복사했습니다.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
