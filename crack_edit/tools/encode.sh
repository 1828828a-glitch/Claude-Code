#!/bin/bash
# 書き出し。 encode.sh a|b|s   1080pの高画質版と720pの軽量版を2パスで書き出し、deliver に置く。音は、a が mv/a.wav、b が mv/b.wav、s が audio/mix.wav
C=$(cd "$(dirname "$0")/.." && pwd); D=$C/deliver; A2=320k; PY=${PY:-python3}
n(){ $PY -c "import json;print(json.load(open('$C/mv/ev_$1.json'))['N'])"; }                             # 曲の長さから決まる全体のコマ数
CT="-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv"
case $1 in
 a) W=$C/mv/a.wav; N=$(n a); G=-2.5dB; T="crack_MV"; O=crack_MV_edit; R1=${R1:-7750k}; R2=${R2:-2350k};;            # 2.5dB下げるのは、AACにしたときに音が割れるのを防ぐため
 b) W=$C/mv/b.wav; N=$(n b); G=0dB; T="A MAD JUSTICE"; O=a_mad_justice_edit; R1=${R1:-12400k}; R2=${R2:-3300k};;
 s) W=$C/audio/mix.wav; N=1920; G=0dB; T="THE CRACK EDIT"; O=the_crack_edit; R1=${R1:-11350k}; R2=${R2:-2950k}; A2=192k;;
 *) sed -n 2p "$C/tools/encode.sh"; exit 1;;
esac
mkdir -p $D $C/tmp; cd $C/tmp
S=$C/out/$1/%04d.png
enc(){ # 出力 幅高 映像ビットレート 最大 バッファ level 音
  local V="scale=$2:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p"
  local X="-c:v libx264 -preset slower -profile:v high -level $6 -b:v $3 -maxrate $4 -bufsize $5 -x264-params aq-mode=3:aq-strength=0.85:psy-rd=1.0,0.12:deblock=-1,-1:rc-lookahead=60"
  ffmpeg -y -v error -framerate 30 -i $S -vf "$V" $X $CT -pass 1 -passlogfile $1 -an -frames:v $N -f null /dev/null && \
  ffmpeg -y -v error -framerate 30 -i $S -i $W -map 0:v -map 1:a -vf "$V" $X $CT -pass 2 -passlogfile $1 -af volume=$G -c:a aac -b:a $7 -ar 48000 -movflags +faststart -metadata title="$T" -frames:v $N $D/$1.mp4 && echo "$D/$1.mp4 $(stat -c %s $D/$1.mp4) バイト" || echo "$1 を書き出せなかった。${S%/*} のコマと $W があるかを確かめる"
}
enc ${O}_1080p 1920:1080 $R1 50000k 62500k 4.2 320k
enc ${O}_720p_light 1280:720 $R2 12000k 14000k 4.0 $A2
