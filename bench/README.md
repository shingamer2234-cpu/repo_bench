# Bench and verification

The four workflows retain their historical reference/angle/tuning/team modes.
They are not automatically promoted to the production default. Use the explicit
`dry_run=true` input to validate exactly one unlocked shard input and its CLI,
without launching any solve. The cleanup verification input of holdout_bench
runs only five fixed DEV BTC old-main/new pairs at seed42, matching available CPU affinity,120s each (solver threads3 unchanged).

`cleanup_plan.json` pins that small suite and old runtime Git blobs. The old
closure is retrieved through the same private repository contents API; no
checkout or download of the old7.4GB tree is needed. Locked IDs are rejected
before input content is read. `data/test_locked` remains sealed for evaluation.

`data/dev`, `data/val`, `data/test_locked` and `splits` retain canonical data and
metadata. `data/btc` is the original pinned BTC source, including metadata-known
locked IDs; its presence does not authorize evaluating them. The historical
full workflows can fetch the same pinned upstream dataset as before. Locked
cases are still refused by the harness. Vinh's vendored source is unchanged.

Experiments under ../experiments are reference code, not the default or a claim
that old external build caches/manifests remain runnable. Recover retired
artifacts from the base commit documented in ../docs/CLEANUP_LOG.md.
