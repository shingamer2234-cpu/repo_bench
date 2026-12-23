# Frozen PS/G2 BTC1000 reproduction

Read [method, target adapter and results](../../results/ps_g2_btc1000/README.md). This directory preserves the exact `native_feasibility.py`, `paired_batch.py` and `runner.py` bytes used on Actions; `run.py` only assembles those files with the existing G2 manifest in a temporary folder. Solver/checker defaults remain unchanged.

Linux x86-64, Python 3.12, three CPUs. Install `requirements.lock.txt` and `threadpoolctl==3.6.0`, then:

```
python experiments/ps_g2_btc1000/run.py --verify-only
python experiments/ps_g2_btc1000/run.py --method PS --input bench/data/btc/set_000000.json --output ps.json
python experiments/ps_g2_btc1000/run.py --method G2 --input bench/data/btc/set_000000.json --output g2.json
python checker/checker.py --input bench/data/btc/set_000000.json --output ps.json
```

The 120-second outer deadline includes the wrapper/native calls, but independent grading runs after solver execution, just as in the saved benchmark. `paired_batch.py` was the Actions entry point and alternates execution order by case ID. Do not count failed smoke42a or smoke42b fixture results in the 2,000 full-run rows. Source licenses remain in [THIRD_PARTY.md](../../THIRD_PARTY.md).
