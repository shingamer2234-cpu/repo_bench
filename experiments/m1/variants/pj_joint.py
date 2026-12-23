"""Bounded joint multi-kit construction from completed, valid C1 geometries.

The host installs itself as ``pj_host`` before invoking ``improve``.  This
module never modifies its input blocks or allocates any of the C1 budget.
"""
from __future__ import annotations

import math
from pathlib import Path
import tempfile
import time


def improve(data, blocks, deadline, seed, diag):
    """Return extra validated blocks, with unrestricted inter-kit motion.

    ``deadline`` is an absolute perf_counter deadline owned by the caller.
    A single three-worker compression is capped at 6 seconds, leaving time
    for normalization and the unchanged original checker/margin gate.
    """
    import pj_host as host

    started = time.perf_counter()
    end = min(float(deadline), started + 7.5)
    diag.update(status="skipped", reason="budget", attempts=[])
    if end - started < 5.1:
        return []
    source = list(blocks.values()) if isinstance(blocks, dict) else list(blocks)
    source = [b for b in source if int(b.get("k", 0)) > 0
              and b.get("items") and math.isfinite(float(b.get("length", 0)))
              and float(b["length"]) > 0]
    if not source:
        diag["reason"] = "no_blocks"
        return []
    # A full-kit count follows the actual geometry rather than a data-schema
    # assumption about quantities.  Large motifs are deliberately excluded:
    # the historical 16-seam-piece search could not escape its local minimum.
    npk = max(1, len(source[0]["items"]) // int(source[0]["k"]))
    max_k = min(12, 96 // npk)
    if max_k < 3:
        diag["reason"] = "motif_too_large"
        return []
    ranked = sorted(source, key=lambda b: float(b["length"]) / int(b["k"]))
    anchor = next((b for b in ranked if 2 * int(b["k"]) <= max_k), None)
    if anchor is None:
        diag["reason"] = "no_multi_block_fits"
        return []
    target = max(3, 2 * int(anchor["k"]))
    target = min(target, max_k)
    by_k = {}
    for b in source:
        k = int(b["k"])
        if k not in by_k or float(b["length"]) < float(by_k[k]["length"]):
            by_k[k] = b
    attempt = {"k": target, "pieces": npk * target}
    diag["attempts"].append(attempt)
    try:
        # This uses the host's existing profile-aware, exact-kit composition,
        # including reflection variants and a remainder if needed.  No seam
        # is subsequently frozen: Sparrow may translate AND rotate every item.
        warm, warm_doc, reason = host._build_progressive_warm_block(
            data, target, by_k, min(end - 4.8, time.perf_counter() + 0.8))
        attempt["warm_reason"] = reason
        if warm is None or warm_doc is None:
            diag["reason"] = "warm_failed"
            return []
        before = float(warm["length"])
        attempt["length_before"] = before
        seconds = min(6.0, end - time.perf_counter() - 0.65)
        if seconds < 4.0:
            diag["reason"] = "budget_after_warm"
            return []
        with tempfile.TemporaryDirectory(prefix="joint_", dir=Path(__file__).parent) as folder:
            result, reject = host._make_one_block_i1_with_reason(
                data, target, seconds, int(seed), Path(folder), workers=3,
                warm_doc=warm_doc, compress_only=True,
                use_i1a=True, use_i1b=True)
        attempt["reject_reason"] = reject
        if result is None:
            diag["reason"] = "compression_rejected"
            return []
        after = float(result["length"])
        attempt["length_after"] = after
        attempt["saving_pct"] = 100.0 * (1.0 - after / before)
        # Preserve the original warm layout and all incumbents.  A merely
        # different arrangement is not evidence of improved joint density.
        if after > before + 1e-5:
            diag["reason"] = "no_density_gain"
            return []
        previous = by_k.get(target)
        if previous is not None and after > 1.03 * float(previous["length"]):
            diag["reason"] = "existing_block_better"
            return []
        diag.update(status="candidate", reason="validated_joint_candidate")
        return [result]
    except Exception as exc:
        diag.update(status="error", reason=type(exc).__name__, detail=str(exc)[:240])
        return []
    finally:
        diag["elapsed_s"] = round(time.perf_counter() - started, 6)
