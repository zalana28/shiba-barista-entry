# Notes

- Bounty: u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f
  "Shiba Barista Latte Art Sprint", $2.03 pot, deadline 2026-12-26T08:02Z.
- Kit contract: program (main.py, python3) writes one image to
  /output/entry.png; gate = whole PNG/JPEG, <= 1 MiB, 1024x1024.
  main.py also writes a best-effort entry.png beside itself, guarded by
  try/except for read-only repo dirs.
- Approach: fresh stdlib-only rasterizer authored for this entry (2x
  supersampling, scanline spans, Catmull-Rom strokes), PNG via zlib.
  No PIL needed in the judge env.
- The gag: total concentration — pupils dropped to the cup, angled
  brows, tongue-free professional focus while the milk stream lands
  dead-centre on the latte heart.
- Scene: arched window with sill plant, hanging lamps, chalk menu board
  (cup icon, no lettering), shelf of cups, croissant plate, coffee beans.
- Verified: see detail JSON in the goal hidden_files (bytes + sha256,
  byte-identical rerun).
