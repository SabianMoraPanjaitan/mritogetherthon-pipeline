# Team 05: placenta diffusion MRI pipeline

MRI TogetherThon 2026 (30 November – 4 December), Team 05: Sabian, Benedictus, Argya, Jordan, Kazuki.

An end-to-end pipeline for placental diffusion (IVIM) MRI, built one stage a day: a diffusion-weighted EPI sequence, its simulation on a digital placenta, image reconstruction, motion correction, and IVIM maps (f, D, D\*). The stage contracts are in [`stages/`](stages) and in the [organisers' pipeline repository](https://github.com/mcencini/mritogetherthon-pipeline).

| Stage | Day | Folder | Status |
|---|---|---|---|
| Sequence | 1 | [`day1/`](day1) | ✅ done |
| Simulation + reconstruction | 2 | [`day2/`](day2) | ✅ done |
| Post-processing (motion correction) | 3 | `day3/` | to do |
| Analysis (IVIM maps, metrics) | 4 | `day4/` | to do |
| Full pipeline (`run_pipeline.sh`) | 5 | root | to do |

---

## Day 1 · Sequence

**Output:** [`day1/sequence/output/`](day1/sequence/output): `sequence.seq`, `bvals`, `bvecs`, as the [sequence contract](stages/sequence) asks.

### The b-values: what we measure

We chose 16 b-values from our literature review of placental IVIM: dense below 50 s/mm² for the fast blood signal (f, D\*), b = 0 as the reference, and a few up to 1000 s/mm² for tissue diffusion (D). Each b-value is applied along x, y and z (averaged later in the IVIM analysis), and at b = 750 s/mm² we add 6 non-collinear dual-gradient directions (`[1,±1,0]`, `[1,0,±1]`, `[0,1,±1]`, normalised) to form a 9-direction tensor shell, giving **52 volumes** in total. Why: every placental study in our review uses at least 3 orthogonal directions, and a diffusion tensor needs at least 6 non-collinear ones. FA inside the placenta is low (about 0.2–0.45; Javor et al., 2013; Hutter et al., 2021), while the uterine wall and the perfusion signal are more anisotropic (Slator et al., 2018, 2021). The extra shell lets us measure that instead of assuming it.

`0, 3, 5, 10, 20, 35, 50, 75, 100, 150, 200, 250, 350, 500, 750, 1000` s/mm²

![Our 16 b-values, bunched at the low end](docs/figures/day1_bvalues.png)

### The sequence: how the scanner measures it

A diffusion-weighted spin-echo EPI written in PyPulseq ([`day1/pulseq/level1_beginner.py`](day1/pulseq/level1_beginner.py), milestones 1–4), assembled into one multi-volume file by [`day1/sequence/make_sequence.py`](day1/sequence/make_sequence.py). We added a fat-saturation pulse before each excitation. Fat suppression is standard in body DWI, because fat stays bright at high b (it barely diffuses) and its chemical shift causes ghosting in EPI (Palombo et al., 2026). It is also used in fetal MRI protocols (Akram et al., 2026). We found no placental study that tests it directly.

| | |
|---|---|
| Volumes | 52: 1 × b = 0, 15 b-values × 3 orthogonal directions, + 6 non-collinear directions at b = 750 s/mm² (9-direction DTI shell) |
| Geometry | 1 slice, FOV 240 × 240 mm, 64 × 64, 3 mm |
| Fat sat | Gaussian 90° saturation pulse (`15 ms`, BW `200 Hz`, `−3.4 ppm` = `−217.1 Hz` at `B0 = 1.5 T`) + z spoiler (`+16.2 ms`/TR; `FAT_SAT = True`) |
| Timing | TE 46.5 ms (shortest that reaches b = 1000), TR 1.5 s (`83.2 ms` active + `1416.9 ms` delay), 2 dummy TRs first, 81.0 s in total |
| Readout | EPI, 30 % ramp sampling, partial Fourier 0.75, 3 navigators; every EPI line carries a `LIN` label (k-space line 47 … 0), read on Day 2 as `idx.kspace_encode_step_1` |
| Checks | organisers' `check_seq.py`: 23 of 24 passed (see dummy scans below) · `verify_volumes.py`: 52/52 volumes match `bvals`/`bvecs` · `check_tensor_design.py`: MD = 0.002 mm²/s, FA = 0.0 |

**Dummy scans (added on Day 2).** Two full TRs with RF and gradients but no readout come before the first volume. Without them, the first volume (our only b = 0) starts from full magnetisation, while every later volume only recovers to the T1 steady state: 1 − e^(−TR/T1) = 1 − e^(−1.5/1.65) ≈ 61 % in the placenta phantom. The Day 2 simulation showed this: b = 0 came out about 1.6× brighter than everything else, which an IVIM fit would read as a fake blood fraction of about 0.4. The dummy pulses are tagged `preparation` (and phase-shifted 180°, so PyPulseq stores them separately), so they are played but not counted as imaging excitations. The one failed organisers' check is the total-duration rule (81.0 s ≠ 52 × 1.5 s), which assumes no dummy scans. `make_sequence.py --dummy 0` builds the old version.

![One volume of the sequence: RF, readout, phase and slice gradients](docs/figures/day1_sequence_diagram.png)

*One volume (b = 1000 s/mm² along x): the 90° pulse, three navigator echoes, the two diffusion gradients around the 180° pulse, then the EPI readout.*

### Can we scan fewer b-values? (TADRED)

In [`day1/placenta_b_optimisation.ipynb`](day1/placenta_b_optimisation.ipynb) we simulated 5,000 voxels with known parameters and used TADRED to pick a shorter protocol.

- **ADC (D only), 4 b-values:** TADRED picked 350, 500, 750, 1000 and beat random and evenly spaced subsets (RMSE 9.1–9.5 vs 11.1 and 15.8 × 10⁻⁵ mm²/s; all 16: 7.3 × 10⁻⁵).
- **IVIM (f, D, D\*), 8 b-values:** TADRED picked 0, 10, 20, 200, 250, 350, 500, 750. With fair fitting limits, all 16 b-values remain best for f; TADRED's network gives the lowest D error.
- **Noise matters:** a network trained at SNR 30 holds up at SNR 15 but falls behind standard fits at SNR 50, so it should be trained at the SNR measured on the phantom.

![IVIM error for f, D and D* across protocols](docs/figures/day1_ivim_fair_comparison.png)

![Error at SNR 15, 30 and 50](docs/figures/day1_snr_stress_test.png)

The full protocol (52 volumes, 78 s) is our default. The 8-value TADRED design (22 volumes, 33 s) can be built by editing [`day1/sequence/protocol.txt`](day1/sequence/protocol.txt) and rerunning `make_sequence.py`.

### Run it

```bash
cd ~/team/day1/sequence
python make_sequence.py          # protocol.txt -> output/ (about 2 min)
python verify_volumes.py         # checks every volume's b-value and direction
python check_tensor_design.py    # sanity-checks DTI fit (MD, FA) on b = 0 + 750 shell
```

---

## Day 2 · Simulation and reconstruction

**Output:** [`day2/simulation/output/`](day2/simulation/output) `raw.mrd` (with the `sequence.seq`, `bvals`, `bvecs` it was made from) and [`day2/reconstruction/output/`](day2/reconstruction/output) `dwi.nii.gz`, as the [simulation](stages/simulation) and [reconstruction](stages/reconstruction) contracts ask.

### Simulation: [`make_raw.jl`](day2/simulation/make_raw.jl)

Our whole Day 1 sequence (52 volumes, 81 s) is simulated in KomaMRI as **one continuous scan** on the organisers' placenta phantom: the intervillous space (IVS, where the mother's blood flows; periodic flow, 1 s cycle) plus the static outer tissue, 65,295 spins. Running it as one scan keeps time and magnetisation going from volume to volume, as on a scanner. Each line is then labelled with its volume (`idx.repetition`, 0–51) and its k-space line (`idx.kspace_encode_step_1`, 0–47). About 9 min on one CPU thread. Breathing and fetal kicks are not included in this file (see Day 3).

### Reconstruction: [`reconstruct_dwi.py`](day2/reconstruction/reconstruct_dwi.py)

Per volume: skip the 3 navigator lines, regrid each ramp-sampled EPI line onto an even kx grid, place it at its ky row, leave the 16 unmeasured partial-Fourier rows at zero, 2D inverse FFT, magnitude. Output 64 × 64 × 1 × 52, in `bvals` order, all finite. It uses the trajectory stored in `raw.mrd`, or `--seq sequence.seq` plus the line labels if a file has none; several coils are combined by root-sum-of-squares. No ghost correction yet: our simulated scanner has no timing errors. It matches our notebook's Julia reconstruction to 1.7 × 10⁻⁷.

### What the simulation showed

In the IVS, signal as a percentage of b = 0 (final `dwi.nii.gz`):

| b (s/mm²) | x | y | z |
|---|---|---|---|
| 200 | 86.9 | 86.6 | 101.8 |
| 750 | 77.9 | 77.6 | 102.3 |
| 1000 | 75.8 | 75.1 | 102.5 |

- **Only flowing blood fades.** Static outer tissue stays at about 100 % at every b (slightly above, from partial-Fourier ringing next to the dimming IVS). The phantom has maternal flow but no ordinary tissue diffusion, so a fitted D will come out near 0.
- **Direction matters only in-plane vs through-plane.** The phantom is 2D: its flow moves at most 0.25 mm in z, so z gradients see no flow, while x and y agree. Averaging x, y and z (our Q2 plan) would dilute the blood fraction; for this phantom, average x and y only.
- **No rebound.** Hutchinson et al. (2025) predict that maternal flow makes the signal rise again near b ≈ 200 s/mm², and our 16 b-values bracket it (Q1). In the notebook we picked the fastest and slowest quarter of pixels from the phantom's own spin speeds and simulated all 16 b-values along x and y: the fast region fell steadily to about 27 % at b = 1000 and never rose again.
- **The first volume needs dummy scans** (see Day 1): before the fix, b = 3 already read 61 % of b = 0 in every direction; after it, z stays at about 102 %.
- Flow repeats every 1 s and TR is 1.5 s, so consecutive volumes catch two flow phases (about 3 % difference in mean IVS speed).

**Timing-error ghosts (Task 4; Josh, Kazuki).** A 3 µs gradient delay simulated with the ideal trajectory gave N/2 ghosts of 21–25 % of the signal, about 16.5 % after navigator correction.

**Region masks for comparisons (Josh).** IVS pixels (over 90 % IVS spins; high- and low-flow quartiles of the median spin speed over the 1 s cycle) and static pixels (over 90 % outer tissue), all taken from the phantom files, not from the images.

The working notebook is [`day2/simulation/day2_dwi_epi_simulation.ipynb`](day2/simulation/day2_dwi_epi_simulation.ipynb) (sections 1.6 and 2).

### Run it

```bash
cd ~/team/day2/simulation
cp ~/team/day1/sequence/output/{sequence.seq,bvals,bvecs} output/
julia --project=/opt/julia/env make_raw.jl output/sequence.seq output/bvals output/raw.mrd     # about 9 min
cd ../reconstruction
python reconstruct_dwi.py ../simulation/output/raw.mrd output/dwi.nii.gz --bvals ../simulation/output/bvals
```

## Day 3 · Post-processing

*To do.*

## Day 4 · Analysis

*To do.*

## Day 5 · Full pipeline

*To do: `run_pipeline.sh` at the root runs every stage end to end.*

---

*AI tools were used for the literature review and to help write the code. All cells were run and all results were checked by the team.*
