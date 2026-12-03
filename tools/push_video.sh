#!/bin/bash
# tools/push_video.sh <name> <mp4> <meta.json> <channel>  -> гілка vid-<name> і запуск upload_video.yml
set -e
N=$1; MP4=$2; META=$3; CH=$4
T=$(mktemp -d); cp "$MP4" $T/video.mp4; cp "$META" $T/meta.json
cd $T && git init -q && git checkout -q -b vid-$N && git add . && git -c user.name=provse-bot -c user.email=bot@users.noreply.github.com commit -qm "vid $N"
git push -q -f https://github.com/denfidiriv-cmyk/provse-autopilot.git vid-$N
gh api -X POST repos/denfidiriv-cmyk/provse-autopilot/actions/workflows/upload_video.yml/dispatches -f ref=main -f inputs[name]=$N -f inputs[channel]=$CH -f inputs[privacy]=public
echo dispatched $N $CH
