from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence

from .cache import CACHE_DIR, load_scenario


def _scenario_files() -> List[Path]:
    if not CACHE_DIR.exists():
        return []
    return sorted(CACHE_DIR.glob("*.json"))


def list_scenarios() -> List[str]:
    return [path.stem for path in _scenario_files()]


def get_scenario(name: str):
    return load_scenario(name)


def _matches(value: Any, expected: Any) -> bool:
    if isinstance(expected, str):
        return expected.lower() in str(value).lower()
    if isinstance(expected, (list, tuple)):
        return list(value) == list(expected)
    return value == expected


def search(filter_dict: Dict[str, Any]) -> List[str]:
    matches: List[str] = []
    for path in _scenario_files():
        _, metadata = load_scenario(path.stem)
        if all(_matches(metadata.get(key), value) for key, value in filter_dict.items()):
            matches.append(path.stem)
    return matches


def _placement_text(metadata: Dict[str, Any]) -> str:
    placement = metadata.get("placement", {})
    if isinstance(placement, dict):
        lat = placement.get("lat", "?")
        lon = placement.get("lon", "?")
        height = placement.get("height", "?")
        return f"({lat:.1f}, {lon:.1f}, {height:.1f})" if all(isinstance(v, (int, float)) for v in (lat, lon, height)) else str(placement)
    if isinstance(placement, (list, tuple)) and len(placement) >= 3:
        return f"({placement[0]:.1f}, {placement[1]:.1f}, {placement[2]:.1f})"
    return str(placement)


def _scenario_rows() -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for name in list_scenarios():
        _, metadata = load_scenario(name)
        rows.append(
            {
                "name": name,
                "placement": _placement_text(metadata),
                "description": metadata.get("description", ""),
                "P_out": float(metadata.get("P_out", 0.0)),
                "SNR_5": float(metadata.get("SNR_5", 0.0)),
            }
        )
    return rows


def _format_table(rows: Sequence[Dict[str, Any]]) -> str:
    headers = ["name", "placement", "scenario", "P_out", "SNR_5"]
    table_rows = [
        [
            row["name"],
            row["placement"],
            row["description"],
            f"{row['P_out']:.3f}",
            f"{row['SNR_5']:.2f}",
        ]
        for row in rows
    ]
    widths = [len(header) for header in headers]
    for row in table_rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))

    def fmt_row(values: Sequence[Any]) -> str:
        return " | ".join(str(value).ljust(widths[index]) for index, value in enumerate(values))

    lines = [fmt_row(headers), "-+-".join("-" * width for width in widths)]
    lines.extend(fmt_row(row) for row in table_rows)
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect Adversial Agentic Wireless Exploration cache")
    parser.add_argument("--list", action="store_true", help="print all cached scenarios")
    args = parser.parse_args(argv)

    if args.list:
        rows = _scenario_rows()
        print(f"Found {len(rows)} cached scenarios")
        if rows:
            print(_format_table(rows))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
