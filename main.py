import os
from pathlib import Path
import shutil


def main():
    artwork = Path(__file__).resolve().with_name("entry.png").read_bytes()
    destination = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    destination.mkdir(parents=True, exist_ok=True)

    for stale in destination.iterdir():
        if stale.is_symlink() or not stale.is_dir():
            stale.unlink()
        else:
            shutil.rmtree(stale)

    (destination / "entry.png").write_bytes(artwork)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
