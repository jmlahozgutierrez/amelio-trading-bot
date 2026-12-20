"""Generate a small, reproducible read-only report from the persisted paper state."""
import json
from pathlib import Path
from diagnostics import audit
from research import compare


def main():
    root = Path(__file__).resolve().parent
    data = root / "data"
    state = json.loads((data / "state.json").read_text())
    cfg = json.loads((root / "config.json").read_text())
    report = {"schema": 1, "audit": audit(state, cfg), "research": compare(state, cfg)}
    serialized = json.dumps(report, indent=2, allow_nan=False) + "\n"
    tmp = data / "report.tmp"
    tmp.write_text(serialized)
    tmp.replace(data / "report.json")
    print(serialized, end="")


if __name__ == "__main__":
    main()
