# Night Shift Operator: Retro-Futuristic Mission Patch

![make.fun](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)
![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/shubings/makefun-mission-patch-20261217/rank.svg)
![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/shubings/makefun-mission-patch-20261217/reward.svg)

Competition: [the bounty page](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

A high-contrast retro-futuristic mission patch for an autonomous night-shift
AI operator: stitched cream rim, orange lettering ring reading NIGHT SHIFT /
AUTONOMOUS OPERATOR (set letter by letter along the arc, so the spelling is
exact), and a headset-wearing robot emblem with a beacon antenna, crescent
moon, orbit swoosh and retro horizon stripes. Deterministic PIL drawing at
2x, downscaled to 1024x1024; no network.

## Run

```bash
python3 main.py
```

Writes a 1024x1024 PNG to `$MAKEFUN_OUTPUT_DIR/entry.png` if set, otherwise
`/output/entry.png`, falling back to `./entry.png`. Requires Pillow.
