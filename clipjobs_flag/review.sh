#!/bin/bash
# usage: review.sh vN  -> renders /tmp/flag_vN.mp4 + /tmp/vN_sheet.png (16 frames) + metrics
V=$1; cd /home/user/remo && cp /mnt/project-files/clipjobs/mcoc/flag/plan.json src/plan.json
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
npx remotion render src/index.ts Edit /tmp/flag_$V.mp4 --browser-executable=$B --concurrency=4 --crf=16 --log=error 2>&1 | grep -v "^\s*at " | tail -3
cd /tmp; TS=${TS:-"0.3 1.2 2.6 4.0 5.6 8.0 10.0 11.4 13.5 16.0 19.0 21.5 24.5 26.0 28.0 30.5"}; i=0; IN=""
for t in $TS; do ffmpeg -v error -y -ss $t -i flag_$V.mp4 -frames:v 1 -vf scale=216:-1 /tmp/r_$i.png; IN="$IN -i /tmp/r_$i.png"; i=$((i+1)); done
ffmpeg -v error -y $IN -filter_complex "[0][1][2][3][4][5][6][7]hstack=8[a];[8][9][10][11][12][13][14][15]hstack=8[b];[a][b]vstack" /tmp/${V}_sheet.png
