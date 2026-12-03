<!-- Merged from the standalone skill "pcb-product-renders" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# PCB product renders (Blender, headless)

Inputs: Altium Project Outputs (Gerbers + Excellon drill, STEP, pick-and-place, BOM).
Stack: Blender 5.x as the `bpy` Python module, Cycles CPU + OIDN, OCP (OpenCascade) for STEP, gerbonara + skia for Gerbers, shapely + mapbox_earcut for the board mesh.
For layer/routing showcases use the `pcb-layer-showcase` skill instead.

## 0. Confirm before building
Ask once, then go:
- Finish: mask colour, silk colour, surface finish (ENIG/HASL).
- Fit all parts or not.
- Shot list.
- Parts with no 3D body: these get extruded-rectangle stand-ins sized from the datasheet package (L×W×H) and placed from pick-and-place. List them.
- Background for doc shots: white, orthographic, no shadow, no perspective.

## 0b. Where to render: the user's Mac first
The user has a local Blender 5.3 + Metal setup on an Apple-silicon MacBook Air: an MCP server named `blender-local`, with the workspace at `~/Claude/renders` (`tools/blender_mcp.py`, `setup_gpu.py`, `luma.py`).
- If `blender-local` tools are in the session (names contain `blender-local` or `blender_local`), do every render, test render and luma check there, not on cloud CPU.
- Build or modify scenes in the cloud container with `bpy` if that's easier. Then copy the .blend and any bpy scripts into `~/Claude/renders` (request folder access to `~/Claude` and use `device_commit_files`), and call `render` / `run_script` with paths relative to the workspace.
- The flow is `render` (returns a job), then `job_status` with `wait_s` ≤ 100 (repeat as needed), then `preview` to look at the result inline. Read the luma report from the job log.
- One GPU job runs at a time. Run test renders at `res_pct` 25 and `spp` 16 first, then finals at 128 spp.
- `device_bash` is a Linux VM with no Metal, so never use it to render.
- If `blender-local` is missing, say so and point the user to `~/Claude/renders/README.md` (config snippet) before falling back to cloud CPU.
- No manual tiling is needed locally; Cycles auto-tile is set to 2048.

## 1. Brightness target (default for every shot)
Assume the viewer is on a **MacBook Pro at ~50% brightness in a lit office**. Dark, moody renders read as murky there, so render brighter than looks right on a calibrated monitor in a dark room.

Measure the final 8-bit sRGB luma (downsample to 960 px wide, then take percentiles):

| Shot type | p5 | median | p95 | p99.5 |
|---|---|---|---|---|
| Dark studio / tabletop | ≥ 18 | 55–75 | 160–200 | 230–248 |
| White doc shots | — | board area ≥ 70 | — | silk/ENIG not clipped |

Backdrop should sit at about 25–40, not crushed to black. Solder mask faces toward the key light should read 45–60 so mask texture and silk edges survive.

Reference: the rev A renders measured median 34 to 36, p95 67 to 86 and p99.5 about 150. Those are too dim for this target.

How to get there, in order:
1. Raise `view_settings.exposure` (about +0.5 to +1.0 stop over the old 0.5).
2. Lift the backdrop albedo (about 0.04–0.06 instead of 0.020) and the world (about 0.006 instead of 0.0016).
3. Make the fill light about 2× stronger and keep the key the same, so contrast stays but shadows open up.
4. Keep the AgX "Medium High Contrast" look.

Don't fix it in post with a curve: that crushes ENIG and silk highlights.

Check every final with the percentile script. Iterate at 768 px / 16 spp first.

```python
import numpy as np; from PIL import Image
a=np.asarray(Image.open(p).convert('L').resize((960,540))).astype(float)
print(a.mean(),[int(np.percentile(a,q)) for q in (5,50,95,99.5)])
```

## 2. Board textures (from Gerbers)
- Rasterise with gerbonara → SVG → skia at 60 px/mm. **skia treats SVG mm at 90 dpi**: scale `k = ppmm/(90/25.4)`, otherwise textures come out at 15/16 scale and the holes don't line up. Take bounds from the GM1 bounding box (the origin moves between exports).
- Per side, from copper C, mask opening M and silk S:
  - `S = S*(1-M)`.
  - Exposed copper C·M is ENIG (0.98,0.80,0.52 linear).
  - Mask over FR4 (0.013,0.013,0.015); mask over copper (0.024,0.024,0.027).
  - Silk (0.80,0.80,0.78); bare FR4 (0.30,0.26,0.17).
  - Roughness: mask 0.45, silk 0.78, gold 0.24, FR4 0.65.
  - Height `0.40*C + 0.22*mask + 0.38*silk`, blurred, then a Bump node at distance 0.00005 m.
  - Save base colour as sRGB and the other maps as Non-Color.
- Board mesh:
  - Outline: GM1 lines and arcs, endpoints rounded to 1e-3 mm, then `polygonize`.
  - Holes: cut only the NPTH and plated slots; vias are treated as filled and capped.
  - Triangulate with earcut, with planar UVs over the bounds.
  - Material slots: top, bottom, FR4 edge, plated barrel. Thickness from the stackup (1.05 mm on rev A).

## 3. Parts (STEP → glTF)
- OCP: `STEPCAFControl_Reader` → XCAF doc → mesh (deflection 0.01 mm) → `RWGltf_CafWriter`.
- OCP 8 puts containers in `OCP.collections` (`Sequence_TDF_Label`, `IndexedDataMap_TCollection_AsciiString_TCollection_AsciiString`).
- `Bnd_Box.Get()` is missing, so use `GetXMin()` etc.
- Import the glb. The root arrives Y-up: set `rotation_mode='XYZ'` and rotation (-π/2,0,0), because the importer uses quaternions and would ignore the Euler value.
- Delete the STEP's own board body; the textured mesh replaces it.
- Remap STEP colours to a small material set by class and designator:
  - TIN, GOLD, EPOXY (ICs), PLASTIC (connectors), STEEL, LED.
  - RES (R* bodies), MLCC (C* bodies), MARK (pin-1 dots).
- Parent everything to a RIG empty at the board centre (z = -T/2). Call `view_layer.update()` before parenting and set `matrix_parent_inverse`, or the bounding boxes are stale. For bottom shots flip the RIG about Y; it rests on z=0.

## 4. Shots and settings (scene units: metres)
Common: Cycles GPU (Metal, via blender-local) or CPU as fallback, adaptive sampling, OIDN, AgX + Medium High Contrast, 16-bit PNG. Lights have `visible_camera=False`.

Lights (rev A powers; apply section 1 on top):
- key: area 0.30 m at (-0.30,-0.32,0.34), 0.65 W, warm (1,.97,.93);
- top_soft: 0.55×0.40 at (0,0.06,0.42), 0.35 W;
- back_rim: 0.45×0.15 at (0.18,0.38,0.16), 0.75 W;
- kicker: 0.20 m at (0.38,-0.05,0.06), 0.2 W.
- Backdrop: a 3 m plane, roughness 0.6.
- Dimmer light values make the 1-cm-scale board look overexposed fast; change powers in 1.5× steps.

Shots:
- **Hero 3/4** (top and bottom): 100 mm lens, elevation 50°, azimuth -100°, board yaw -18°, f/32, distance 0.265 m, 3840 px.
  - Elevation 31° hid the silkscreen; the user wanted the board text readable, hence 50°.
  - 64 spp, about 15 min per frame on 2 cores.
- **Straight-on dark**: 150 mm lens at 0.43 m, top and bottom.
- **White doc shots**:
  - Orthographic, ortho_scale = board width + about 3.5 mm, resolution y = x·(board h + margin)/(board w + margin), 2400 px wide.
  - World white at 0.85, top_soft 0.9 W, key 0.35 W, `film_transparent`.
  - Composite onto pure white at 300 dpi. No shadow, no perspective.
- **Two-board tabletop**: put the assembly in a collection and use **collection instances** for two copies.
  - Top-up board back-left (yaw -14°), flipped board front-right (yaw +9°).
  - Dark satin table: noise-driven roughness about 0.35–0.55.
  - Camera: elevation 46°, 100 mm, f/14, 4096² so every crop fits.
  - Over 6 GB RAM on CPU: render 4 border quadrants (`use_border`, `use_crop_to_border=False`, 0.02 overlap) and stitch with max-alpha. The seams are invisible.

## 5. Social formats (crop from one master; never composite cut-outs)
Render one generous master per scene and crop it. An early attempt that pasted feathered cut-outs of two separate heroes onto a new backdrop produced foggy halos; don't do that.

| Use | Size | Notes |
|---|---|---|
| 16:9 (YouTube, slides, LinkedIn landscape) | 3840×2160 | |
| 1:1 (IG feed, LinkedIn) | 2160×2160 | |
| 4:5 (IG and LinkedIn portrait feed; best feed reach) | 2160×2700 | |
| 9:16 (IG / LinkedIn story, Reels) | 1440×2560 or 2160×3840 | keep the boards out of the top ~250 px and bottom ~340 px (per 1920 tall) for UI |
| White doc / brochure | 2400 px wide, 300 dpi | |

- Frame the master so the boards sit inside the 4:5 and 9:16 safe areas.
- Export as JPG at quality 92 (4:4:4 chroma) for social, PNG for docs.

## 6. Package
- One `.blend` with textures packed: one scene per shot, all sharing the assembly collection, so the user can re-render on a GPU (set 128 spp there).
- Deliver: 4K heroes, straight-on shots, white shots, tabletop master and crops, the .blend.
- Note the stand-in parts so the user can add real models in Altium.

## 7. Time
Prefer the local Metal path (section 0b). Only when falling back to the 2-core cloud CPU, say the timing up front:
- about 15 min per 4K hero at 64 spp;
- about 7 min per white shot;
- about 30 min for the 4096² tabletop.
