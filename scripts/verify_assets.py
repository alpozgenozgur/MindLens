"""Offline structural checks of original Freud, Jung and Rogers assets."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

def main() -> int:
    plans = [
        ("Freud v1.1", ASSETS / "mindlens-freud", []),
        ("Jung v1.0", ASSETS / "mindlens-jung", []),
        ("Rogers v1.0", ASSETS / "mindlens-rogers", ["--reference-root", str(ASSETS)]),
    ]
    failures = 0
    for name, directory, args in plans:
        path = directory / "evaluation" / "validate_package.py"
        print(f"\n=== {name} ===", flush=True)
        result = subprocess.run([sys.executable, str(path), *args], cwd=directory)
        if result.returncode:
            failures += 1
    print(f"\nStructural checks: {len(plans) - failures}/{len(plans)} packages passed.")
    return 1 if failures else 0

if __name__ == "__main__":
    raise SystemExit(main())
