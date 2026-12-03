# Day 4 · Analysis stage (`analyze.py`, Sabian)

The last stage of the pipeline ([`stages/analysis`](../../stages/analysis)): it reads `dwi.nii.gz`, `bvals` and `bvecs`
and writes `adc.nii.gz` + `metrics.json`. It also writes `d.nii.gz` and `f.nii.gz`, the segmented IVIM maps.

```bash
# in the container, from ~/team
OMP_NUM_THREADS=1 python3 day4/analysis/analyze.py --in day3/motion/output --out ~/data/team05_analysis
# optional: score the ADC against the motion-free truth (moved into the output's frame, see day3/motion/README.md)
#   --truth DIR_WITH_truth_dwi.nii.gz_AND_bvals  --truth-shift-mm -4.39
# optional: --mask placenta_mask.nii.gz (e.g. from qc_and_segment), --bmax 1000, --bmin-d 200, --no-floor-correction
```

## What it does, and why

| Step | Choice | Source |
|---|---|---|
| Noise | σ from the background outside the dilated mask, σ² = ⟨M²⟩/2 (Rayleigh) | Q10 A1 |
| Noise floor | every volume: √max(M² − 2σ², 0) | Day 3 recipe |
| Directions | arithmetic mean of the volumes of each b-value | Q2 (geometric means bias IVIM) |
| `adc.nii.gz` | weighted (S²) log-linear mono-exponential fit, b ≤ 1000, mm²/s, NaN outside the mask | Q9 lookup B09 |
| `d.nii.gz` | the same fit on b ≥ 200 | Q1, Q9 lookup B08 |
| `f.nii.gz` | segmented: f = 1 − S0(D fit) / S0(measured) | Q9 lookup B01–B03 |
| D\* | not fitted: test-retest error > 50% with almost every method | Q9 lookup B01 |
| Mask | `--mask`, or mean b0 > 10% of its maximum (the day3/shared rule), largest component | |

Literature: `Literature/Results/Q9/Q9_quick_lookup.md` and `Q10/Q10_SLR.md` (outside the repository).

## `metrics.json`

Fit setup (`b_values`, `adc_b_range`, `d_b_range`, `floor_correction`, `mask_source`, `mask_voxels`), noise
(`sigma_background`, `snr_b0`), the maps (`adc_/d_/f_` median, IQR, mean), fit quality (`adc_fit_r2_*`,
`adc_fit_fraction`, `adc_negative_fraction`, `f_out_of_0_1_fraction`), plausibility (`adc_in_tissue_range_fraction`
for 1.0–3.5 ×10⁻³ mm²/s, the placenta/fluid window) and `runtime_s`. With `--truth`, also `adc_bias_pct` (median
relative error), `adc_nrmse`, `adc_truth_slope` and `adc_truth_r2` (QIBA-style).

## Checks (3 Dec)

**Synthetic data** (D = 1.7 ×10⁻³, f = 0.30, D\* = 0.05, 3 directions, Rician noise):

| SNR | σ est (true) | D est | f est |
|---|---|---|---|
| 1000 | 0.10 (0.10) | 1.70 ×10⁻³ | 0.300 |
| 50 | 2.01 (2.00) | 1.70 ×10⁻³ | 0.300 |
| 20 | 5.02 (5.00) | 1.71 ×10⁻³ | 0.300 |

ADC comes out at 2.2 ×10⁻³, above D, as it should: it includes the perfusion signal.

**Day 3 pipeline output** (`day3/motion/output`, 50 volumes, 693 mask voxels): runtime 0.2 s, SNR_b0 53.
Against the motion-free truth (shifted −4.39 mm): ADC bias −1.2%, NRMSE 0.116, slope 0.93, R² 0.975 over 413 voxels.

## Limits

- **The Day 2 phantom has no molecular diffusion**, only in-plane flow, so its ADC is near 0 (median 4.6 ×10⁻⁵),
  34% of voxels are negative, and the mono-exponential R² is low (median 0.26). That is the phantom, not the fit;
  the plausibility metrics are meant for real placenta data.
- **One echo time assumed.** For multi-echo ZEBRA data, select one TE before running it (Q10 A3); averaging across
  TE mixes T2 into the ADC.
- σ from ⟨M²⟩/2 is exact for one-coil Rician noise only; real multi-coil noise is non-central χ (Day 3).
