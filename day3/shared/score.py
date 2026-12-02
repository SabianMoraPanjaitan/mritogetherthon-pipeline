import numpy as np
from skimage.metrics import structural_similarity


def _validate_inputs(output, truth, mask):
    """Validate image shapes, mask, and numerical values."""
    output = np.asarray(output)
    truth = np.asarray(truth)
    mask = np.asarray(mask)

    if truth.ndim != 4:
        raise ValueError("Expected 4D truth: x, y, z, volumes.")

    if output.shape != truth.shape:
        raise ValueError("Output and truth shapes do not match.")

    if mask.shape != truth.shape[:3]:
        raise ValueError("Mask shape does not match the image.")

    if not np.isfinite(mask).all():
        raise ValueError("Mask contains NaN or infinite values.")

    mask = mask.astype(bool)

    if not mask.any():
        raise ValueError("The mask is empty.")

    if not np.isfinite(truth).all():
        raise ValueError("Truth contains NaN or infinite values.")

    if not np.isfinite(output).all():
        raise ValueError("Output contains NaN or infinite values.")

    return output, truth, mask


def masked_nrmse(output, truth, mask):
    """Return masked NRMSE, normalised by reference RMS."""
    output, truth, mask = _validate_inputs(output, truth, mask)

    reference = np.asarray(truth[mask], dtype=np.float64)
    estimated = np.asarray(output[mask], dtype=np.float64)

    denominator = np.sum(reference ** 2)

    if denominator <= 0:
        raise ValueError("Reference signal energy must be positive.")

    squared_error = np.sum((estimated - reference) ** 2)

    return float(np.sqrt(squared_error / denominator))


def masked_ssim_per_volume(output, truth, mask):
    """Return masked SSIM per volume for single-slice 4D data."""
    output, truth, mask = _validate_inputs(output, truth, mask)

    if truth.shape[2] != 1:
        raise ValueError("SSIM currently supports single-slice data only.")

    if min(truth.shape[:2]) < 7:
        raise ValueError("SSIM requires at least 7 pixels per in-plane axis.")

    slice_mask = mask[:, :, 0]
    values = []

    for volume in range(truth.shape[3]):
        reference = np.asarray(
            truth[:, :, 0, volume], dtype=np.float64
        )
        candidate = np.asarray(
            output[:, :, 0, volume], dtype=np.float64
        )

        # Use the reference range for every method.
        data_range = float(reference.max() - reference.min())

        if data_range <= 0:
            raise ValueError(
                f"Constant reference image at volume {volume}."
            )

        # Calculate local SSIM, then average inside the mask.
        _, ssim_map = structural_similarity(
            reference,
            candidate,
            data_range=data_range,
            win_size=7,
            full=True,
        )

        values.append(float(ssim_map[slice_mask].mean()))

    return np.asarray(values)