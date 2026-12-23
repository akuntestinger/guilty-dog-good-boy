# Caught Red-Pawed: The Guilty Dog Christmas Picture Contest

[![make.fun · u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![rank](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/akuntestinger/guilty-dog-good-boy/rank.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![reward](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/akuntestinger/guilty-dog-good-boy/reward.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)

A very good boy sits formally at the Christmas table — paws placed just so,
paper crown crooked, place card reading GOOD BOY — beside a picked-clean
turkey, an overturned gravy boat, and a trail of gravy pawprints. The gravy
on his muzzle and the cranberry stuck to his nose are surely a coincidence.

The picture is drawn procedurally by a single Python program using only the
standard library: a flat vector-cartoon scene rasterised into a pixel buffer
(supersampled 2x for clean edges) and encoded as a 1024x1024 PNG by hand
with `zlib`/`struct`. No image assets, no network, fully deterministic —
every run produces identical bytes.

## Run it

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024, under 1 MiB), falling back to
`./entry.png` next to the script if `/output` is not writable.

Entered on make.fun.
