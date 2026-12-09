#!/bin/bash
# Final renders, run after the opening shot: stills first, then the dusk animation.
PY=/tmp/claude-0/s/516520113390/scratchpad/bvenv/bin/python
cd "$(dirname "$0")"
for st in gallery observatory portals; do nice -n 10 $PY interiors.py $st; done
for st in district_before district_after thermal_before thermal_after home; do nice -n 10 $PY branches.py $st; done
while pgrep -f "render_shot.py open_day" >/dev/null; do sleep 20; done
$PY render_shot.py close_dusk
