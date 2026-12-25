#!/bin/bash
# 描画。 render.sh a|b|s [範囲[,範囲]] [プロセス数]   a=crack_MV  b=A MAD JUSTICE  s=THE CRACK EDIT   範囲はコマ番号で 2100-2147 のように書く
# 完成コマは out/a、out/b、out/s に入る。頭に RES=.25 を付けると4分の1の試写になり、out/a_.25 のように分かれて入る。STEP=4 も付けると、高揚のほかの区間は4コマに1コマだけ描く。s には効かない
C=$(cd "$(dirname "$0")/.." && pwd); PY=${PY:-python3}; k=$1; r=$2; n=${3:-4}; export OPENCV_LOG_LEVEL=OFF RES=${RES:-1}
O=$C/out/$k; [ "$RES" = 1 ] || O=${O}_$RES; q(){ grep -v -i -E "warn|corrupt|premature" | cut -c1-420; }; cd $C/film
case $k in
 a) FILM=film_a SCORE=score_a $PY rend.py $O ${r:-0-} $n 2>&1 | q;;
 b) FILM=film_b SCORE=score_b FIRST=NUM,TEK,PER $PY rend.py $O ${r:-0-} $n 2>&1 | q;;
 s) rm -f $O/used.json; for p in ${r:-240-623 768-1055 1248-1487 0-239,624-767,1056-1247,1488-1919}; do ADD=1 SCORE=score $PY render.py $O $p $n 2>&1 | q; done;;      # 空虚の場面は、直前の高揚の仕上げ前のコマを読む。高揚を先に描いておくと速い
 *) sed -n 2,3p "$C/tools/render.sh"; exit 1;;
esac
