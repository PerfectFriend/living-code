# Icon generation techniques

Depth notes for `app-icon-design`. Two routes to the artwork, plus the rules that decide
whether it survives being shrunk to launcher size.

## Route A — raster generation

Use an image model for painterly subjects. Failure modes and what to do:

- **Billing / auth rejection (HTTP 402, 402 Payment Required, "gateway rejected model")** —
  the model is not funded on this account. Do not retry the same call and do not silently
  fall back to the stock icon. Switch to Route B (vector) and deliver a real icon.
- **No local model server / no image key on the box** — same outcome: Route B.
- Keep the prompt specific about subject, palette, and style; ask for a centred square
  composition so downscaling does not crop the subject.

## Route B — vector construction (programmatic SVG)

Best when the subject is iconic (a face, a logo mark) and must stay crisp at 16–48 px.

### Painterly "impasto" ribbon strokes

A single brush stroke = one filled outline, not a stroked path:

1. Define the stroke centreline as a cubic Bézier.
2. Sample it into points.
3. Offset each point along its normal by `w(t)/2`, where `w(t)` tapers (thin → thick → thin).
4. Build a closed polygon: forward offsets + reversed backward offsets.
5. Fill it as one shape; overlay several with slightly different hue/opacity to get depth.

This gives variable-width strokes that read as paint, and the shape is pure SVG so it scales
without blur.

### Layering rules (order matters, silently)

- Background (sky/field) → subject body → **silhouette contour** → eyes (iris → iris
  shading → pupil → highlights) → whiskers/details → accents (stars, sparks).
- Iris shading must be drawn **before** the pupil or it covers it.
- Highlights last, small and off-centre, or the eye looks dead.

### Separating a dark subject from a dark background

A black silhouette on a dark field turns into an unreadable blob at 48 px. Fix with a
**rim light**: draw the silhouette outline in a cool, saturated colour (e.g. a desaturated
blue) at two widths — a wide low-opacity pass and a narrow brighter pass — before the
facial features. In the adaptive foreground layer, make the rim slightly stronger, because
the launcher mask crops and the subject loses contrast at small size.

### Deterministic output

Seed the RNG with an integer and keep the generator in the repo, so re-runs are byte-stable
and the icon can be regenerated after any tweak. Non-integer seeds and unseeded `random`
make every rebuild produce a different icon.

### Renderers

```bash
# Inkscape — best fidelity, supports gradients and opacity
inkscape cat_icon.svg --export-type=png --export-width=1024 --export-height=1024 \
  --export-background-opacity=0 -o cat_icon_1024.png
```

Alternatives: `rsvg-convert` (librsvg, fast), `cairosvg` (Python). ImageMagick `convert`
renders SVG poorly — use it for **resizing/inspection**, not for the master render.

Check availability before committing to a renderer:

```bash
command -v inkscape rsvg-convert; python3 -c "import cairosvg" 2>/dev/null && echo cairosvg-ok
```

## Adaptive icon split (Android 8+)

The adaptive launcher crops roughly 18% off each side and may mask to a circle. Therefore:

- **Background layer**: full-bleed, no subject (solid colour or gradient).
- **Foreground layer**: the subject only, transparent background, scaled to ≈0.76 of the
  canvas and centred.
- Test by flattening background + foreground and cropping to a circle before shipping.

## Legibility check

```bash
convert master.png -resize 48x48 -scale 384x384 /tmp/icon_48_zoom.png
```

Judge the zoomed 48 px render with vision, not with the 1024 px master. If the subject is
unrecognisable there, the launcher will show the same mush.

Checklist that survives shrinking:

- One dominant silhouette, centred, with margin.
- High contrast between subject and background (rim light if the subject is dark).
- Facial features large enough to survive; small whiskers/freckles disappear — drop them.
- No thin strokes below ~2% of the canvas width.
