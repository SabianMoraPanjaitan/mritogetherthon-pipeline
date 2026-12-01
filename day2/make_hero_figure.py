"""The one README figure for Day 2: a Steps diagram (diagram-design "Steps" type) of the pipeline,
each stage carrying a thumbnail of our real output.

    python make_hero_figure.py      -> ../docs/figures/day2_overview.html   (self-contained HTML + SVG)
    chromium --headless --screenshot=docs/figures/day2_overview.png --window-size=1280,760 \
             --hide-scrollbars --force-device-scale-factor=2 docs/figures/day2_overview.html

Layout follows diagram-design's Steps grammar (one rail, numbered stages, icon medallions, one focal stage);
the thumbnail row under the copy is our addition so the figure shows data, not just labels.
"""
import base64
import io
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / 'reconstruction'))
sys.path.insert(0, str(HERE / 'simulation'))
from mrd_recon import read_mrd, reconstruct  # noqa: E402
from flow_attenuation import pixel_maps  # noqa: E402

RAW = HERE / 'simulation' / 'raw_exports'
PAPER, INK, MUTED, RULE, ACCENT = '#f5f5f5', '#2d3142', '#4f5d75', '#bfc0c0', '#bf4520'
ACCENT_TINT = 'rgba(191,69,32,0.08)'
W, H = 1280, 760
MONO, SANS = "'Geist Mono', ui-monospace, monospace", "'Geist', system-ui, sans-serif"

ICONS = {  # Tabler Icons (MIT), via diagram-design primitive-icons.md
    'file': '<path d="M14 3v4a1 1 0 0 0 1 1h4"/><path d="M17 21h-10a2 2 0 0 1 -2 -2v-14a2 2 0 0 1 2 -2h7l5 5v11a2 2 0 0 1 -2 2"/>',
    'container': '<path d="M12 3l8 4.5l0 9l-8 4.5l-8 -4.5l0 -9l8 -4.5"/><path d="M12 12l8 -4.5"/><path d="M12 12l0 9"/>'
                 '<path d="M12 12l-8 -4.5"/><path d="M16 5.25l-8 4.5"/>',
    'server': '<path d="M3 7a3 3 0 0 1 3 -3h12a3 3 0 0 1 3 3v2a3 3 0 0 1 -3 3h-12a3 3 0 0 1 -3 -3"/>'
              '<path d="M3 15a3 3 0 0 1 3 -3h12a3 3 0 0 1 3 3v2a3 3 0 0 1 -3 3h-12a3 3 0 0 1 -3 -3l0 -2"/>'
              '<path d="M7 8l0 .01"/><path d="M7 16l0 .01"/>',
    'sync': '<path d="M20 11a8.1 8.1 0 0 0 -15.5 -2m-.5 -4v4h4"/><path d="M4 13a8.1 8.1 0 0 0 15.5 2m.5 4v-4h-4"/>',
    'monitoring': '<path d="M4 19l16 0"/><path d="M4 15l4 -6l4 2l4 -5l4 4"/>',
    'volume': '<path d="M7 21h10a2 2 0 0 0 2 -2v-14a2 2 0 0 0 -2 -2h-6.172a2 2 0 0 0 -1.414 .586l-3.828 3.828'
              'a2 2 0 0 0 -.586 1.414v10.172a2 2 0 0 0 2 2"/><path d="M13 6v2"/><path d="M16 6v2"/><path d="M10 7v1"/>',
}

# Pipeline order. Exactly one focal stage: the reconstruction with navigator ghost correction.
STEPS = [
    dict(key='sequence', title='Day 1 sequence', icon='file',
         desc=['52 volumes, 78 s', 'DW spin-echo EPI'], cap='one volume, b = 750'),
    dict(key='phantom', title='Placenta phantom', icon='container',
         desc=['blood flow, breathing', 'and fetal kicks'], cap='blood speed, 0–10 mm/s'),
    dict(key='simulate', title='Simulate (KomaMRI)', icon='server',
         desc=['raw.mrd: one k-space', 'line per readout'], cap='k-space, 48 of 64 lines'),
    dict(key='reconstruct', title='Reconstruct', icon='sync', focal=True,
         desc=['navigators remove the', 'N/2 ghost (3 µs delay)'], cap='ghost 45 % → 1 %'),
    dict(key='fade', title='Blood fades', icon='monitoring',
         desc=['fast blood keeps 23 %', 'of its signal at b = 750'], cap='b = 0 (top) / b = 750'),
    dict(key='output', title='dwi.nii.gz', icon='volume',
         desc=['52 volumes in bvals order;', 'a fetal kick hits 2'], cap='our screenshot: 38 and 48 hit'),
]


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=200, facecolor=PAPER, bbox_inches='tight', pad_inches=0.02)
    plt.close(fig)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()


def thumb_sequence():
    import pypulseq as pp
    seq = pp.Sequence()
    seq.read(str(HERE / 'simulation' / 'sequences' / 'test_b0_b750' / 'sequence.seq'))
    wave = seq.waveforms_and_times()[0]
    t0, t1 = 1.5, 1.5 + 0.075                       # volume 1 (b = 750 along x)
    fig, axes = plt.subplots(3, 1, figsize=(2, 2), sharex=True)
    for ax, ch, lab in zip(axes, (0, 1, 2), ('Gx', 'Gy', 'Gz')):
        t, g = wave[ch]
        m = (t >= t0) & (t <= t1)
        ax.plot((t[m] - t0) * 1e3, g[m], color=ACCENT if ch == 0 else INK, lw=0.7)
        ax.set_xticks([]), ax.set_yticks([])
        ax.text(-0.02, 0.78, lab, ha='right', transform=ax.transAxes, fontsize=6, color=MUTED, family='monospace')
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_facecolor(PAPER)
    fig.subplots_adjust(hspace=0.05)
    return png(fig)


def gray(ax, img, vmax, ylim=None):
    ax.imshow(img, origin='lower', cmap='gray', vmin=0, vmax=vmax)
    if ylim:
        ax.set_ylim(*ylim)
    ax.axis('off')


def thumb_phantom():
    n_ivs, n_out, speed = pixel_maps()
    fig, ax = plt.subplots(figsize=(2, 2))
    ax.imshow(np.ma.masked_where(n_out == 0, n_out > 0), origin='lower', cmap='Greys', vmin=0, vmax=3)
    ax.imshow(np.ma.masked_where(n_ivs == 0, speed), origin='lower', cmap='magma', vmin=0, vmax=10)
    ax.set_ylim(22, 42)
    ax.axis('off')
    return png(fig)


def thumb_kspace():
    data, traj, rep, is_nav, (ny, nx) = read_mrd(HERE / 'simulation' / 'output' / 'raw.mrd')
    k = np.zeros((ny, nx))
    grid = (np.arange(nx) - nx // 2) / nx
    sel = (rep == 0) & ~is_nav
    for d, t in zip(data[sel], traj[sel]):
        o = np.argsort(t[:, 0])
        k[int(round(t[:, 1].mean() * ny)) + ny // 2] = np.interp(grid, t[o, 0], np.abs(d[o]), left=0, right=0)
    fig, ax = plt.subplots(figsize=(2, 2))
    ax.imshow(np.log1p(k / k.max() * 1e3), origin='lower', cmap='gray')
    ax.axis('off')
    return png(fig)


def thumb_ghost():
    delayed = RAW / 'flow_hwdelay3us_b0_b750.mrd'
    before = np.abs(reconstruct(delayed))[0]
    after = np.abs(reconstruct(delayed, ghost_correction=True))[0]
    fig, axes = plt.subplots(1, 2, figsize=(2, 1.05))
    for ax, img in zip(axes, (before, after)):
        gray(ax, img, np.percentile(before, 99.5))
    fig.subplots_adjust(wspace=0.04)
    return png(fig)


def thumb_output():
    s0, s750 = np.abs(reconstruct(RAW / 'flow_b0_b750.mrd'))
    fig, axes = plt.subplots(2, 1, figsize=(2, 1.6))
    for ax, img in zip(axes, (s0, s750)):
        gray(ax, img, np.percentile(s0, 99.5), ylim=(18, 46))
    fig.subplots_adjust(hspace=0.06)
    return png(fig)


def thumb_kick():
    data = (HERE / 'reconstruction' / 'figures' / 'fetal_kick_annotated.png').read_bytes()
    return 'data:image/png;base64,' + base64.b64encode(data).decode()


THUMBS = dict(sequence=thumb_sequence, phantom=thumb_phantom, simulate=thumb_kspace,
              reconstruct=thumb_ghost, fade=thumb_output, output=thumb_kick)


def svg():
    n = len(STEPS)
    stage_w = min(224, 4 * ((W - 160) // (4 * n)))
    start_x = (W - n * stage_w) // 2
    cx = [start_x + i * stage_w + stage_w // 2 for i in range(n)]
    rail_y, rail_h, med_cy, r = 196, 48, 220, 36
    o = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="d2-title d2-desc">',
         '<title id="d2-title">Day 2: from our Day 1 sequence to dwi.nii.gz</title>',
         '<desc id="d2-desc">Five ordered stages: the Day 1 sequence, the placenta phantom, the KomaMRI simulation '
         'writing raw.mrd, the reconstruction with navigator ghost correction (focal), and the dwi.nii.gz output. '
         'Each stage shows a thumbnail of our real result.</desc>',
         f'<rect width="100%" height="100%" fill="{PAPER}"/>',
         f'<text x="40" y="48" fill="{MUTED}" font-size="8" font-family="{MONO}" letter-spacing="0.18em">TEAM 05 · DAY 2</text>',
         f'<text x="40" y="80" fill="{INK}" font-size="26" font-family="\'Instrument Serif\', serif">'
         'From our Day 1 sequence to dwi.nii.gz</text>']

    o.append('<g aria-hidden="true">')
    for i, s in enumerate(STEPS):
        x, focal = start_x + i * stage_w, s.get('focal', False)
        fill = ACCENT_TINT if focal else ('rgba(45,49,66,0.05)' if i % 2 == 0 else 'rgba(45,49,66,0.09)')
        o.append(f'<rect x="{x}" y="{rail_y}" width="{stage_w}" height="{rail_h}" fill="{fill}" data-role="rail" '
                 f'data-step="{s["key"]}" data-index="{i + 1}"' + (' data-focal="true"' if focal else '') + '/>')
        if focal:
            for y in (rail_y, rail_y + rail_h):
                o.append(f'<line x1="{x}" y1="{y}" x2="{x + stage_w}" y2="{y}" stroke="{ACCENT}" stroke-width="1"/>')
    o.append('</g>')

    o.append(f'<g font-family="{MONO}" font-size="8" font-weight="600" letter-spacing="0.14em" text-anchor="middle">')
    for i, s in enumerate(STEPS):
        c = ACCENT if s.get('focal') else MUTED
        o.append(f'<text x="{cx[i]}" y="120" fill="{c}" data-role="number" data-step="{s["key"]}">{i + 1:02d}</text>'
                 f'<line x1="{cx[i]}" y1="140" x2="{cx[i]}" y2="176" stroke="{ACCENT if s.get("focal") else RULE}"/>')
    o.append('</g>')

    o.append(f'<g aria-hidden="true" fill="{PAPER}" stroke-width="1">')
    for i, s in enumerate(STEPS):
        if s.get('focal'):
            o.append(f'<circle cx="{cx[i]}" cy="{med_cy}" r="{r}" fill="{PAPER}" stroke="none"/>'
                     f'<circle cx="{cx[i]}" cy="{med_cy}" r="{r}" fill="{ACCENT_TINT}" stroke="{ACCENT}" '
                     f'data-role="medallion" data-step="{s["key"]}" data-focal="true"/>')
        else:
            o.append(f'<circle cx="{cx[i]}" cy="{med_cy}" r="{r}" stroke="{INK}" data-role="medallion" data-step="{s["key"]}"/>')
    o.append('</g>')
    o.append(f'<g aria-hidden="true" fill="none" stroke="{INK}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">')
    for i, s in enumerate(STEPS):
        extra = f' stroke="{ACCENT}"' if s.get('focal') else ''
        o.append(f'<g transform="translate({cx[i] - 12} {med_cy - 12})"{extra}>{ICONS[s["icon"]]}</g>')
    o.append('</g>')

    o.append(f'<g font-family="{SANS}" text-anchor="middle">')
    for i, s in enumerate(STEPS):
        o.append(f'<text x="{cx[i]}" y="300" fill="{ACCENT if s.get("focal") else INK}" font-size="12" '
                 f'font-weight="600">{s["title"]}</text>')
        for j, line in enumerate(s['desc']):
            o.append(f'<text x="{cx[i]}" y="{326 + 20 * j}" fill="{MUTED}" font-size="9" font-family="{MONO}">{line}</text>')
    o.append('</g>')

    tw, ty = stage_w - 16, 384
    for i, s in enumerate(STEPS):
        x = cx[i] - tw // 2
        border = ACCENT if s.get('focal') else 'rgba(45,49,66,0.12)'
        o.append(f'<rect x="{x}" y="{ty}" width="{tw}" height="{tw}" fill="{PAPER}" stroke="{border}" stroke-width="1"/>')
        o.append(f'<image x="{x + 6}" y="{ty + 6}" width="{tw - 12}" height="{tw - 12}" '
                 f'preserveAspectRatio="xMidYMid meet" href="{THUMBS[s["key"]]()}"/>')
        o.append(f'<text x="{cx[i]}" y="{ty + tw + 24}" fill="{MUTED}" font-size="9" text-anchor="middle" '
                 f'font-family="{MONO}">{s["cap"]}</text>')

    o.append('<line x1="40" y1="680" x2="1240" y2="680" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>')
    o.append(f'<text x="40" y="708" fill="{MUTED}" font-size="9" font-family="{SANS}" font-style="italic">'
             'All thumbnails are our real outputs. 03: volume 0 of the 52-volume run. 04: 3 µs delay test, uncorrected (left) '
             'and corrected (right). 05: flow-only b = 0 / b = 750 pair. 06: full motion run, our annotated screenshot.</text>')
    o.append('</svg>')
    return '\n'.join(o)


def main():
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Day 2 pipeline</title>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ background: {PAPER}; }}
.diagram-container {{ width: 100%; overflow-x: auto; }}
svg {{ width: 100%; min-width: {W}px; display: block; }}
</style>
</head>
<body>
<div class="diagram-container">
{svg()}
</div>
</body>
</html>
"""
    out = ROOT / 'docs' / 'figures' / 'day2_overview.html'
    out.write_text(html)
    print('html:', out)


if __name__ == '__main__':
    main()
