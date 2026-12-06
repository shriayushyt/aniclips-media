#!/bin/bash
# usage: TS="..." review.sh vN -> /tmp/lca_vN.mp4 + /tmp/lca_vN_sheet.png
V=$1; cd /home/user/lca && cp /mnt/project-files/clipjobs/mcoc/lca/${PLAN:-plan.json} src/plan.json
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
npx remotion render src/index.ts Lca /tmp/lca_$V.mp4 --browser-executable=$B --concurrency=4 --crf=16 --log=error 2>&1 | grep -v "^\s*at " | tail -3
cd /tmp; TS=${TS:-"0.2 1.0 2.4 3.3 5.5 6.8 7.1 7.9 8.4 8.9 9.4 9.9 11.0 12.3 13.6 15.0 16.6 18.5 19.8 21.4 22.5 23.2"}; i=0; IN=""
for t in $TS; do ffmpeg -v error -y -ss $t -i lca_$V.mp4 -frames:v 1 -vf "scale=180:-1,drawtext=text='$t':x=4:y=4:fontcolor=lime:fontsize=16" /tmp/lr_$i.png; IN="$IN -i /tmp/lr_$i.png"; i=$((i+1)); done
ffmpeg -v error -y $IN -filter_complex "xstack=inputs=$i:grid=11x2" /tmp/lca_${V}_sheet.png 2>/dev/null || ffmpeg -v error -y $IN -filter_complex "hstack=$i" /tmp/lca_${V}_sheet.png
