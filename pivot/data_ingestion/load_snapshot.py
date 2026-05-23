from __future__ import annotations

import json
from pathlib import Path

from pivot.data_ingestion.etl import build_snapshot


def main() -> None:
    fixture_dir = Path(__file__).resolve().parents[1] / "tests" / "fixtures"
    snapshot = build_snapshot(fixture_dir, as_of_term="2025FA")
    print(json.dumps(snapshot, indent=2))


if __name__ == "__main__":
    main()
