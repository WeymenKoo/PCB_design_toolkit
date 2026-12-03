"""Board geometry shared by placement, routing prep and finishing.
MPD_DX (mm, environment) widens the USB block: everything at x >= 29.5 mm moves right by DX and the board grows by DX.
Decision 44: board size is free. Use the same MPD_DX for every step of one run."""
import os
DX = float(os.environ.get("MPD_DX", "0"))
X = lambda x: x + DX if x >= 29.5 else x
W, H = 120.0 + DX, 54.0
GAPS = [(X(a), b, X(c), d) for a, b, c, d in [(30, 0, 34, 14), (30, 10, 96, 14), (92, 10, 96, 54), (30, 28, 92, 32), (30, 28, 34, 54)]]
