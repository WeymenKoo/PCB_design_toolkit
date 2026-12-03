<!-- Merged from the standalone skill "pcb-layer-showcase" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# PCB layer / routing showcase

Goal: show **layout skill**, not bare copper. Each layer is drawn in the designer's own Altium layer colour with the other signal layers ghosted behind it (Altium single-layer mode look), plus an exploded 3D stack. Photoreal copper-on-laminate renders were tried and rejected: planes become blank sheets and the routing reads as decoration.

## Deliverables (default set)
1. 3840×2160 card per shown layer: board on the left, right panel with big layer name in its colour, function (TOP SIGNAL / GROUND PLANE / POWER PLANE / INNER SIGNAL / BOTTOM SIGNAL), `COPPER xx.x %`, notes, an 8-bar stackup indicator with the active layer lit, footer with board name, rev and team.
2. "ALL" card: signal layers only (planes would cover everything), additive blend.
3. Board-only PNGs at 80 px/mm for zoomed crops.
4. Exploded stack (Blender Cycles): 16:9 labelled + clean, 9:16 clean for stories.
5. Overview contact sheet + a zip of everything. Send a low-res draft sheet early.

Font: whatever the user's board art uses (UBC AeroDesign: JetBrains Mono ExtraBold Italic for all text).

## Step 0: inspect the export
- Use the loose Gerbers the user names as "new". Check any bundled zip's timestamps; it may be an older package.
- Layer order: read `G04 Layer_Physical_Order=N` from each file. Don't assume G1=L2.
- Colours: `G04 Layer_Color=N` is a packed **BGR** int → `RGB(N&255, (N>>8)&255, (N>>16)&255)`. Pure Altium blue (0,0,255) is unreadable on black; lift to about (50,90,255) and say so.
- Origin: take bounds from the GM1 bounding box (exports can move between 0,0 and 50,50 mm). Never hardcode.
- Planes: compare plane layers pixelwise. If they're identical (XOR under 0.1%), show one and label it "REPEATED ON Lx · Ly". The user usually wants only one ground layer.
- Check for X2 net attributes (`%TO.N`). Without them colour-by-net is impossible; offer it if they export IPC-2581/ODB++.

## Step 1: rasterise (gerbonara → SVG → skia)
```python
from gerbonara import GerberFile, ExcellonFile
from gerbonara.utils import MM
import skia, numpy as np
def rast(cam, X0,Y0,X1,Y1, ppmm):
    svg=str(cam.to_svg(force_bounds=((X0,Y0),(X1,Y1)),fg='white',bg='black',svg_unit=MM,arg_unit=MM,margin=0))
    W,H=round((X1-X0)*ppmm),round((Y1-Y0)*ppmm)
    dom=skia.SVGDOM.MakeFromStream(skia.MemoryStream(svg.encode()))
    s=skia.Surface(W,H); c=s.getCanvas(); c.clear(skia.ColorBLACK)
    k=ppmm/(90/25.4)          # skia treats SVG mm at 90 dpi, NOT 96
    c.scale(k,k); dom.setContainerSize(skia.Size(W/k,H/k)); dom.render(c)
    return s.makeImageSnapshot().toarray()[...,0].astype(np.float32)/255
```
- Use 80 px/mm. Cache rasters as .npy.
- Drill mask D = max of plated, non-plated and slot Excellon rasters.
- Board outline: GM1 `Line` primitives → round endpoints to 1e-3 mm (float gaps otherwise break `polygonize`) → `shapely.ops.polygonize(unary_union(segs))`, largest polygon. Fill it with PIL for mask B (y flipped: `(x*ppmm,(Y1-y)*ppmm)`).
- Run python with `-I` when reading downloaded files.

## Step 2: per-layer views (numpy)
- BG (8,8,10) outside the board, BOARD (20,20,23) inside.
- Ghost layers: the other **signal** layers only, grey (150,150,155) at alpha 0.30 for outer and 0.22 for inner. Never ghost planes; they grey the whole board.
- Active layer: colour × k, where `inner = gaussian(edt(C>0.5) > 0.22*ppmm, 0.08*ppmm)` and `k = 1-0.58*inner`. Traces and pads stay bright; pours dim with lit edges, so antipads and plane splits read.
- Top overlay (yellow, alpha 0.55) on L1 only. Leave the bottom overlay off when it carries art (maps etc.); it buries the routing.
- Punch drills: `img*(1-D) + BG*0.6*D`.
- Bottom layer: mirror left-right (seen from below), label "VIEWED FROM BELOW".
- ALL composite: `acc += colour * C*k*0.9` for bottom→top signal layers, then `img = 1-(1-img)*exp(-1.6*acc)`. Vias through every layer go white.
- Copper % = sum(C*B)/sum(B).
- Also write an RGBA texture per layer for Blender: rgb = colour×k, alpha = C*(1-D)*(1-0.45*inner), so plane interiors are partly see-through.

## Step 3: cards (PIL)
3840×2160; board resized (LANCZOS) to 1800 px tall at x=180, vertically centred. Right panel at x = 180+bw+190:
- Layer name at 250 px in the layer colour.
- Two function lines at 96 px.
- Stats and notes at 44 px in grey (120,120,128).
- Stackup at y=1150: 8 bars 470×34 with a 26 gap, labels L1..L8 left and SIG/GND/PWR right, active bar filled. Twin planes get a 45% fill; the gaps get a thin dark dielectric strip.
- Footer at H-250 / H-190.

The ALL card title is "ALL" / "SIGNAL LAYERS", not "L1–L8".

## Step 4: exploded stack (Blender 5.x as bpy module, Cycles CPU)
- Per layer, top to bottom, at z = (n-1-i)*GAP: a flat mesh from the outline minus NPTH/slot holes (earcut triangulation, UV = (x-X0)/w, (y-Y0)/h, centred at the origin). Add:
  - a frame mesh = outline ring 0.22 mm plus 0.18 mm rings round the holes, grey (0.2,0.2,0.21), tiny emission;
  - a dielectric sheet 0.05 mm below, colour (0.02,0.02,0.022), alpha 0.18.
- Layer material: Image(tex RGBA, straight alpha) → Emission(strength ≈1.15×1.15 for signals, ×0.62 / ×0.55 for GND/PWR planes) mixed with Transparent by alpha. Without this per-layer balance the planes outshine the thin signal layers.
- **View transform `Standard`**, not AgX: AgX washes saturated emission toward white and the exact Altium colours are the point.
- `transparent_max_bounces=32`, 32 spp, adaptive 0.02, OIDN, `film_transparent`.
- Lights are mostly for the glass and frames: a soft panel in the mirror direction offset sideways (0.5 W), a key (0.6 W), a rim (1.0 W), all `visible_camera=False`. World (0.006,0.006,0.007).
- Cameras (board 55×40 mm):
  - 16:9 3840×2160: GAP 12 mm, elevation 34°, azimuth −38°, 85 mm lens, distance 0.43 m.
  - 9:16 2160×3840: GAP 19 mm, elevation 31°, azimuth −34°, 70 mm, 0.30 m. Every layer is visible here.
  - Scale DIST with board size; test at 768 px / 16 spp first (~10 s).
- Before rendering, project each layer's right-most corner with `world_to_camera_view` and dump JSON for labels.
- Post (numpy):
  - Composite over BG.
  - Bloom: `hi = clip((max(rgb)-0.45)/0.55)*img`; add `gauss(hi,10s)*0.35 + gauss(hi,36s)*0.25` by screen blend.
  - Labelled version: grey leader line from each anchor (+28 px) to a label column at max(anchor x)+150 px, coloured dot, `Lx` in the layer colour, function in white. Title block bottom-left.
- Timing on 2 cores: ~5 min for 16:9, ~6.5 min for 9:16.

## Brightness target
Assume viewers on a MacBook Pro at ~50% brightness in a lit office. The rev A outputs measured too dark: stack median luma 8 and p99.5 125; L3 card median 19.

Targets (8-bit sRGB luma, 960 px wide downsample):
- Background about 16–20, not (8,8,10).
- Board fill about 30–38.
- Signal traces p99.5 ≥ 230.
- Stack: emission about 1.4–1.6× the rev A values, bloom kept the same.
- Ghost layers alpha 0.36/0.28 so the context still reads at low screen brightness.

Check each final with percentiles before delivering.

## Social formats
Alongside the cards and stack, offer these:
- 4:5 2160×2700 (stack, or card cropped to the board) for IG and LinkedIn feed;
- 1:1 2160 for the feed;
- 9:16 2160×3840 stack for stories, with the boards kept out of the top and bottom UI bands.

## Step 5: deliver
- `outputs/layers/`: the cards, `board_only_80pxmm/`, the stack images, an overview jpg; zip it.
- Send the overview, the stack images and the zip.
- If a project is attached, append the pipeline notes (export date, origin, layer map, coverage, colour choices) to its renders doc.

## Critique to give the user
- Which inner layer is hidden in the compact stack.
- What was left off (bottom art) and which colours were lifted.
- That net colouring needs IPC-2581/ODB++.
- Any stale files in the export.
