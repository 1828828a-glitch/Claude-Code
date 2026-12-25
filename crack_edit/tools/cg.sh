#!/bin/bash
# 3DCGを data/cg_jobs.txt の順に描く。 cg.sh [絞り込みの文字]   例 cg.sh cg_eye  cg.sh st/16
C=$(cd "$(dirname "$0")/.." && pwd); B=${BLENDER:-blender}; command -v "$B" > /dev/null || { echo "Blender が見つからない。BLENDER=/置き場所/blender tools/cg.sh のように、置き場所を頭に付けて走らせる"; exit 1; }
grep -v '^#' $C/data/cg_jobs.txt | grep . | grep -- "${1:-.}" | while read -r s a; do
  echo "### $s $a $(date +%T)"; $B -b --factory-startup -P $C/tools/$s -- $a < /dev/null 2>&1 | grep -E --line-buffered "FRAME|Error|line "
done
