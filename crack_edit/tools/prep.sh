#!/bin/bash
# 取り直した素材の下ごしらえ。縮小版、切り抜き、奥行き、3DCGの部品をまとめて作る。もうあるものは飛ばすか、同じ中身で作り直す
C=$(cd "$(dirname "$0")/.." && pwd); PY=${PY:-python3}; export OPENCV_LOG_LEVEL=OFF; set -eo pipefail
mkdir -p $C/cache/{i,m,d,v,th,mosh} $C/cg/{f,cm} $C/{tex,out,sheets,tmp}; cd $C
for k in i:縮小版 m:切り抜き d:奥行き; do echo "写真の下ごしらえ ${k#*:}"; $PY tools/prep.py ${k%:*} | tail -n 1; done
for s in thumbs panel_tex eye_tex crys skin_h cmelt_sdf; do echo "部品づくり $s"; $PY tools/$s.py; done
for s in transi:scan_transi transi:scan_heart john:scan_john; do
  if [ -f scans/m/${s%:*}.obj ]; then echo "3Dスキャンの下ごしらえ ${s#*:}"; $PY tools/${s#*:}.py; else echo "scans/m/${s%:*}.obj が無いので ${s#*:} を飛ばした。置き方は README の「組み直す」にある。置いたらもう一度 tools/prep.sh を走らせる"; fi
done
