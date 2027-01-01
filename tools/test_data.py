"""How much all test data of the game takes together, and the limit for it."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LARGE = ROOT / "resources" / "large"
LIMIT = 100_000_000


def total():
    """The whole of packs_data.blood counts. Most of its 4.5 MB is statements, but taking them out would mean reading it."""
    content = ROOT / "pkg" / "content"
    files = [content / "packs_data.blood", content / "trials_data.blood", content / "cses_trials_data.blood", *LARGE.rglob("*.zst")]
    return sum(f.stat().st_size for f in files if f.exists())


def stop_if_too_much():
    if (size := total()) > LIMIT:
        sys.exit(f"All test data together is {size / 1e6:.1f} MB and may be {LIMIT / 1e6:.0f} MB (tools/test_data.py): packs_data.blood, "
                 "trials_data.blood and cses_trials_data.blood in pkg/content, and resources/large. Every player downloads it with the app.")
