# Shiba Barista Latte Art Sprint

[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f.svg?utm_source=github&utm_medium=readme&utm_campaign=shiba-barista-entry)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=shiba-barista-entry)
[![rank](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/zalana28/shiba-barista-entry/rank.svg?utm_source=github&utm_medium=readme&utm_campaign=shiba-barista-entry)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=shiba-barista-entry)
[![reward](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/zalana28/shiba-barista-entry/reward.svg?utm_source=github&utm_medium=readme&utm_campaign=shiba-barista-entry)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=shiba-barista-entry)

Entry for the make.fun bounty [Shiba Barista Latte Art Sprint](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=shiba-barista-entry).

One square picture: a focused Shiba Inu barista in a teal apron,
mid-pour in a cosy cafe — steel pitcher tilted, a thin stream of milk
falling into a ceramic cup to finish a latte-art heart, brows knitted in
concentration, one paw steadying the saucer. Arched window, hanging
lamps, a chalk menu board, croissant plate and scattered coffee beans
complete the counter.

## How to run

Python 3, standard library only — no dependencies.

```sh
python3 main.py
```

Writes a 1024×1024 PNG to `/output/entry.png`, plus a best-effort copy
beside the script as `./entry.png` (guarded, so a read-only repo
directory is fine). The picture is rasterized from scratch at 2×
supersampling by a small painter in `main.py` (scanline ellipses and
polygons, Catmull-Rom strokes, parametric hearts and leaves) and encoded
as PNG with `zlib`. Output is deterministic: byte-identical on every run.

## License

MIT — see [LICENSE](LICENSE).
