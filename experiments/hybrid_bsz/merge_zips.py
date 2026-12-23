"""Merge downloaded GitHub Actions shard zips / rows.jsonl files and run BTC-1000 report.

Usage:
  python experiments/hybrid_bsz/merge_zips.py <folder_or_zip_or_jsonl> [...] --out-dir out_merged
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import eval_btc  # noqa: E402


def collect_rows(inputs: list[Path]) -> dict[str, dict]:
    by_cid: dict[str, dict] = {}

    def ingest_text(text: str) -> None:
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            by_cid[str(r["case_id"])] = r

    for inp in inputs:
        if inp.is_dir():
            for z in sorted(inp.rglob("*.zip")):
                with zipfile.ZipFile(z) as zf:
                    for name in zf.namelist():
                        if name.endswith(".jsonl"):
                            ingest_text(zf.read(name).decode("utf-8-sig"))
            for jf in sorted(inp.rglob("*.jsonl")):
                ingest_text(jf.read_text(encoding="utf-8-sig"))
        elif inp.suffix.lower() == ".zip":
            with zipfile.ZipFile(inp) as zf:
                for name in zf.namelist():
                    if name.endswith(".jsonl"):
                        ingest_text(zf.read(name).decode("utf-8-sig"))
        elif inp.is_file():
            ingest_text(inp.read_text(encoding="utf-8-sig"))
    return by_cid


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+", help="Folders, .zip artifacts, or .jsonl files")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--budget", type=float, default=300.0)
    parser.add_argument("--baseline-ref", choices=["auto", "v1_300s", "guard1000"], default="auto")
    args = parser.parse_args()

    by_cid = collect_rows(args.inputs)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    merged = args.out_dir / "all_rows.jsonl"
    merged.write_text(
        "\n".join(json.dumps(by_cid[k], ensure_ascii=False) for k in sorted(by_cid)) + "\n",
        encoding="utf-8",
    )
    print(f"Merged {len(by_cid)} unique cases into {merged}")

    ref = ("v1_300s" if args.budget >= 180.0 else "guard1000") if args.baseline_ref == "auto" else args.baseline_ref
    index = eval_btc.load_full_index(baseline_ref=ref)
    summary, md = eval_btc.generate_report([merged], index, budget_s=args.budget)
    summary["baseline_ref"] = ref
    (args.out_dir / "report.md").write_text(md, encoding="utf-8")
    (args.out_dir / "report.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
