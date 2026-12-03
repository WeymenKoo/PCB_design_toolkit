#!/bin/sh
# Run several placement/routing configurations in parallel and print one score line each.
# A configuration is "name DX HALO ORDER [FAR]". Score = KiCad 7 DRC counts. Keep-if-better is decided by the caller.
# Usage: sh sweep.sh <KiCadRoutingTools dir> "g6 6 1.3 planes-first" "g10 10 1.3 planes-first" ...
KRT=$1; shift; HERE=$(cd "$(dirname "$0")" && pwd); K=$HERE/../hardware/kicad; OUT=$HERE/../build/sweep; mkdir -p "$OUT"
for cfg in "$@"; do
  set -- $cfg; N=$1; DX=$2; HALO=$3; ORD=$4; FARV=${5:-0}
  ( export MPD_DX=$DX MPD_HALO_U2=$HALO ORDER=$ORD MPD_FAR=$FARV
    /usr/bin/python3 "$HERE/gen_pcb.py" f "$K/MPD_place_$N.kicad_pcb" > "$OUT/$N.place.log" 2>&1
    sh "$HERE/route_krt.sh" "sw_$N" "$K/MPD_place_$N.kicad_pcb" "$KRT" "/tmp/krt_sw_$N" > "$OUT/$N.route.log" 2>&1
    echo "$N dx=$DX halo=$HALO order=$ORD far=$FARV | $(grep -o 'unplaced.*' "$OUT/$N.place.log" | tail -1) | $(grep -E '^ +[0-9]+ ' "$OUT/$N.route.log" | tr -s ' ' | tr '\n' ';')" > "$OUT/$N.score" ) &
done
wait
cat "$OUT"/*.score
