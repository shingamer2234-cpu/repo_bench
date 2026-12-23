# Final wording and PDF synchronization

The current [proposal PDF](../proposal/ITHackathon_5100.pdf) is the 48-page Google Docs export downloaded by the user after the final scoped edits. No solver, checker, seed, benchmark row or default changed.

Changes in the owned sections:

- B2.3: separated the material-saving claim from the program's JSON export action so each sentence has the correct subject.
- Algorithm section2A, formerly page21: explicitly named the historical DEV40 comparator as the integrated PackingSolver-based version, matching B3.1.
- Section4.2: distinguished the earlier18,812-kit block baseline from G2, which includes the1% refinement step and scored18,952 kits in the new paired BTC1000 run.
- Section4.1: replaced the unsupported inference that a five-kit difference on31 cases falls within noise measured on another sample. The selection rationale now cites the observed subset results and deadline compliance.
- Started section4.2 on a new page and removed the forced break before Table3. The previous nearly empty page is gone; the results paragraph, table and distribution figure remain together.
- Enlarged secondary labels in B3.1–B3.3, Sơ đồ1 and Figures14/16. Kept the existing layout, arrows, placement geometry, colors, measured values and image dimensions; shortened checkpoint labels to fit existing boxes.

Checks executed:

- `python -B check_download.py`: PASS; downloaded PDF contains all four exact text replacements, six intended image replacements and the unchanged main scores; no empty pages or text outside page bounds.
- `python -B publish.py`: PASS; EDA pages10–17 render pixel-for-pixel identically to the previous committed PDF; current PNG/SVG pairs copied and SHA-256 manifest regenerated.
- `python -B results/hybrid/full5100/verify.py`: PASS;5,100 valid rows,180 paired rows and comparison totals verified. This reads saved results and does not run the solver.
- Visual inspection of all changed figure pages and the affected results-page sequence: captions remain with their figures; no clipped labels or overlapping text observed.

Touched publication files: `docs/proposal/ITHackathon_5100.pdf`, `docs/proposal/README.md`, `docs/proposal/figures/{B3_1,B3_2,B3_3,figure14,figure16,pipeline01}.{png,svg}`, `docs/proposal/figures/{README.md,SHA256.json}`, and this report. The local audit scripts and before/after snapshots remain outside the repository.

Preserved totals:111,786 kits /5,100 valid cases /72.57% mean coverage; BTC19,236 kits /83.02%. PS17,842 and G218,952 are separate baseline evaluations, not additions to the5,100-case total. Team information and EDA wording were outside this edit scope.
