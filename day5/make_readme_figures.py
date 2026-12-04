"""The five Day 5 figures in the root README: one picture of each stage's output, from one pipeline run.

    sh ~/team/run_pipeline.sh                      # writes ~/data/team05_pipeline_run
    python3 ~/team/day5/make_readme_figures.py [RUN_DIR]

Runs inside the container (needs pypulseq, ismrmrd, nibabel). Phantom run only: no scan images.
Writes docs/figures/day5_stage{1..5}_*.png.
"""
import os
import sys

import ismrmrd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np
import pypulseq as pp

HOME = os.path.expanduser("~")
RUN = sys.argv[1] if len(sys.argv) > 1 else f"{HOME}/data/team05_pipeline_run"
FIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "figures")

INK, INK2, GRID = "#1f2a30", "#55626b", "#e3e6e8"
GREY, TEAL, MAGENTA = "#8a9199", "#008aa8", "#a8285a"   # same set as the Day 3 and Day 4 figures
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                     "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    path = os.path.join(FIG, name)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(os.path.abspath(path))


def bvals(folder):
    return np.loadtxt(os.path.join(RUN, folder, "bvals")).ravel()


def show(ax, img, title, cmap="gray", vmax=None, colorbar=False):
    im = ax.imshow(np.rot90(img), cmap=cmap, vmin=0, vmax=vmax)
    ax.set_title(title, fontsize=10)
    ax.axis("off")
    if colorbar:
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.03)


def stage1_sequence():
    seq = pp.Sequence()
    seq.read(os.path.join(RUN, "sequence.seq"))
    k_adc = seq.calculate_kspace()[0]                     # [3, n_adc_samples], 1/m
    n_vol_samples = k_adc.shape[1] // len(bvals("."))     # one volume's readout (dummy TRs have no ADC)
    b = np.loadtxt(os.path.join(RUN, "bvals")).ravel()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
    a1.scatter(k_adc[0, :n_vol_samples], k_adc[1, :n_vol_samples], color=TEAL, s=0.5)
    a1.set(xlabel="kx (1/m)", ylabel="ky (1/m)", title="k-space samples of one volume (EPI)")
    a1.set_aspect("equal")
    a2.stem(np.arange(len(b)), b, linefmt=GREY, markerfmt="o", basefmt=" ")
    a2.set(xlabel="volume", ylabel="b (s/mm²)", title=f"{len(b)} volumes, {len(np.unique(b))} b-values")
    fig.suptitle("Stage 1 · sequence: sequence.seq, bvals, bvecs", x=0.02, ha="left")
    save(fig, "day5_stage1_sequence.png")


def stage2_simulation():
    dset = ismrmrd.Dataset(os.path.join(RUN, "raw.mrd"), "dataset", False)
    n_acq = dset.number_of_acquisitions()
    first = []
    for i in range(n_acq):
        acq = dset.read_acquisition(i)
        if acq.idx.repetition == 0:
            data = np.abs(np.asarray(acq.data))
            first.append(data.reshape(-1, data.shape[-1])[0])       # first coil
    dset.close()
    raw = np.array(first)
    fig, ax = plt.subplots(figsize=(5, 4.5))
    im = ax.imshow(np.log10(raw + raw.max() * 1e-4), cmap="magma", aspect="auto")
    ax.set(xlabel="readout sample", ylabel="acquired line",
           title=f"raw.mrd: first volume (b = 0), log |signal|\n{n_acq} lines in the file")
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.03).set_label("log10 |signal|")
    fig.suptitle("Stage 2 · simulation (KomaMRI)", x=0.02, y=1.06, ha="left")
    save(fig, "day5_stage2_simulation.png")


def dwi_panels(folder, title, name):
    dwi = nib.load(os.path.join(RUN, folder, "dwi.nii.gz")).get_fdata()[:, :, 0]
    b = bvals(folder)
    picks = [b.min(), 200.0, b.max()]
    vmax = np.percentile(dwi[..., b == b.min()], 99.5)
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.6))
    for ax, bv in zip(axes, picks):
        k = int(np.flatnonzero(b == bv)[0])
        show(ax, dwi[..., b == bv].mean(axis=-1), f"b = {bv:g} s/mm² (volume {k})", vmax=vmax)
    fig.suptitle(title, x=0.02, ha="left")
    save(fig, name)


def stage4_extra():
    rej = os.path.join(RUN, "post", "rejected_volumes.txt")
    if not os.path.exists(rej):
        return 0
    with open(rej) as f:
        return sum(1 for l in f if l.strip() and not l.startswith("#"))


def stage5_analysis():
    maps = [("adc", "ADC (×10⁻³ mm²/s)", 1e3, 3.0), ("d", "D (×10⁻³ mm²/s)", 1e3, 3.0), ("f", "f", 1.0, 0.5)]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), gridspec_kw={"wspace": 0.35})
    for ax, (m, title, scale, vmax) in zip(axes, maps):
        img = nib.load(os.path.join(RUN, "analysis", f"{m}.nii.gz")).get_fdata()[:, :, 0] * scale
        show(ax, img, title, cmap="viridis", vmax=vmax, colorbar=True)
    fig.suptitle("Stage 5 · analysis: adc.nii.gz, d.nii.gz, f.nii.gz, metrics.json", x=0.02, ha="left")
    save(fig, "day5_stage5_analysis.png")


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    stage1_sequence()
    stage2_simulation()
    dwi_panels("recon", "Stage 3 · reconstruction: recon/dwi.nii.gz", "day5_stage3_reconstruction.png")
    dwi_panels("post", f"Stage 4 · post-processing: post/dwi.nii.gz (motion corrected, "
               f"{stage4_extra()} volume(s) rejected)", "day5_stage4_postprocessing.png")
    stage5_analysis()
