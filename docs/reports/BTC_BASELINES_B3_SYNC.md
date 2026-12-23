# B3 BTC baseline update — 20/12/2026

Updated Google Docs B3 and the checked PDF, without changing EDA, existing benchmark scores or solver defaults. B3.3 now shows PackingSolver upstream + complete-set target adapter77,17% and frozenG281,79% in the BTC1000 column. Body text records17.842/18.952 kits and same-runner pairing, seed42,3CPUs,120s per method.

PackingSolver is the early-stage engine, before NestBench was completed; the new run covers BTC1000 only. The4.100 NestBench inputs were not run with the upstream engine. Unmeasured cells remain dashes. Historical DEV40 is labeled as the integrated PackingSolver-based solver to distinguish it from the new native-engine adapter. The limitation paragraph was adjusted to remove the obsolete claim that PackingSolver evidence only covers40 cases; it still distinguishes the missing paired BOLT/external-solvers comparison on diverse inputs.

## Evidence and verification

- [Rows/metadata/method](../../results/ps_g2_btc1000/README.md):2.000 accepted rows,1.000 unique paired inputs,120 shards,6 runs; zero crashes/timeouts; G2−PS:+1.110 kits,744/254/2 wins/ties/losses.
- `python results/ps_g2_btc1000/verify.py`: PASS, all input hashes, pairing, score arithmetic, checker hash and frozen harness hashes checked.
- `python experiments/ps_g2_btc1000/run.py --verify-only`: PASS,45 G2 files and3 harness files. No local solver run.
- Docs text compared with its pre-edit revision: only four requested spans changed. EDA text and all of section4.2, including the5100 score table, remain exact. Only two B3 images replaced, preserving both sizes. Other Docs images and styles untouched.
- [Current PDF](../proposal/ITHackathon_5100.pdf):48 pages, no blank page or text beyond page bounds. Viewed pages6,8,39 after export: updated tables/captions fit, no overlap. New baseline rows were not added to BOLT's total.
- Current editable figures, including the preceding authorized wording/CI/geometry corrections, are in [proposal/figures](../proposal/figures/README.md). The PDF also includes those previously approved edits; the old LaTeX source/PDF remain clearly labeled historical.

## Files and commands

Touched README.md, docs/DEVELOPMENT.md, docs/proposal/{README.md,ITHackathon_5100.pdf,figures/*}, this report, results/ps_g2_btc1000/* and experiments/ps_g2_btc1000/*. Reproduction scripts and the exact measured adapter are separate from solver/ and checker/.

Commands: scoped git status/log/remote/worktree/fetch/diff checks; read-only source/report reads; Python packaging, row verification, manifest verification and figure rendering; GoogleDocs revision-controlled replaceAllText and two scoped image replacements; native PDF export and rendered-page review. Full paired benchmark was already complete before this editorial task. No extra NestBench run, no algorithm/default change, no force-push or history rewrite.
