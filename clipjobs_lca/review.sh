#!/bin/bash
# usage: PLAN=plan.json TS="..." review.sh vN -> /tmp/uad_vN.mp4 + sheet
V=$1; cd /home/user/lca && cp /mnt/project-files/clipjobs/mcoc/uad/${PLAN:-plan.json} src/uplan.json
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
npx remotion render src/index.ts Uad /tmp/uad_$V.mp4 --browser-executable=$B --concurrency=4 --crf=16 --log=error ${FRAMES:+--frames=$FRAMES} 2>&1 | grep -v "^\s*at " | tail -3
cd /tmp; TS=${TS:-"0.15 0.5 1.1 2.6 3.9 5.0 6.4 7.3 8.1 9.3 10.3 12.5 12.6 13.2 14.3 16.4 17.3 19.0 20.6 22.0 23.3 24.5"}; i=0; IN=""
for t in $TS; do ffmpeg -v error -y -ss $t -i uad_$V.mp4 -frames:v 1 -vf "scale=180:-1,drawtext=text='$t':x=4:y=4:fontcolor=lime:fontsize=16" /tmp/ur_$i.png; IN="$IN -i /tmp/ur_$i.png"; i=$((i+1)); done
ffmpeg -v error -y $IN -filter_complex "xstack=inputs=$i:grid=11x2" /tmp/uad_${V}_sheet.png
