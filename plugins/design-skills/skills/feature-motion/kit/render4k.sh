#!/bin/bash
# Финальный 4K-рендер кусками по 3 с в несколько потоков; готовые куски пропускаются, так что после обрыва
# просто запусти снова. Потоки: Mac на Apple Silicon — 3 (≈ ×2,9), облачный контейнер с 8 ГБ — не больше 2 (Target crashed).
# Частота и смаз — по §7.2а: 120 к/с без смаза; 60 к/с со смазом 2–3 — только по просьбе. SPEED — темп таймлайна, а не ускорение файла.
# SCALE — множитель кадра сцены: 2 — 4K из сцены 1920×1080; 1 — исходный размер сцены, если выдача в нём (§7.2а).
# usage: bash kit/render4k.sh work/scene.html out [mblur=1] [fps=120] [workers=2] [speed=1] [scale=2]
S=$1; O=${2:-out}; MB=${3:-1}; FPS=${4:-120}; W=${5:-2}; SPEED=${6:-1}; SC=${7:-2}; mkdir -p $O
DUR=$(node -e "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files','--enable-unsafe-swiftshader']});const p=await b.newPage();await p.goto('file://'+require('path').resolve('$S'));await p.waitForFunction('window.__ready===true',null,{timeout:120000});console.log(await p.evaluate('window.__duration')/$SPEED);await b.close()})()")
N=$(python3 -c "import math;print(math.ceil($DUR/3))")
worker(){ for i in $(seq $1 $W $((N-1))); do
  f=$((i*3)); t=$(( (i+1)*3 )); o=$O/s4k_$(printf %02d $i).mp4; [ -f $o ] && continue
  node kit/render.cjs $S $O/tmp4k_$i.mp4 --scale $SC --mblur $MB --fps $FPS --speed $SPEED --crf 14 --from $f --to $t > $O/s4k_$i.log 2>&1 && mv $O/tmp4k_$i.mp4 $o
done; }
for k in $(seq 0 $((W-1))); do worker $k & done; wait
echo "готово кусков: $(ls $O/s4k_*.mp4 | wc -l) из $N"
