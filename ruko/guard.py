"""Stops your key from reaching GitHub. Run before you push:  python -m ruko.guard"""
import pathlib
import sys

from dotenv import dotenv_values

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKIP = {".git", ".venv", "__pycache__", ".pytest_cache", ".cache", "node_modules", ".vercel"}


def leaks(root=ROOT):
    keys = {(dotenv_values(f).get("SARVAM_API_KEY") or "").encode() for f in (root / ".env", root.parent / ".env") if f.exists()}
    files = [f for f in root.rglob("*") if f.is_file() and f.name != ".env" and not SKIP & set(f.relative_to(root).parts)]
    return [str(f.relative_to(root)) for f in files if any(len(k) >= 8 and k in f.read_bytes() for k in keys)]


if __name__ == "__main__":
    found = leaks()
    print("\n".join(["Do not push yet. Your Sarvam key is in:"] + found) if found else "Clean. Your key is not in any file.")
    sys.exit(bool(found))
