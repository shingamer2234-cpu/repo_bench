"""Responsible-AI transparency metadata and third-party licenses (owner: SA-5).

`build_transparency()` returns a JSON-serialisable dict with English keys and Vietnamese labels (`*_vi`) for the UI:
what is automatic, what data is used, determinism, and what the human can override. `third_party_licenses()` reads
versions and license strings of the installed packages from importlib.metadata (plus the Rust components bundled
inside spyrrow, read from its SBOM when present).
"""
from __future__ import annotations

import importlib.metadata as md
import json
from pathlib import Path
from typing import Any

TRANSPARENCY_VERSION = 1

# Short, honest descriptions of every automatic step. `kind` separates AI/learned parts from classic algorithms.
_AUTOMATION = [
    {"key": "limit_proposal", "kind": "heuristic",
     "label_vi": "Äá» xuáº¥t giá»›i háº¡n (sá»‘ lá»›p, sá»‘ bá»™, chiá»u dÃ i bÃ n cáº¯t) khi ngÆ°á»i dÃ¹ng Ä‘á»ƒ trá»‘ng",
     "label_en": "Proposal of limits the user left empty (plies, sets, table length)",
     "note_vi": "GiÃ¡ trá»‹ ngÆ°á»i dÃ¹ng nháº­p luÃ´n Ä‘Æ°á»£c giá»¯ nguyÃªn; giÃ¡ trá»‹ Ä‘á» xuáº¥t hiá»ƒn thá»‹ kÃ¨m lÃ½ do.",
     "note_en": "User-entered values are always kept; proposed values are shown with a reason."},
    {"key": "surrogate_length_model", "kind": "statistical",
     "label_vi": "MÃ´ hÃ¬nh Æ°á»›c lÆ°á»£ng chiá»u dÃ i sÆ¡ Ä‘á»“ (thá»‘ng kÃª, tá»± hiá»‡u chá»‰nh tá»« cÃ¡c láº§n xáº¿p tháº­t trong cÃ¹ng láº§n cháº¡y)",
     "label_en": "Marker length estimator (statistical, calibrated from real nests in the same run only)",
     "note_vi": "KhÃ´ng dÃ¹ng dá»¯ liá»‡u huáº¥n luyá»‡n bÃªn ngoÃ i; chá»‰ há»c tá»« káº¿t quáº£ xáº¿p cá»§a chÃ­nh Ä‘Æ¡n hÃ ng nÃ y.",
     "note_en": "No external training data; it only learns from the nests of this very order."},
    {"key": "cutting_order_planning", "kind": "optimization",
     "label_vi": "Láº­p káº¿ hoáº¡ch cáº¯t: sinh cÃ¡c tá»‰ lá»‡ sÆ¡ Ä‘á»“ vÃ  giáº£i bÃ i toÃ¡n sá»‘ nguyÃªn chÃ­nh xÃ¡c (HiGHS MILP)",
     "label_en": "Cutting order planning: marker ratios + exact integer program (HiGHS MILP)",
     "note_vi": "Nhiá»u chiáº¿n lÆ°á»£c khÃ¡c nhau cho ra nhiá»u phÆ°Æ¡ng Ã¡n; má»i phÆ°Æ¡ng Ã¡n Ä‘á»u cáº¯t Ä‘Ãºng sá»‘ lÆ°á»£ng Ä‘áº·t hÃ ng.",
     "note_en": "Several strategies give several plans; every plan cuts exactly the ordered quantities."},
    {"key": "marker_nesting", "kind": "optimization",
     "label_vi": "Xáº¿p chi tiáº¿t lÃªn sÆ¡ Ä‘á»“ báº±ng heuristic/metaheuristic (spyrrow: sparrow + jagua-rs)",
     "label_en": "Marker nesting with a heuristic/metaheuristic (spyrrow: sparrow + jagua-rs)",
     "note_vi": "Chá»‰ dÃ¹ng gÃ³c 0Â° vÃ  180Â°, khÃ´ng láº­t gÆ°Æ¡ng; khi xáº¿p lá»—i sáº½ dÃ¹ng bá»™ xáº¿p dá»± phÃ²ng luÃ´n há»£p lá»‡.",
     "note_en": "Angles 0 and 180 only, no mirroring; an always-valid fallback nester is used when nesting fails."},
    {"key": "feedback_replanning", "kind": "optimization",
     "label_vi": "Láº­p láº¡i káº¿ hoáº¡ch vá»›i chiá»u dÃ i sÆ¡ Ä‘á»“ tháº­t rá»“i chá»n phÆ°Æ¡ng Ã¡n tá»‘t nháº¥t",
     "label_en": "Re-planning with real marker lengths, then picking the best plan",
     "note_vi": "PhÆ°Æ¡ng Ã¡n Ä‘Æ°á»£c chá»n theo hiá»‡u suáº¥t sá»­ dá»¥ng váº£i cá»§a cáº£ Ä‘Æ¡n hÃ ng sau khi kiá»ƒm tra nghiÃªm ngáº·t.",
     "note_en": "The plan is chosen by order fabric efficiency after strict validation."},
    {"key": "strict_validation", "kind": "rule_based",
     "label_vi": "Kiá»ƒm tra há»£p lá»‡ nghiÃªm ngáº·t (khÃ´ng dá»±a vÃ o dung sai 0,01 mm) trÆ°á»›c khi xuáº¥t káº¿t quáº£",
     "label_en": "Strict validation (never relies on the 0.01 mm tolerance) before any result is shown",
     "note_vi": "Káº¿t quáº£ khÃ´ng há»£p lá»‡ khÃ´ng bao giá» Ä‘Æ°á»£c tráº£ vá» nhÆ° káº¿t quáº£ tá»‘t nháº¥t.",
     "note_en": "An invalid result is never returned as the best result."},
]

_DATA_USE = {
    "label_vi": "Dá»¯ liá»‡u sá»­ dá»¥ng",
    "label_en": "Data use",
    "inputs_vi": "Chá»‰ tá»‡p JSON Ä‘Æ¡n hÃ ng do ngÆ°á»i dÃ¹ng táº£i lÃªn (khá»• váº£i, sá»‘ lÆ°á»£ng theo cá»¡, Ä‘Æ°á»ng bao chi tiáº¿t) "
                 "vÃ  cÃ¡c giá»›i háº¡n ngÆ°á»i dÃ¹ng nháº­p.",
    "inputs_en": "Only the uploaded order JSON (fabric width, quantities per size, piece outlines) and the limits "
                 "typed by the user.",
    "results_computed_from_upload_only": True,
    "personal_data_stored": False,
    "personal_data_vi": "Há»‡ thá»‘ng khÃ´ng lÆ°u trá»¯ dá»¯ liá»‡u cÃ¡ nhÃ¢n vÃ  khÃ´ng gá»­i dá»¯ liá»‡u ra ngoÃ i.",
    "personal_data_en": "No personal data is stored and no data is sent out.",
    "network_calls": False,
    "external_training_data": False,
    "precomputed_per_dataset": False,
}

_DETERMINISM = {
    "label_vi": "TÃ­nh tÃ¡i láº­p",
    "label_en": "Reproducibility",
    "deterministic_seed": True,
    "note_vi": "CÃ¹ng dá»¯ liá»‡u, cÃ¹ng háº¡t giá»‘ng (seed) vÃ  cÃ¹ng cáº¥u hÃ¬nh thÃ¬ cho cÃ¹ng quy trÃ¬nh; "
               "káº¿t quáº£ cá»§a bá»™ xáº¿p Ä‘a luá»“ng phá»¥ thuá»™c thá»i gian cháº¡y nÃªn cÃ³ thá»ƒ chÃªnh nháº¹ giá»¯a cÃ¡c láº§n.",
    "note_en": "Same input, seed and configuration run the same procedure; the multi-threaded nester depends on "
               "wall-clock time, so results can differ slightly between runs.",
}

_HUMAN_CONTROL = {
    "label_vi": "Quyá»n kiá»ƒm soÃ¡t cá»§a con ngÆ°á»i",
    "label_en": "Human control",
    "can_override_limits": True,
    "can_lock_pieces": True,
    "can_set_piece_angles": True,
    "note_vi": "NgÆ°á»i dÃ¹ng cÃ³ thá»ƒ Ä‘áº·t giá»›i háº¡n, ghi Ä‘Ã¨ giÃ¡ trá»‹ Ä‘á» xuáº¥t, khÃ³a chi tiáº¿t rá»“i xáº¿p láº¡i pháº§n cÃ²n láº¡i, "
               "Ä‘áº·t gÃ³c 0Â°/180Â° cho tá»«ng chi tiáº¿t vÃ  chá»n phÆ°Æ¡ng Ã¡n khÃ¡c vá»›i phÆ°Æ¡ng Ã¡n Ä‘á» xuáº¥t.",
    "note_en": "The user can set limits, override proposed values, lock pieces and re-nest the rest, fix 0/180 "
               "angles per piece, and choose a plan other than the suggested one.",
}

# Rust components compiled into spyrrow: (name, version, license) used only when the SBOM is not readable.
_SPYRROW_BUNDLED_FALLBACK = (("sparrow", "0.3.0", "MIT"), ("jagua-rs", "2.0.0", "MPL-2.0"))


def _license_of(meta: Any) -> str:
    """One short license string from package metadata (never a full license text)."""
    expr = meta.get("License-Expression")
    if expr:
        return str(expr).strip()
    text = (meta.get("License") or "").strip()
    if 0 < len(text) <= 80:
        return text
    classes = [c.split("::")[-1].strip() for c in (meta.get_all("Classifier") or []) if c.startswith("License ::")]
    return "; ".join(c for c in classes if c and c != "OSI Approved")


def _license_file_title(dist: Any) -> str:
    """First line of a bundled LICENSE file (e.g. 'MIT License'), used when metadata has no license string."""
    try:
        for f in dist.files or []:
            if f.name.upper().startswith(("LICENSE", "LICENCE", "COPYING")):
                for line in Path(dist.locate_file(f)).read_text(encoding="utf-8", errors="replace").splitlines():
                    if line.strip():
                        return line.strip()[:80]
    except Exception:  # noqa: BLE001 - metadata is informational only
        pass
    return ""


def _spyrrow_bundled(dist: Any) -> list[tuple[str, str, str]]:
    """sparrow / jagua-rs (name, version, license) from spyrrow's CycloneDX SBOM when it ships one."""
    out: list[tuple[str, str, str]] = []
    try:
        for f in dist.files or []:
            if f.name.endswith(".cyclonedx.json"):
                doc = json.loads(Path(dist.locate_file(f)).read_text(encoding="utf-8"))
                for c in doc.get("components", []):
                    if c.get("name") in ("sparrow", "jagua-rs"):
                        lic = "; ".join(str(x.get("expression") or x.get("license", {}).get("id", ""))
                                        for x in c.get("licenses", [])) or "unknown"
                        out.append((c["name"], str(c.get("version", "")), lic))
    except Exception:  # noqa: BLE001
        out = []
    return out or list(_SPYRROW_BUNDLED_FALLBACK)


def third_party_licenses() -> list[dict[str, str]]:
    """Installed components with versions and licenses: spyrrow, numpy, scipy, shapely (importlib.metadata) plus
    HiGHS (inside scipy), sparrow and jagua-rs (inside spyrrow)."""
    out: list[dict[str, str]] = []
    spyrrow_dist = None
    scipy_ver = ""
    for name, role_en, role_vi in (
            ("spyrrow", "marker nesting engine (Rust: sparrow + jagua-rs)", "bá»™ xáº¿p sÆ¡ Ä‘á»“ (Rust: sparrow + jagua-rs)"),
            ("numpy", "numerical arrays", "tÃ­nh toÃ¡n máº£ng sá»‘"),
            ("scipy", "optimization (HiGHS MILP / LP)", "tá»‘i Æ°u hÃ³a (HiGHS MILP / LP)"),
            ("shapely", "geometry checks (overlap, bounds)", "kiá»ƒm tra hÃ¬nh há»c (chá»“ng láº¥n, biÃªn)")):
        try:
            dist = md.distribution(name)
            meta = dist.metadata
            lic = _license_of(meta) or _license_file_title(dist) or "unknown"
            version = dist.version
        except md.PackageNotFoundError:
            dist, lic, version = None, "not installed", ""
        if name == "spyrrow":
            spyrrow_dist = dist
        if name == "scipy":
            scipy_ver = version
        out.append({"name": name, "version": version, "license": lic, "role_en": role_en, "role_vi": role_vi,
                    "source": "importlib.metadata"})
    out.append({"name": "HiGHS", "version": f"bundled with scipy {scipy_ver}".strip(), "license": "MIT",
                "role_en": "exact MILP / LP solver", "role_vi": "bá»™ giáº£i MILP / LP chÃ­nh xÃ¡c",
                "source": "bundled in scipy"})
    for cname, cver, clic in (_spyrrow_bundled(spyrrow_dist) if spyrrow_dist is not None
                              else _SPYRROW_BUNDLED_FALLBACK):
        out.append({"name": cname, "version": cver, "license": clic,
                    "role_en": "strip-packing metaheuristic" if cname == "sparrow" else "collision-detection engine",
                    "role_vi": "metaheuristic xáº¿p dáº£i" if cname == "sparrow" else "bá»™ phÃ¡t hiá»‡n va cháº¡m",
                    "source": "bundled in spyrrow"})
    return out


def build_transparency(*, engine: dict[str, Any] | None = None, profile: str | None = None,
                       strategies: list[str] | None = None) -> dict[str, Any]:
    """What is automatic vs. deterministic, which data is used (only the uploaded JSON, no personal data), and the
    third-party components with versions and licenses. English keys, Vietnamese labels (`*_vi`)."""
    return {
        "version": TRANSPARENCY_VERSION,
        "title_vi": "Minh báº¡ch AI vÃ  nguá»“n dá»¯ liá»‡u",
        "title_en": "AI transparency and data sources",
        "summary_vi": "Káº¿ hoáº¡ch cáº¯t Ä‘Æ°á»£c tÃ­nh hoÃ n toÃ n tá»« tá»‡p Ä‘Æ¡n hÃ ng báº¡n táº£i lÃªn báº±ng thuáº­t toÃ¡n tá»‘i Æ°u "
                      "vÃ  heuristic; khÃ´ng cÃ³ mÃ´ hÃ¬nh AI sinh ná»™i dung vÃ  khÃ´ng cÃ³ dá»¯ liá»‡u cÃ¡ nhÃ¢n nÃ o Ä‘Æ°á»£c lÆ°u.",
        "summary_en": "The cutting plan is computed only from the uploaded order file with optimization algorithms "
                      "and heuristics; there is no generative AI model and no personal data is stored.",
        "automation": [dict(a) for a in _AUTOMATION],
        "data_use": dict(_DATA_USE),
        "determinism": dict(_DETERMINISM),
        "human_control": dict(_HUMAN_CONTROL),
        "profile": profile,
        "strategies": list(strategies) if strategies is not None else [],
        "engine": dict(engine) if engine else {},
        "third_party": third_party_licenses(),
    }

