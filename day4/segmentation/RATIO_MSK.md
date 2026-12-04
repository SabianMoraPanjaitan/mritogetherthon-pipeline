# Signal-ratio + MSK segmentation candidate

## Status

Exploratory candidate selected after comparing multiple methods on
the same Hannover scan. This is not independent validation.

Expert-reference Dice was 0.617. Graph Cut achieved 0.616:
these are effectively tied. This candidate was retained for its
higher recall, not a demonstrated meaningful Dice advantage.

The exported function exactly reproduced the notebook result:
13,360 voxels, zero differences.

## Method

1. Start with the existing three-feature KMeans candidate.
2. Use two features: b750/b0 signal ratio and MSK.
3. Fit RobustScaler and a two-component, full-covariance GMM
   on the one-voxel-eroded interior of the finite candidate.
4. Identify the component with the lower mean b750/b0 ratio.
5. Exclude candidate voxels whose membership probability for
   that component is at least 0.95.
6. Keep the largest 6-connected component.

No expert mask, manual seeds or manually selected locations
are used by the function.

Component membership is not a calibrated probability of placenta.

## Input preparation

Use the same voxel grid and corresponding anatomy for all arrays.

- Data: damaged Hannover scan copy, final QC applied.
- Excluded indices: 4, 7, 10, 20, 52, 55, 58, 93, 95.
- Signal ratio: TE117, average retained directions separately;
  Gaussian-smooth b750 and b0 signals with sigma=1 voxel,
  then divide b750 by b0.
- Ratio inputs: b0 volume 0; b750 volumes 84, 85, 86.
- MSK: shortest-TE reconstruction using b=0 and b>=200,
  with final QC; clip to [-3/7, 3], then smooth with sigma=1.
- Initial mask: the existing finite three-feature KMeans candidate.

The signal ratio uses no expert-derived threshold.

## Function and usage

`segment_ratio_msk.py` provides a downstream refinement function.
It does not load DWI, reconstruct MSK, generate the KMeans candidate,
or implement the complete `segment(f, body)` interface.

From a folder where the module is importable:

```python
import json
from segment_ratio_msk import segment_ratio_msk

with open("segment_ratio_msk_settings.json") as fh:
    settings = json.load(fh)

mask = segment_ratio_msk(
    ratio,
    msk_map,
    initial_mask,
    model_settings=settings["model_settings"],
    exclusion_probability=settings["exclusion_probability"],
)
```

The three input arrays must already be prepared.
The initial mask is converted to boolean; boolean and 0/1 integer
masks are supported. The output is boolean.
The caller must check image geometry; this array-level function
does not inspect NIfTI affines.

Dependencies: NumPy, SciPy, scikit-learn.
Versions and the exported module checksum are recorded in settings.
PyMaxflow is not required for this candidate.

Full pipeline integration has not been tested.

## Accuracy on this scan

| Metric | Result |
|---|---:|
| Mask volume | 855.040 mL |
| Reference volume | 625.344 mL |
| Expert Dice | 0.617 |
| Precision | 0.534 |
| Recall | 0.730 |
| Extra tissue (FP) | 398.336 mL |
| Missed placenta (FN) | 168.640 mL |
| Mean surface distance | 6.611 mm |
| HD95 | 16.000 mm |
| Connected components | 1 |

Distances use the existing notebook implementation.

The earlier four-feature GMM had Dice 0.523, FP 614.144 mL,
and FN 186.304 mL. Both FP and FN decreased with this candidate.
Substantial errors nevertheless remain.

The ranking CSV contains eight candidates. A subsequent
candidate-depth feature trial gave Dice 0.6161, FP 345.408 mL
and FN 193.216 mL; it was not selected over the depth-free version.

## Sensitivity tests

Agreement Dice compares variants with this candidate's baseline,
not with the expert mask.

| Change | Agreement Dice | Volume mL |
|---|---:|---:|
| Exclusion-GMM seed 1 | 0.999963 | approximately 855.0 |
| Exclusion-GMM seed 2 | 0.999963 | approximately 855.0 |
| Exclusion-GMM seed 3 | 1.000000 | approximately 855.0 |
| Signal threshold -10% | 0.993326 | 861.504 |
| Signal threshold +10% | 0.981040 | 825.984 |
| No QC, matching inputs | 0.864492 | approximately 993.5 |

Every tested result had one connected component.
Seed tests changed the downstream exclusion GMM only;
the upstream KMeans seed was fixed.
Threshold tests used precomputed KMeans candidate variants
and refitted the exclusion model with fixed feature maps.
The exclusion probability remained 0.95.

No-QC sensitivity is a limitation.
The b750/b0 ratio is identical with and without QC because
none of its input volumes were excluded.
MSK and the upstream KMeans candidate change; their effects
have not been fully separated.

## Interpretation and review

- Same-scan method selection can give optimistic results.
- Stability does not establish anatomical accuracy.
- The method cannot recover placenta outside the initial candidate.
- Independent scans and pipeline integration remain untested.
- Do not interpret this as a validated placenta-specific mask.

Files:
- `segment_ratio_msk.py`: exported refinement function.
- `segment_ratio_msk_settings.json`: settings, versions, export check.
- `ratio_msk_candidate_validation.json`: metrics and sensitivity results.
- `segmentation_exploratory_ranking.csv`: eight-candidate comparison.

Share results for review before pushing.
Submit code and aggregate numbers on a dedicated branch, not main.
Hannover figures, images and masks must stay out of GitHub.
