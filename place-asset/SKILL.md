---
name: place-asset
description: Place design exports (PNG or SVG) pixel-perfectly into an app by template-matching them against high-res master renders of the design, and derive correct fonts, sizes and letter-spacing for live text from those renders. Works with any project that has full-page design renders (Figma/XD/PDF exports, screenshots). Use when the user drops a design asset and asks to place/check/animate it, or needs text styled to exactly match a design.
---

# Place a design asset (pixel-perfect)

Goal: take a design export and produce exact placement (left, top, width,
height in the app's design-px coordinate system), then wire it into the
matching screen/component.

## Project parameters — read this first

Look for **`.claude/place-asset.md`** in the project root. It defines:
master-render location/size, the app's design canvas size, export scales,
font families and verified text sizes, brand constants, and how to verify.
If it doesn't exist, derive the parameters below and **create it** so the
next session doesn't start from zero:

- **Master renders**: full-page renders of each design screen at one
  consistent resolution (e.g. 4000x2250). Higher than the app canvas is
  better — sub-pixel accuracy comes free.
- **Scale K** = app design width / master width (e.g. 1920/4000 = 0.48).
  All placement is `master px x K`.
- **Export scales**: assets often come at 1x master or a clean multiple
  (2x, 4x). The matcher locks onto the true scale; record what the project
  uses so future matches can be constrained.

## PNG workflow

1. Inspect the export first (PIL + numpy): size, alpha bbox, peak/mean
   alpha, fill color. Translucent flat fills usually mean the design
   composites them over blur/glass — reproduce with live `backdrop-filter`,
   not by baking.
2. Run the matcher (lives next to this file):

   ```
   python ~/.claude/skills/place-asset/match.py <asset.png> <master-render> [x0 y0 x1 y1] [--design-width W] [--scales LO HI STEP]
   ```

   Alpha-masked TM_SQDIFF multi-scale matching; prints master + design xywh.
   Constrain the search region (master px) when you roughly know where the
   element lives — faster and avoids degenerate matches on faint assets.
3. Sanity-check: the scale should be ~exactly a clean export ratio; centers
   should align with neighboring elements. Re-run with tighter `--scales`
   around the hit if unsure.
4. Place as an absolutely-positioned element at the design coords. Keep one
   decimal place.

## SVG workflow

Inline the SVG and keep the exported `<g>` transform chain **verbatim** —
never re-derive path coordinates. To find placement: decode the transform
chain into the design's shared coordinate space (typically translate ->
uniform scale -> translate; viewBox units map 1:1 onto the matching PNG
export's canvas, with stroke padding around the geometry). Cross-check
against pixel component analysis (`cv2.connectedComponents`) of any PNG
export of the same element.

## Animation tricks

- CSS `opacity` can only dim below a PNG's baked alpha. To animate an
  element *brighter*: normalize its alpha to 100% in the file
  (`alpha = alpha / alpha.max() * 255`) and set the design's resting alpha
  as the CSS resting `opacity`.
- Split a multi-part graphic into animatable pieces with connected-component
  analysis on the alpha channel; save each part cropped to its bbox and
  place at `parent_pos + bbox x K_asset`.
- Button PNGs with baked-in text where the pill must dim but the label stay
  bright: erase the text from the PNG (sample the flat fill color first)
  and overlay live text.

## Typography

To derive size/position/color of any text from a master render:

```
python ~/.claude/skills/place-asset/measure-text.py <master-render> <x0> <y0> <x1> <y1> [--design-width W] [--thresh 200] [--dark]
```

Crop tightly around ONE line. It prints bbox, center, mean color and
font-size candidates from cap-height ratios (defaults suit grotesks:
cap ~0.72em, full ascender-descender span ~0.95em — override with
`--cap` / `--full` after calibrating against one known size).

Pick the candidate row by what the line contains: caps only / caps +
lowercase without descenders / has descenders (g j p q y).

Family identification: compare glyph width and weight against the
project's bundled font files; visibly extended caps usually mean a Wide/
Extended cut. Letter-spacing: render the same string at the derived size
with `letter-spacing: 0`, attribute the leftover width per gap.

Calibrate once per font: measure a text whose CSS size you already trust,
compute `ratio = measured_height_design_px / known_font_size`, then use
`--cap <ratio>` for all subsequent measurements. Record it in
`.claude/place-asset.md`.

## Verify — reference overlay (works in any web project)

Prefer the project's own verification tooling if the config names one.
Otherwise install the skill's framework-agnostic overlay:

1. Copy `~/.claude/skills/place-asset/ref-overlay.js` into the project
   (e.g. `src/dev/ref-overlay.js`).
2. Wire it **dev-only** so it tree-shakes out of production:

   ```js
   // Vite / electron-vite
   if (import.meta.env.DEV) {
     import('./dev/ref-overlay').then(({ init }) =>
       init({
         stage: '#stage',          // the design-canvas element (position: relative)
         designWidth: 1920,
         designHeight: 1080,
         resolve: () => REFS[currentScreenKey()] // ref image per current screen
       })
     )
   }
   // Next.js: same pattern inside `if (process.env.NODE_ENV === 'development')`
   // in a client component; plain HTML: a <script type="module"> you strip on build.
   ```

   `resolve()` is re-queried on every toggle, so route however the project
   tracks its current screen. Load the reference images with dev-only
   dynamic imports (`import.meta.glob` lazy) so they never ship.
3. Keys: **O** cycles overlay off -> 50% -> 100%, **M** measure mode (two
   clicks -> dx/dy/distance in design px), **Esc** exits. Keys are ignored
   while typing in form fields.
4. Tell the user to flick O between off/100% — misplacements show up as a
   "jump". Use M to quantify any offset and feed corrections back.

If the user wants element-level editing (drag/scale/copy-spec like a Unity
inspector), there is a full React implementation to adapt in the Hub71
project at `touchscreen/src/renderer/src/dev/` (EditorTool.jsx).

No overlay possible (e.g. canvas-only)? Fall back to screenshotting the
running app at design resolution and differencing against the master.
Never ship dev tooling or reference renders in production builds.
