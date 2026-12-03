# Environment

## Where things ran

| Part | Where | Version / notes |
|---|---|---|
| Generation scripts, pcbnew | Cloud sandbox (Ubuntu 22.04, aarch64 for device shell, x86 container) | KiCad 7 from Ubuntu apt (`kicad`, `kicad-symbols`, `kicad-footprints`); pcbnew SWIG via `/usr/bin/python3` |
| ERC / DRC | Owner's MacBook Air via `kicad_check` tool | KiCad 10.0.6 |
| Autorouter | Cloud sandbox | Freerouting 2.6.0 jar from `freerouting/freerouting` repo (`integrations/KiCad/kicad-freerouting/plugins/jar/`); needs Java 25 (`openjdk-25-jre-headless` from apt). Release downloads from GitHub API were unavailable. |
| Workbook | Cloud sandbox | openpyxl + LibreOffice recalculation |
| Project files | Owner's Google Drive folder `Documents/Project/01 Hardware/Multiprotocol_Debugger` | Synced by copying from the sandbox |

| Router (r4) | Cloud sandbox | KiCadRoutingTools v0.17.4 cloned from GitHub (MIT); `python3 build_router.py` built the Rust module from source in 40 s; needs scipy and shapely |
| Headless DRC | Cloud sandbox | `pcbnew.WriteDRCReport` in KiCad 7 (`gen/drc7.py`) |

KiCad 7 libraries: `apt-get install kicad-footprints kicad-symbols` (needed by `gen_pcb.py` and `gen_sch.py`).

## Datasheet fetching

- `curl` to ti.com, st.com, raspberrypi.com, we-online.com fails from both the container and the device shell (egress allowlist).
- Working route: Claude's built-in browser on the owner's Mac. Open the PDF URL, then in-page
  `fetch(url)` -> blob -> `<a download>` click. Files land in the connected project folder.
  Wait ~6 s between downloads or some are dropped.
- Worked: ti.com (`/lit/ds/symlink/<part>.pdf`), raspberrypi.com (redirects to pip-assets), wch-ic.com
  (`/download/file?id=...`), we-online.com, LCSC (`lcsc.com/datasheet/<C#>.pdf` page embeds a
  `datasheet.lcsc.com/...pdf` link; fetch that).
- Blocked: st.com and st.com.cn in the browser too. Use LCSC copies of ST datasheets.
- LCSC part numbers can map to a different variant than expected (C179171 is W25Q64, not W25Q32).

## Part search

- JLCPCB parts API returns 403 to page scripts. Reading the rendered search page
  (`jlcpcb.com/parts/componentSearch?searchTxt=...`) works; table rows give part #, Basic/Extended, stock.

## Gotchas

- KiCad schematic coordinates must be written with 4 decimals; 2 decimals left pins unconnected.
- `kicad-cli` netlist export is the ground truth for schematic connectivity.
- pcbnew units are nm (`FromMM`, `ToMM`).
- Device shell cannot delete files in connected folders without an explicit permission prompt.
