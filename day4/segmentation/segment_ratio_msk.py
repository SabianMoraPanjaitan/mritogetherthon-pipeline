"""Exploratory b750/b0 + MSK candidate refinement.

Inputs: aligned signal-ratio and MSK maps, a boolean KMeans
candidate mask, and explicit GMM settings.
Returns the largest 6-connected component after exclusion.
No expert mask is used.
"""

import numpy as np
from scipy import ndimage
from sklearn.preprocessing import RobustScaler
from sklearn.mixture import GaussianMixture

def segment_ratio_msk(
    ratio, msk_map, initial_mask,
    *,
    model_settings,
    exclusion_probability=0.95,
):
    initial_mask = np.asarray(initial_mask, dtype=bool)
    finite = np.isfinite(ratio) & np.isfinite(msk_map)
    domain = initial_mask & finite
    core = (
        ndimage.binary_erosion(initial_mask, iterations=1)
        & domain
    )

    if core.sum() < model_settings["n_components"]:
        raise ValueError("Too few interior voxels.")

    X_fit_raw = np.column_stack([
        ratio[core], msk_map[core]
    ])
    X_domain_raw = np.column_stack([
        ratio[domain], msk_map[domain]
    ])

    scaler = RobustScaler()
    X_fit = scaler.fit_transform(X_fit_raw)
    X_domain = scaler.transform(X_domain_raw)

    model = GaussianMixture(
        **dict(model_settings)
    ).fit(X_fit)

    if not model.converged_:
        raise RuntimeError("GMM did not converge.")

    centers = scaler.inverse_transform(model.means_)
    low_component = int(np.argmin(centers[:, 0]))
    probability_low = model.predict_proba(
        X_domain
    )[:, low_component]

    mask = np.zeros(initial_mask.shape, dtype=bool)
    mask[domain] = probability_low < exclusion_probability

    components, count = ndimage.label(mask)
    if count == 0:
        return mask

    sizes = np.bincount(components.ravel())
    sizes[0] = 0
    return components == np.argmax(sizes)
