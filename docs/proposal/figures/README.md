# Current algorithm figures

These PNG/SVG pairs match the current [proposal PDF](../ITHackathon_5100.pdf) and Google Doc. PNGs are the exact local images supplied to Docs. SVGs preserve editable vector geometry and text; B3 SVG viewports are cropped to the same figure bounds as the PNGs.

| File | Figure | Data or operation |
|---|---|---|
| pipeline01 | Sơ đồ 1 | Horizontal C1–C2–C3 / repeated-cell architecture; larger labels, shorter checkpoint labels; unchanged placements and routes |
| B3_1 | B3.1 | Historical DEV40 uses the integrated PackingSolver-based solver; C→W totals44.378→44.486 |
| B3_2 | B3.2 | Verified before/after totals; open-boundary labels; 4% plus stopping CI documented in caption |
| B3_3 | B3.3 | PS+target adapter77,17%, G281,79% on BTC1000; other cells unchanged |
| figure08 | 8 | Exact1,3° rotation: vertical projection63,00mm, bounding-box height1.562,62mm |
| figure14 | 14 | Linear excess scale; distinguish initial/final post-release thresholds1%/4% |
| figure16 | 16 | “Tinh chỉnh bố trí” terminology; original measured totals unchanged |
| figure24 | 24 | G2 label; original4100-case comparison values unchanged |

No EDA image was modified. The main BOLT score remains111.786 kits/5100 cases,72,57%; PS/G2 do not replace those rows or get added to that total. PackingSolver upstream was not run on NestBench4100; dashes remain unmeasured entries. See [paired baseline results](../../../results/ps_g2_btc1000/README.md) and [file hashes](SHA256.json).

The final wording pass enlarged secondary labels in B3.1–B3.3, Figure14 and Figure16, keeping their values, colors, panels and dimensions. Checkpoint labels in Sơ đồ1 were shortened to fit their existing boxes. [Verification report](../../reports/FINAL_WORDING_PDF_SYNC.md).
