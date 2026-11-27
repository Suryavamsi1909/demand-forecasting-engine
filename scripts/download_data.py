"""Download the three M5 files with the Kaggle API (Application Programming Interface).

Needs your own token (~/.kaggle/access_token or KAGGLE_API_TOKEN) and accepted competition rules.
"""
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import load_config, path  # noqa: E402


def main() -> None:
    cfg = load_config()["kaggle"]
    raw = path("raw")
    kaggle = Path(sys.executable).with_name("kaggle.exe" if sys.platform == "win32" else "kaggle")
    for name in cfg["files"]:
        if (raw / name).exists():
            print(f"{name}: already present")
            continue
        subprocess.run(
            [str(kaggle), "competitions", "download", "-c", cfg["competition"], "-f", name, "-p", str(raw)],
            check=True,
        )
        archive = raw / f"{name}.zip"
        if archive.exists():
            with zipfile.ZipFile(archive) as z:
                z.extract(name, raw)
            archive.unlink()
        print(f"{name}: downloaded")


if __name__ == "__main__":
    main()
