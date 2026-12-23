"""Deterministic, anchor-verified BSZ patcher for Branch 2A assembled workspace.

Applies B / S / Z industrial orientation support onto a copied `hybrid_v1/frozen/`
workspace without ever touching the original `frozen/` files:
  1. `solver/FIT_FIX/pipeline.py`: BSZ-aware `relabel`, `shelf_pack`, `check`.
  2. `solver/parity_i1/sparrow_warm.py`: BSZ-aware `instance_doc`, `append_kit`.
  3. `solver/parity_i1/parity.py`:
       - `check_with_margin` delegates to `bsz_checker.check_bsz` (hard gate!)
       - `optimize_order_and_orient` respects `allow_flip` (disables 180 flip in B)
       - `compose_blocks_c2` passes `allow_flip = spec.allow_block_flip_180`
  4. `solver/parity_i1/parity_i1.py`:
       - `piece_fits_sheet` / `all_pieces_fit_sheet` check only BSZ-allowed angles
       - `run_sparrow_deadline` wraps Sparrow I/O with `encode_sparrow_doc_bsz` and
         `decode_sparrow_result_bsz` (transparent B locked angles & S fwd/rev split)
       - Disables `smallkit_pair180` and `run_legacy_fallback` under B / S
       - Scales `compute_deadlines` cleanly when `budget > 125s` (e.g. Finals 300s)
"""
from __future__ import annotations

from pathlib import Path


def _replace_once(src: str, target: str, replacement: str, label: str) -> str:
    count = src.count(target)
    if count != 1:
        raise ValueError(f"[bsz_patch] Anchor {label!r} expected 1 occurrence, found {count}")
    return src.replace(target, replacement, 1)


def _norm(text: str) -> str:
    return text.replace("\r\n", "\n")


def patch_pipeline_py(root: Path) -> None:
    path = root / "solver" / "FIT_FIX" / "pipeline.py"
    src = _norm(path.read_text(encoding="utf-8-sig"))

    # 1. Import BSZ helpers cleanly
    anchor_imp = 'ASSET_ROOT = Path(__file__).resolve().parent.parent/"PS_WARM"\n'
    rep_imp = anchor_imp + """
_BSZ_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_BSZ_ROOT) not in sys.path:
    sys.path.insert(0, str(_BSZ_ROOT))
from orientation import check_bsz_orientations as _bsz_check_orientations  # noqa: E402
from orientation import parse_orientation_spec as _bsz_parse_spec  # noqa: E402
from orientation import relabel_bsz as _bsz_relabel  # noqa: E402
"""
    src = _replace_once(src, anchor_imp, rep_imp, "pipeline:imports")

    # 2. Enforce BSZ orientation inside pipeline.check (used by baseline/shelf_pack)
    anchor_chk = """    except (ValueError, KeyError, TypeError, IndexError) as exc:
        errors.append(str(exc))
        min_near = None
    n = len(counts) if not errors else 0"""
    rep_chk = """    except (ValueError, KeyError, TypeError, IndexError) as exc:
        errors.append(str(exc))
        min_near = None
    if not errors:
        _ori_ok, _ori_errs, _ = _bsz_check_orientations(data, output)
        if not _ori_ok:
            errors.extend(e.get("message", "BSZ orientation violation") for e in _ori_errs[:10])
    n = len(counts) if not errors else 0"""
    src = _replace_once(src, anchor_chk, rep_chk, "pipeline:check")

    # 3. Make relabel BSZ-aware (partitions fwd / rev kits in S, filters angle in B, unchanged in Z)
    anchor_rel = '''def relabel(data, placed):
    """Keep only complete kits, assigning logical ids independently per type."""
    grouped = defaultdict(list)
    for q in placed:
        grouped[q["piece_id"]].append(q)
    n = min(len(grouped[p["id"]]) // p["quantity"] for p in data["pieces"])
    output = []
    for p in data["pieces"]:
        for k, q in enumerate(grouped[p["id"]][:n*p["quantity"]]):
            output.append(dict(q, set_id=k//p["quantity"]+1))
    return {"placements": output}'''
    rep_rel = '''def relabel(data, placed):
    """Keep only complete kits, assigning B/S/Z-consistent logical set_ids."""
    return _bsz_relabel(data, placed)'''
    src = _replace_once(src, anchor_rel, rep_rel, "pipeline:relabel")

    # 4. Restrict shelf_pack angles under B and S (never rotate 90 deg)
    anchor_sh = """def shelf_pack(data, n, mode):
    rectangles = []
    for p in data["pieces"]:
        if "radius" in p:
            r = p["radius"]
            a = np.array([[-r, -r], [r, -r], [r, r], [-r, r]], dtype=float)
        else:
            a = np.asarray(p["vertices"])
        options = []
        for angle in ((0,) if "radius" in p else (0, 90)):"""
    rep_sh = """def shelf_pack(data, n, mode):
    _spec = _bsz_parse_spec(data)
    rectangles = []
    for p in data["pieces"]:
        if "radius" in p:
            r = p["radius"]
            a = np.array([[-r, -r], [r, -r], [r, r], [-r, r]], dtype=float)
        else:
            a = np.asarray(p["vertices"])
        options = []
        if "radius" in p:
            _cand_angles = (0,)
        elif _spec.mode in ("B", "S"):
            _cand_angles = (_spec.base_angle(p["id"]),)
        else:
            _cand_angles = (0, 90)
        for angle in _cand_angles:"""
    src = _replace_once(src, anchor_sh, rep_sh, "pipeline:shelf_pack")

    compile(src, str(path), "exec")
    path.write_text(src, encoding="utf-8")


def patch_sparrow_warm_py(root: Path) -> None:
    path = root / "solver" / "parity_i1" / "sparrow_warm.py"
    src = _norm(path.read_text(encoding="utf-8-sig"))

    anchor_imp = "from checker import check as judge  # noqa: E402\n"
    rep_imp = anchor_imp + """_BSZ_ROOT = ROOT.parent.parent
if str(_BSZ_ROOT) not in sys.path:
    sys.path.insert(0, str(_BSZ_ROOT))
from orientation import parse_orientation_spec as _bsz_parse_spec  # noqa: E402
"""
    src = _replace_once(src, anchor_imp, rep_imp, "sparrow_warm:imports")

    anchor_inst = """def instance_doc(data, n):
    items = []
    for idx, p in enumerate(data['pieces']):
        if 'radius' in p:
            rot = {'mode': 'discrete', 'angles': [0.0]}
        elif ROT_STEP:
            rot = {'mode': 'stepped', 'step': float(ROT_STEP)}
        else:
            rot = {'mode': 'continuous'}"""
    rep_inst = """def instance_doc(data, n):
    _spec = _bsz_parse_spec(data)
    items = []
    for idx, p in enumerate(data['pieces']):
        if 'radius' in p:
            rot = {'mode': 'discrete', 'angles': [0.0]}
        elif _spec.mode == 'B':
            rot = {'mode': 'discrete', 'angles': [_spec.base_angle(p['id'])]}
        elif _spec.mode == 'S':
            rot = {'mode': 'discrete', 'angles': [_spec.base_angle(p['id']), _spec.rev_angle(p['id'])]}
        elif ROT_STEP:
            rot = {'mode': 'stepped', 'step': float(ROT_STEP)}
        else:
            rot = {'mode': 'continuous'}"""
    src = _replace_once(src, anchor_inst, rep_inst, "sparrow_warm:instance_doc")

    anchor_app = """    for idx, p in enumerate(data['pieces']):
        poly = np.asarray(core.shape_polygon(p), dtype=float)
        best = None
        for angle in ((0.0,) if 'radius' in p else ((0.0, 90.0) if not ROT_STEP or 90.0 % ROT_STEP == 0 else (0.0,))):"""
    rep_app = """    _spec = _bsz_parse_spec(data)
    for idx, p in enumerate(data['pieces']):
        poly = np.asarray(core.shape_polygon(p), dtype=float)
        best = None
        if 'radius' in p:
            _angles = (0.0,)
        elif _spec.mode in ('B', 'S'):
            _angles = (_spec.base_angle(p['id']),)
        else:
            _angles = (0.0, 90.0) if not ROT_STEP or 90.0 % ROT_STEP == 0 else (0.0,)
        for angle in _angles:"""
    src = _replace_once(src, anchor_app, rep_app, "sparrow_warm:append_kit")

    compile(src, str(path), "exec")
    path.write_text(src, encoding="utf-8")


def patch_parity_py(root: Path) -> None:
    path = root / "solver" / "parity_i1" / "parity.py"
    src = _norm(path.read_text(encoding="utf-8-sig"))

    anchor_imp = "core, judge = sw.core, sw.judge\n"
    rep_imp = anchor_imp + """_BSZ_ROOT = ROOT.parent.parent
if str(_BSZ_ROOT) not in sys.path:
    sys.path.insert(0, str(_BSZ_ROOT))
import bsz_checker  # noqa: E402
from orientation import parse_orientation_spec as _bsz_parse_spec  # noqa: E402
"""
    src = _replace_once(src, anchor_imp, rep_imp, "parity:imports")

    # Hard BSZ gate on check_with_margin (protects every block, composition, C3, world2, jitter!)
    anchor_cwm = """def check_with_margin(data: dict[str, Any], output: dict[str, Any], required_margin: float = 1.0001) -> tuple[bool, dict[str, Any], dict[str, Any]]:
    \"\"\"Run unchanged checker and margin audit (>= 1.0001 mm).\"\"\"
    try:
        verdict = judge(data, output)"""
    rep_cwm = """def check_with_margin(data: dict[str, Any], output: dict[str, Any], required_margin: float = 1.0001) -> tuple[bool, dict[str, Any], dict[str, Any]]:
    \"\"\"Run BSZ-aware checker and margin audit (>= 1.0001 mm).\"\"\"
    try:
        verdict = bsz_checker.check_bsz(data, output)"""
    src = _replace_once(src, anchor_cwm, rep_cwm, "parity:check_with_margin")

    # Disable 180-deg block flips in optimize_order_and_orient when allow_flip=False (Mode B)
    anchor_opt = """def optimize_order_and_orient(
    type_counts: list[int],
    variants: list[dict[str, Any]],
) -> list[tuple[int, int]]:"""
    rep_opt = """def optimize_order_and_orient(
    type_counts: list[int],
    variants: list[dict[str, Any]],
    allow_flip: bool = True,
) -> list[tuple[int, int]]:"""
    src = _replace_once(src, anchor_opt, rep_opt, "parity:optimize_sig")

    anchor_base = """        # Base layer: place 1st block at x = 0.0
        for t in range(n_types):
            if type_counts[t] == 0:
                continue
            used = tuple(1 if i == t else 0 for i in range(n_types))
            for o in (0, 1):"""
    rep_base = """        _orient_pool = (0, 1) if allow_flip else (0,)
        # Base layer: place 1st block at x = 0.0
        for t in range(n_types):
            if type_counts[t] == 0:
                continue
            used = tuple(1 if i == t else 0 for i in range(n_types))
            for o in _orient_pool:"""
    src = _replace_once(src, anchor_base, rep_base, "parity:dp_base")

    anchor_step = """                    new_used = used[:t_next] + (used[t_next] + 1,) + used[t_next + 1 :]
                    for o_next in (0, 1):"""
    rep_step = """                    new_used = used[:t_next] + (used[t_next] + 1,) + used[t_next + 1 :]
                    for o_next in _orient_pool:"""
    src = _replace_once(src, anchor_step, rep_step, "parity:dp_step")

    anchor_greedy = """    for start_t in avail_types:
        for start_o in (0, 1):
            rem = list(type_counts)
            rem[start_t] -= 1
            seq = [(start_t, start_o)]
            cum_right = variants[start_t]["right"][start_o].copy()
            cur_end = variants[start_t]["length"]

            for _ in range(total_m - 1):
                best_cand = None
                best_score = (math.inf, math.inf)
                for t in avail_types:
                    if rem[t] <= 0:
                        continue
                    for o in (0, 1):"""
    rep_greedy = """    _orient_pool = (0, 1) if allow_flip else (0,)
    for start_t in avail_types:
        for start_o in _orient_pool:
            rem = list(type_counts)
            rem[start_t] -= 1
            seq = [(start_t, start_o)]
            cum_right = variants[start_t]["right"][start_o].copy()
            cur_end = variants[start_t]["length"]

            for _ in range(total_m - 1):
                best_cand = None
                best_score = (math.inf, math.inf)
                for t in avail_types:
                    if rem[t] <= 0:
                        continue
                    for o in _orient_pool:"""
    src = _replace_once(src, anchor_greedy, rep_greedy, "parity:greedy")

    anchor_c2 = "    order_seq = optimize_order_and_orient(counts, variants)\n"
    rep_c2 = "    order_seq = optimize_order_and_orient(counts, variants, allow_flip=_bsz_parse_spec(data).allow_block_flip_180)\n"
    src = _replace_once(src, anchor_c2, rep_c2, "parity:compose_c2")

    compile(src, str(path), "exec")
    path.write_text(src, encoding="utf-8")


def patch_parity_i1_py(root: Path) -> None:
    path = root / "solver" / "parity_i1" / "parity_i1.py"
    src = _norm(path.read_text(encoding="utf-8-sig"))

    # 1. Imports + active data context for Sparrow boundary codec
    anchor_imp = "core, judge = sw.core, sw.judge\n"
    rep_imp = anchor_imp + """_BSZ_ROOT = ROOT.parent.parent
if str(_BSZ_ROOT) not in sys.path:
    sys.path.insert(0, str(_BSZ_ROOT))
from orientation import (  # noqa: E402
    decode_sparrow_result_bsz as _bsz_decode_sparrow,
    encode_sparrow_doc_bsz as _bsz_encode_sparrow,
    parse_orientation_spec as _bsz_parse_spec,
)
_BSZ_ACTIVE_DATA: dict[str, Any] | None = None
"""
    src = _replace_once(src, anchor_imp, rep_imp, "parity_i1:imports")

    # 2. BSZ-aware piece_fits_sheet / all_pieces_fit_sheet
    anchor_fit = """def piece_fits_sheet(piece: dict[str, Any], L: float, W: float, tol: float = 1e-6) -> bool:
    \"\"\"Return True iff piece fits inside L x W at some integer rotation in 0..179 deg (step 1 deg).\"\"\"
    if "radius" in piece:
        return 2.0 * float(piece["radius"]) <= min(float(L), float(W)) + tol
    verts = np.asarray(piece["vertices"], dtype=float)
    if verts.ndim != 2 or verts.shape[0] < 3:
        return False
    angles = np.deg2rad(np.arange(180, dtype=float))
    c = np.cos(angles)
    s = np.sin(angles)
    xs = np.outer(c, verts[:, 0]) - np.outer(s, verts[:, 1])
    ys = np.outer(s, verts[:, 0]) + np.outer(c, verts[:, 1])
    widths = xs.max(axis=1) - xs.min(axis=1)
    heights = ys.max(axis=1) - ys.min(axis=1)
    return bool(np.any((widths <= float(L) + tol) & (heights <= float(W) + tol)))


def all_pieces_fit_sheet(data: dict[str, Any]) -> tuple[bool, list[str]]:
    \"\"\"Check every piece type in data fits sheet L x W; return (all_fit, unplaceable_ids).\"\"\"
    L = float(data["L"])
    W = float(data["W"])
    bad: list[str] = []
    for p in data.get("pieces", []):
        if not piece_fits_sheet(p, L, W):
            bad.append(str(p.get("id", "?")))
    return len(bad) == 0, bad"""
    rep_fit = """def piece_fits_sheet(
    piece: dict[str, Any],
    L: float,
    W: float,
    tol: float = 1e-6,
    allowed_angles: list[float] | None = None,
) -> bool:
    \"\"\"Return True iff piece fits inside L x W under its allowed rotation set.\"\"\"
    if "radius" in piece:
        return 2.0 * float(piece["radius"]) <= min(float(L), float(W)) + tol
    verts = np.asarray(piece["vertices"], dtype=float)
    if verts.ndim != 2 or verts.shape[0] < 3:
        return False
    if allowed_angles is not None:
        angles = np.deg2rad(np.asarray(allowed_angles, dtype=float))
    else:
        angles = np.deg2rad(np.arange(180, dtype=float))
    c = np.cos(angles)
    s = np.sin(angles)
    xs = np.outer(c, verts[:, 0]) - np.outer(s, verts[:, 1])
    ys = np.outer(s, verts[:, 0]) + np.outer(c, verts[:, 1])
    widths = xs.max(axis=1) - xs.min(axis=1)
    heights = ys.max(axis=1) - ys.min(axis=1)
    return bool(np.any((widths <= float(L) + tol) & (heights <= float(W) + tol)))


def all_pieces_fit_sheet(data: dict[str, Any]) -> tuple[bool, list[str]]:
    \"\"\"Check every piece type in data fits sheet L x W under B/S/Z rules.\"\"\"
    L = float(data["L"])
    W = float(data["W"])
    spec = _bsz_parse_spec(data)
    bad: list[str] = []
    for p in data.get("pieces", []):
        pid = str(p.get("id", "?"))
        if not piece_fits_sheet(p, L, W, allowed_angles=spec.allowed_angles(pid)):
            bad.append(pid)
    return len(bad) == 0, bad"""
    src = _replace_once(src, anchor_fit, rep_fit, "parity_i1:piece_fits")

    # 3. BSZ-aware outer proxy doc
    anchor_px = """        else:
            if sw.ROT_STEP:
                rot = {"mode": "stepped", "step": float(sw.ROT_STEP)}
            else:
                rot = {"mode": "continuous"}"""
    rep_px = """        else:
            _px_spec = _bsz_parse_spec(data)
            if _px_spec.mode == "B":
                rot = {"mode": "discrete", "angles": [_px_spec.base_angle(p["id"])]}
            elif _px_spec.mode == "S":
                rot = {"mode": "discrete", "angles": [_px_spec.base_angle(p["id"]), _px_spec.rev_angle(p["id"])]}
            elif sw.ROT_STEP:
                rot = {"mode": "stepped", "step": float(sw.ROT_STEP)}
            else:
                rot = {"mode": "continuous"}"""
    src = _replace_once(src, anchor_px, rep_px, "parity_i1:proxy_doc")

    # 4. Transparent Sparrow boundary codec inside run_sparrow_deadline
    anchor_rsd_in = """    folder.mkdir(parents=True, exist_ok=True)
    (folder / "input.json").write_text(json.dumps(doc), encoding="utf-8")"""
    rep_rsd_in = """    folder.mkdir(parents=True, exist_ok=True)
    _bsz_split_used = False
    _doc_to_run = doc
    if _BSZ_ACTIVE_DATA is not None:
        _doc_to_run, _bsz_split_used = _bsz_encode_sparrow(doc, _BSZ_ACTIVE_DATA)
    (folder / "input.json").write_text(json.dumps(_doc_to_run), encoding="utf-8")"""
    src = _replace_once(src, anchor_rsd_in, rep_rsd_in, "parity_i1:rsd_encode")

    anchor_rsd_out = """    if out_file.exists() and not hard_killed:
        try:
            result = st.unnest(json.loads(out_file.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            result = None"""
    rep_rsd_out = """    if out_file.exists() and not hard_killed:
        try:
            result = st.unnest(json.loads(out_file.read_text(encoding="utf-8")))
            if _bsz_split_used and _BSZ_ACTIVE_DATA is not None:
                result = _bsz_decode_sparrow(result, _BSZ_ACTIVE_DATA, True)
        except (OSError, ValueError):
            result = None"""
    src = _replace_once(src, anchor_rsd_out, rep_rsd_out, "parity_i1:rsd_decode")

    # 5. Proportional deadline scaling for budget > 125s (e.g. 300s Finals) while keeping 120s identical
    anchor_dl = """    if use_i1c:
        internal_budget = min(FINAL_HARD_END_S, b - 2.0) if b > FINAL_HARD_END_S else b
        c3_cap = min(C3_HARD_END_S, internal_budget - 4.0) if internal_budget >= 15.0 else internal_budget * 0.8
        hard_deadline = start + internal_budget
        work_deadline = start + c3_cap"""
    rep_dl = """    if use_i1c:
        if b > 125.0:
            internal_budget = b - 13.0
            c3_cap = internal_budget - 4.0
        else:
            internal_budget = min(FINAL_HARD_END_S, b - 2.0) if b > FINAL_HARD_END_S else b
            c3_cap = min(C3_HARD_END_S, internal_budget - 4.0) if internal_budget >= 15.0 else internal_budget * 0.8
        hard_deadline = start + internal_budget
        work_deadline = start + c3_cap"""
    src = _replace_once(src, anchor_dl, rep_dl, "parity_i1:compute_deadlines")

    anchor_c1cap = "    c1_cap = 60.0 if use_i1c else min(60.0, internal_budget * 0.57)\n"
    rep_c1cap = "    c1_cap = (internal_budget * 0.52 if b > 125.0 else 60.0) if use_i1c else min(60.0, internal_budget * 0.57)\n"
    src = _replace_once(src, anchor_c1cap, rep_c1cap, "parity_i1:c1_cap")

    # 6. Set _BSZ_ACTIVE_DATA in _solve_core + guard legacy fallback & smallkit_pair180 under B/S
    anchor_core_start = """    start = time.perf_counter()
    internal_budget, hard_deadline, work_deadline, c1_target_end = compute_deadlines(start, budget, use_i1c=use_i1c)"""
    rep_core_start = """    global _BSZ_ACTIVE_DATA
    _BSZ_ACTIVE_DATA = data
    _bsz_spec = _bsz_parse_spec(data)
    start = time.perf_counter()
    internal_budget, hard_deadline, work_deadline, c1_target_end = compute_deadlines(start, budget, use_i1c=use_i1c)"""
    src = _replace_once(src, anchor_core_start, rep_core_start, "parity_i1:solve_core_start")

    anchor_leg = """    def _invoke_legacy(tag: str) -> None:
        nonlocal legacy_fallback_ran
        if legacy_fallback_ran:
            return"""
    rep_leg = """    def _invoke_legacy(tag: str) -> None:
        nonlocal legacy_fallback_ran
        if legacy_fallback_ran or _bsz_spec.mode in ("B", "S"):
            return"""
    src = _replace_once(src, anchor_leg, rep_leg, "parity_i1:legacy_guard")

    anchor_sk = '            if smallkit_used and len(data["pieces"]) == 1 and work_deadline - time.perf_counter() >= 3.0:'
    rep_sk = '            if _bsz_spec.mode == "Z" and smallkit_used and len(data["pieces"]) == 1 and work_deadline - time.perf_counter() >= 3.0:'
    src = _replace_once(src, anchor_sk, rep_sk, "parity_i1:smallkit_guard")

    # 7. Scale world2 seam-release window & cap under 300s profile (60-80s per README)
    anchor_w2 = "                        world2_end = min(time.perf_counter() + 23.0, work_deadline - 24.0)"
    rep_w2 = '                        _w2_cap = 72.0 if os.environ.get("BOLT_PROFILE", "").lower() in ("300s", "300", "finals") else 23.0\n                        world2_end = min(time.perf_counter() + _w2_cap, work_deadline - 24.0)'
    src = _replace_once(src, anchor_w2, rep_w2, "parity_i1:world2_cap")

    # 8. Tighten I1D_SEP under 300s profile (Z only; keep >= 1.005 under B/S where rotational jitter is disabled)
    anchor_sep = "I1D_SEP = 1.005\n"
    rep_sep = 'I1D_SEP = 1.003 if (os.environ.get("BOLT_PROFILE", "").lower() in ("300s", "300", "finals") and os.environ.get("BOLT_MODE", "Z").upper() == "Z") else 1.005\n'
    src = _replace_once(src, anchor_sep, rep_sep, "parity_i1:i1d_sep")

    # 8b. Disable rotational safety.micro_jitter under strict orientation modes B and S
    anchor_jit1 = "    # If checker valid (gap >= 1.0000) but margin < 1.0001, call safety.micro_jitter\n    if v0.get(\"valid\") and int(v0.get(\"n\", 0)) >= target_n:"
    rep_jit1 = '    # If checker valid (gap >= 1.0000) but margin < 1.0001, call safety.micro_jitter (Z mode only)\n    if v0.get("valid") and int(v0.get("n", 0)) >= target_n and _bsz_parse_spec(data).mode == "Z":'
    src = _replace_once(src, anchor_jit1, rep_jit1, "parity_i1:jitter_cand_guard")

    anchor_jit2 = '    if src not in ("baseline", "legacy_fallback", "sparrow_check_fallback", "timed_original_default") and best.get("placements") and time.perf_counter() < hard_deadline - 1.5:'
    rep_jit2 = '    if _bsz_spec.mode == "Z" and src not in ("baseline", "legacy_fallback", "sparrow_check_fallback", "timed_original_default") and best.get("placements") and time.perf_counter() < hard_deadline - 1.5:'
    src = _replace_once(src, anchor_jit2, rep_jit2, "parity_i1:jitter_final_guard")

    anchor_ret = "    return best, meta\n\n\ndef solve("
    rep_ret = """    if out_p is not None and locals().get("n_n1") == best_n + 1 and locals().get("p_n1"):
        try:
            _cand_p = out_p.with_suffix(".n1_cand.json")
            _cand_p.write_text(
                json.dumps(
                    {
                        "target": int(n_n1),
                        "length": float(len_n1),
                        "items": p_n1,
                        "source": "2A_" + str(locals().get("m_n1", "blocks")),
                    },
                    default=float,
                ),
                encoding="utf-8",
            )
        except OSError:
            pass
    return best, meta


def solve("""
    src = _replace_once(src, anchor_ret, rep_ret, "parity_i1:export_n1_cand")

    compile(src, str(path), "exec")
    path.write_text(src, encoding="utf-8")


def patch_world2_py(root: Path) -> None:
    path = root / "solver" / "parity_i1" / "world2.py"
    src = _norm(path.read_text(encoding="utf-8-sig"))

    anchor_imp = "import math\nimport time\n"
    rep_imp = "import math\nimport os\nimport time\n"
    src = _replace_once(src, anchor_imp, rep_imp, "world2:imports")

    anchor_ex = "    if excess <= .01+1e-12 or excess > .06+1e-12:"
    rep_ex = '    _max_ex = .08 if os.environ.get("BOLT_PROFILE", "").lower() in ("300s", "300", "finals") else .06\n    if excess <= .01+1e-12 or excess > _max_ex+1e-12:'
    src = _replace_once(src, anchor_ex, rep_ex, "world2:max_excess")

    anchor_sec = "    seconds = min(22., deadline-time.perf_counter()-1.0)"
    rep_sec = '    _cap = 70. if os.environ.get("BOLT_PROFILE", "").lower() in ("300s", "300", "finals") else 22.\n    seconds = min(_cap, deadline-time.perf_counter()-1.0)'
    src = _replace_once(src, anchor_sec, rep_sec, "world2:seconds_cap")

    compile(src, str(path), "exec")
    path.write_text(src, encoding="utf-8")


def apply_all_patches(assembled_root: Path) -> None:
    """Apply all Branch 2A BSZ & 300s patches inside `assembled_root`."""
    patch_pipeline_py(assembled_root)
    patch_sparrow_warm_py(assembled_root)
    patch_parity_py(assembled_root)
    patch_parity_i1_py(assembled_root)
    patch_world2_py(assembled_root)
