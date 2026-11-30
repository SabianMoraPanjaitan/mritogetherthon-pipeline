# Day 1 · sequence stage (Team A)

Writes the stage's three files, as [`stages/sequence`](../../stages/sequence) asks:
`output/sequence.seq`, `output/bvals`, `output/bvecs`.

```bash
cd ~/team/day1/sequence
python make_sequence.py        # protocol.txt -> output/  (~2 min), then the workshop checker
python verify_volumes.py       # every volume: b from the waveforms vs bvals/bvecs, REP label
```

## Who owns what

| File | Owner | What it is |
|---|---|---|
| `../pulseq/level1_beginner.py` | Team A | the DW-SE-EPI, all TODOs filled; milestones 1–4 pass `check_seq.py` |
| `protocol.txt` | Team B | one volume per row: `b x y z` |
| `make_sequence.py` | Team A | builds one volume per protocol row with `level1_beginner.main()` and joins them |
| `bmatrix.py`, `verify_volumes.py` | Team A | b-matrix of each volume from the gradient waveforms |

**Team B:** to change the b-values or directions, edit only `protocol.txt` and rerun
`make_sequence.py`. The default is the Q1 × Q2 design: 16 b-values × 3 orthogonal directions
= 46 volumes, 69 s.

## Current output

| | |
|---|---|
| Volumes | 46 (one b = 0, then 15 b-values × x, y, z), REP label = volume index |
| Geometry | 1 slice (day 2 phantom is 2D), FOV 240 × 240 mm, matrix 64 × 64, 3 mm |
| Timing | TE 46.5 ms (shortest that reaches b = 1000), TR 1.5 s, scan 69 s |
| Readout | EPI, ramp sampling 30 %, partial Fourier 0.75 (48 of 64 lines), 3 navigators |
| Checks | `check_seq.py`: 24 passed, 0 failed · `verify_volumes.py`: 46/46 volumes |

## Design notes

- **One TE for every volume:** the shortest TE at which the largest b in `protocol.txt` is
  reachable along every direction it lists. Found automatically from the level file's
  "minimum TE" errors.
- **Exact b on the slice axis:** the slice crushers are on z and add to a z diffusion gradient
  (cross-terms, up to +4 % here). `make_sequence.py` corrects the requested b until the b
  measured from all gradients matches `bvals` (within 0.2 %).
- **Directions** are in the sequence frame: x = readout, y = phase encoding, z = slice.
- **No acceleration.** Partial Fourier is 0.75; reconstruct it by zero filling, as the
  contract asks.
