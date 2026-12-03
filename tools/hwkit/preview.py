"""Board preview images through kicad-cli and rsvg-convert (both optional; returns None when missing)."""
import os, shutil, subprocess, tempfile

VIEWS = {"top": ("F.Cu,F.Fab,F.CrtYd,Edge.Cuts", False), "bottom": ("B.Cu,B.SilkS,Edge.Cuts", True), "copper": ("F.Cu,B.Cu,In1.Cu,In2.Cu,Edge.Cuts", False)}


def render(board, out_png, view="top", width=1600):
    if not (shutil.which("kicad-cli") and shutil.which("rsvg-convert")): return None
    layers, mirror = VIEWS[view]
    with tempfile.TemporaryDirectory() as t:
        svg = os.path.join(t, "b.svg")
        cmd = ["kicad-cli", "pcb", "export", "svg", "--layers", layers, "--exclude-drawing-sheet", "--page-size-mode", "2", "-o", svg, board]
        if mirror: cmd.insert(4, "--mirror")
        subprocess.run(cmd, capture_output=True)
        if not os.path.exists(svg): return None
        subprocess.run(["rsvg-convert", "-w", str(width), "-b", "white", svg, "-o", out_png], capture_output=True)
    return out_png if os.path.exists(out_png) else None
