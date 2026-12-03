#!/bin/sh
# Routing pipeline r4. Signals and plane vias by KiCadRoutingTools (MIT, github.com/drandyhaas/KiCadRoutingTools, rip-up router);
# placement prep, plane zones, labels, project rules and DRC by this repo's scripts.
# Rule: between router steps the board is never re-saved by pcbnew 7 (the router then misses existing tracks -> shorts).
# Usage: sh route_krt.sh <rev> <placement.kicad_pcb> <path-to-KiCadRoutingTools> [workdir]
set -e
REV=$1; PLACE=$2; KRT=$3; W=${4:-/tmp/krt_$REV}; HERE=$(cd "$(dirname "$0")" && pwd); K=$HERE/../hardware/kicad; FAB=$HERE/krt_fab.txt
PL="GND GND_TGT GND_CAN +3V3 VTGT +5V_CAN"
COMMON="--layers F.Cu B.Cu --track-width 0.15 --clearance 0.15 --via-size 0.45 --via-drill 0.2 --keepout --keepout-layer User.2 --board-edge-clearance 0.3 --fab-overrides $FAB --max-iterations 3000000"
PWR='--power-nets VBUS +3V3_TGT VTGT_PROBE VSEC_* VLIM_TGT LIM_E PP?_? SEC?_? --power-nets-widths 0.4 0.4 0.4 0.4 0.4 0.4 0.4 0.4'
mkdir -p "$W"
/usr/bin/python3 "$HERE/krt_prep.py" "$PLACE" "$W/in.kicad_pcb"
/usr/bin/python3 "$HERE/route_finish.py" "$REV" "$W/in.kicad_pcb" zones-only >/dev/null 2>&1
cd "$KRT"
set -f
if [ "${ORDER:-fanout-first}" = "fanout-first" ]; then
  # 1) short escape stubs on the signal pins of the dense ICs (reserves the pad exits), 2) plane vias outside pads,
  # 3) signals, 4) rip-up cleanup
  cp "$W/in.kicad_pcb" "$W/fo.kicad_pcb"
  for IC in ${FANOUT_ICS:-U2 U4}; do
    M=stub; case " ${UNDERPAD_ICS:-} " in *" $IC "*) M=underpad;; esac
    python3 qfn_fanout.py "$W/fo.kicad_pcb" --component $IC --output "$W/fo_next.kicad_pcb" --layer F.Cu --width ${FANOUT_W:-0.15} --extension ${FANOUT_EXT:-0.5} --clearance 0.127 \
      --nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" --escape-method $M --via-size 0.45 --via-drill 0.2 --fab-overrides "$FAB" >> "$W/krt_fo.log" 2>&1 && mv "$W/fo_next.kicad_pcb" "$W/fo.kicad_pcb"
  done
  python3 "$HERE/krt_addzones.py" "$K/MPD_auto_${REV}_zones.kicad_pcb" "$W/fo.kicad_pcb" "$W/foz.kicad_pcb"
  python3 route_planes.py "$W/foz.kicad_pcb" "$W/pl.kicad_pcb" --nets $PL --plane-layers In1.Cu In1.Cu In1.Cu In2.Cu In2.Cu In2.Cu --skip-existing-zones --same-net-pad-clearance 0.1 \
    --via-size 0.45 --via-drill 0.2 --track-width 0.25 --clearance 0.15 --layers F.Cu B.Cu --board-edge-clearance 0.3 --fab-overrides "$FAB" > "$W/krt2.log" 2>&1
  python3 route.py "$W/pl.kicad_pcb" "$W/pl1.kicad_pcb" --nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" $COMMON $PWR > "$W/krt1.log" 2>&1
  python3 route.py "$W/pl1.kicad_pcb" "$W/pl2.kicad_pcb" --nets "*" $COMMON $PWR --rip-existing-nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" --max-ripup 8 > "$W/krt3.log" 2>&1 || cp "$W/pl1.kicad_pcb" "$W/pl2.kicad_pcb"
elif [ "$ORDER" = "escape-first" ]; then
  # 1) nets touching the dense ICs escape first, 2) plane vias (never inside pads), 3) remaining signals, 4) rip-up cleanup
  python3 route.py "$W/in.kicad_pcb" "$W/esc.kicad_pcb" --nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" --component ${ESCAPE:-U2} $COMMON $PWR > "$W/krt0.log" 2>&1
  python3 "$HERE/krt_addzones.py" "$K/MPD_auto_${REV}_zones.kicad_pcb" "$W/esc.kicad_pcb" "$W/escz.kicad_pcb"
  python3 route_planes.py "$W/escz.kicad_pcb" "$W/pl.kicad_pcb" --nets $PL --plane-layers In1.Cu In1.Cu In1.Cu In2.Cu In2.Cu In2.Cu --skip-existing-zones --same-net-pad-clearance 0.1 \
    --via-size 0.45 --via-drill 0.2 --track-width 0.25 --clearance 0.15 --layers F.Cu B.Cu --board-edge-clearance 0.3 --fab-overrides "$FAB" > "$W/krt2.log" 2>&1
  python3 route.py "$W/pl.kicad_pcb" "$W/pl1.kicad_pcb" --nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" $COMMON $PWR > "$W/krt1.log" 2>&1
  python3 route.py "$W/pl1.kicad_pcb" "$W/pl2.kicad_pcb" --nets "*" $COMMON $PWR --rip-existing-nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" --max-ripup 8 > "$W/krt3.log" 2>&1 || cp "$W/pl1.kicad_pcb" "$W/pl2.kicad_pcb"
elif [ "$ORDER" = "planes-first" ]; then
  # plane vias first (they need sites next to their pads), then signals with rip-up around them
  python3 "$HERE/krt_addzones.py" "$K/MPD_auto_${REV}_zones.kicad_pcb" "$W/in.kicad_pcb" "$W/inz.kicad_pcb"
  python3 route_planes.py "$W/inz.kicad_pcb" "$W/pl.kicad_pcb" --nets $PL --plane-layers In1.Cu In1.Cu In1.Cu In2.Cu In2.Cu In2.Cu --skip-existing-zones --same-net-pad-clearance 0.1 \
    --via-size 0.45 --via-drill 0.2 --track-width 0.25 --clearance 0.15 --layers F.Cu B.Cu --board-edge-clearance 0.3 --fab-overrides "$FAB" > "$W/krt2.log" 2>&1
  python3 route.py "$W/pl.kicad_pcb" "$W/pl1.kicad_pcb" --nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" $COMMON $PWR > "$W/krt1.log" 2>&1
  # cleanup pass: anything still open may rip up earlier signal routes
  python3 route.py "$W/pl1.kicad_pcb" "$W/pl2.kicad_pcb" --nets "*" $COMMON $PWR --rip-existing-nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" --max-ripup 8 > "$W/krt3.log" 2>&1 || cp "$W/pl1.kicad_pcb" "$W/pl2.kicad_pcb"
else
  python3 route.py "$W/in.kicad_pcb" "$W/sig.kicad_pcb" --nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" $COMMON $PWR > "$W/krt1.log" 2>&1
  python3 "$HERE/krt_addzones.py" "$K/MPD_auto_${REV}_zones.kicad_pcb" "$W/sig.kicad_pcb" "$W/sigz.kicad_pcb"
  python3 route_planes.py "$W/sigz.kicad_pcb" "$W/pl.kicad_pcb" --nets $PL --plane-layers In1.Cu In1.Cu In1.Cu In2.Cu In2.Cu In2.Cu --skip-existing-zones --same-net-pad-clearance 0.1 \
    --via-size 0.45 --via-drill 0.2 --track-width 0.25 --clearance 0.15 --layers F.Cu B.Cu --board-edge-clearance 0.3 --fab-overrides "$FAB" > "$W/krt2.log" 2>&1
  python3 route.py "$W/pl.kicad_pcb" "$W/pl2.kicad_pcb" --nets "*" $COMMON $PWR --rip-existing-nets "*" "!GND" "!GND_TGT" "!GND_CAN" "!+3V3" "!VTGT" "!+5V_CAN" > "$W/krt3.log" 2>&1 || cp "$W/pl.kicad_pcb" "$W/pl2.kicad_pcb"
fi
set +f
cd "$HERE"
# the router writes KiCad 9/10 syntax for new items; pcbnew 7 wants tstamp
sed -E 's/\(uuid "([0-9a-f-]+)"\)/(tstamp \1)/' "$W/pl2.kicad_pcb" > "$W/pl7.kicad_pcb"
/usr/bin/python3 "$HERE/route_finish.py" "$REV" "$W/pl7.kicad_pcb" finish-nozones 2>&1 | grep -E "KiCad unconnected"
rm -f "$K/MPD_auto_${REV}_zones.kicad_pcb"
/usr/bin/python3 "$HERE/drc7.py" "$K/MPD_auto_${REV}.kicad_pcb" 2>&1 | grep -v assert
