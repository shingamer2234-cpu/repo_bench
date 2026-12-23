"""Generate 3 deterministic small-kit benchmark instances (U >= 500) for G-SMALLKIT.

All 3 cases use official sheet dimensions L=6000, W=1500 and pass checker/validate_inputs.py.
  1. smallkit_01_single_lshape.json     : 1 piece type (concave L-bracket), qty=1, U ~ 1310
  2. smallkit_02_two_poly_kit.json      : 2 piece types (trapezoid + concave pentagon), npk=3, U ~ 917
  3. smallkit_03_mixed_circle_poly.json : 3 piece types (concave chevron + triangle + circle), npk=4, U ~ 734
"""
from __future__ import annotations

import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "cases"


def build_cases() -> dict[str, dict]:
    return {
        "smallkit_01_single_lshape.json": {
            "L": 6000,
            "W": 1500,
            "pieces": [
                {
                    "id": "l_bracket",
                    "quantity": 1,
                    "vertices": [
                        [0.0, 0.0],
                        [110.0, 0.0],
                        [110.0, 38.0],
                        [42.0, 38.0],
                        [42.0, 102.0],
                        [0.0, 102.0],
                    ],
                }
            ],
        },
        "smallkit_02_two_poly_kit.json": {
            "L": 6000,
            "W": 1500,
            "pieces": [
                {
                    "id": "trap",
                    "quantity": 1,
                    "vertices": [
                        [0.0, 0.0],
                        [92.0, 0.0],
                        [64.0, 56.0],
                        [12.0, 56.0],
                    ],
                },
                {
                    "id": "notch_pent",
                    "quantity": 2,
                    "vertices": [
                        [0.0, 0.0],
                        [74.0, 0.0],
                        [74.0, 48.0],
                        [32.0, 30.0],
                        [0.0, 48.0],
                    ],
                },
            ],
        },
        "smallkit_03_mixed_circle_poly.json": {
            "L": 6000,
            "W": 1500,
            "pieces": [
                {
                    "id": "chevron",
                    "quantity": 1,
                    "vertices": [
                        [0.0, 0.0],
                        [88.0, 0.0],
                        [104.0, 46.0],
                        [52.0, 28.0],
                        [0.0, 46.0],
                    ],
                },
                {
                    "id": "scalene_tri",
                    "quantity": 1,
                    "vertices": [
                        [0.0, 0.0],
                        [86.0, 0.0],
                        [22.0, 62.0],
                    ],
                },
                {
                    "id": "disc_r32",
                    "quantity": 2,
                    "radius": 32,
                },
            ],
        },
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, payload in build_cases().items():
        path = OUT_DIR / name
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
