# Final 90 paired cases

Exactly 90 formerly excluded BoundStress inputs, 9 per family. Git blob identities verified against original NestBench commit 9384dd4. Seed 42; 3 CPU; unchanged checker SHA256 532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b; 120 seconds per solver. One pair per runner, 45 G2-first and 45 BOLT-first, 15 paired jobs/account across six repositories, max-parallel 20.

First dispatch a was cancelled after the G2 results writer encountered duplicate seed metadata. Dispatch b removes only the duplicate metadata key; no solver/checker changes. All six b workflows completed successfully. Only b is included in final aggregates.

New 90: G2 2978 kits, BOLT 3234 kits (+256); both 90/90 valid.

Final BOLT: 5100/5100 valid; 111786 kits; mean coverage 72.56771335294118%. BTC unchanged: 19236 kits, 83.0176596%. BoundStress 1000 cases: 37978 kits, 77.9837459%.

Comparison on 4100 supplemental cases: G2 88264 kits; BOLT 92550 kits; +4286; win/tie/loss 1600/2286/214; mean coverage +3.73988343902439 percentage points.

Preserved 1000 BTC time-guard rows and 4010 original supplemental rows; appended exactly 90 BOLT rows. Historical 4010 paired comparison rows preserved and extended by 90 pairs. Original outputs unmodified. New BOLT uses frozen time-guard as in BTC confirmation; G2 uses original historical manifest.

Docs: updated B3 numerical figure, Figures 21/22, Table 4, affected captions and numerical paragraphs, source note. EDA and other algorithmic wording unchanged. Exported DOCS_5100.pdf (44 pages), visually checked pages 8 and 33-35. Table 4 total row still breaks onto next page, queued as proposed formatting correction pending wording/layout approval.

Commands: python -B missing90.py (prepare); --send (dispatch a then b after metadata correction); --status; --collect; python -B missing90_summary.py; python -B missing90pair42b/SUMMARY/figure21.py; figure22.py; b3_build.py; fitz PDF rendering and raw-row assertions. No local solver execution.
