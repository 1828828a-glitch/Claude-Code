# crack edit

クラックの短い高揚と、そのあとに来る空虚を題材にした映像3本を組み立てるコード。写真や版画を切り貼りし、3DCGを描き、曲の打音に合わせて1コマずつ合成する。動画を生成するAIは使っていない。

| 記号 | 映像 | 長さ | 曲 | おもに直すファイル |
| --- | --- | --- | --- | --- |
| a | crack_MV | 93秒 | crack_MV.mp3、135BPM | score_a.py、edl_a.py、film_a.py |
| b | A MAD JUSTICE | 58秒 | crack_MV_A_MAD_Justice.mp3、160BPM | score_b.py、edl_b.py、film_b.py |
| s | THE CRACK EDIT | 64秒 | music.py で作る音、150BPM | score.py、edl.py、master.py、voids.py |

表の .py のファイルは、どれも film フォルダにある。3本とも激しい点滅が続くので、冒頭に置いた警告の画面は外さない。

## ここに無いもの

完成した動画、a と b の曲、写真や記録映像そのもの、3DCGのコマは入れていない。大きいうえに、このリポジトリは誰でも読めるからだ。

素材は data の一覧から取り直せるし、3DCGも tools のスクリプトで描き直せる。手元で用意するのは、曲のMP3と、次に書く3Dスキャン2点だけ。

作業中のファイルは raw、cache、vid、cg、out などに溜まる。どれも .gitignore に書いてあり、リポジトリには入らない。曲や動画は、mp3、wav、mp4、mov などの形なら、crack_edit の中のどこに置いても入らない。外に置くと入ってしまうので、必ずこの中に置く。

## 組み直す

Python 3.13、ffmpeg 6.1、Blender 5.1.2 で動かした。取り直す素材が4GBほど、縮小版や切り抜きや3DCGなど途中で作る絵が1.4GBほど。1080pのコマは1本で6.5GBから11GBになる。

3Dスキャン2点は tools/fetch.py では取れない。先に crack_edit の中に scans/m というフォルダを作り、配布元のページから自分でダウンロードし、zip の中の .obj を取り出して、下の名前で置く。

| 置き場所 | 配布元 |
| --- | --- |
| scans/m/transi.obj | https://threedscans.com/musee-des-monuments-francais/le-transi-de-rene-de-chalon/ |
| scans/m/john.obj | https://threedscans.com/bode-museum/haupt-johannes-des-taufers-in-einer-schussel/ |

あとは上から順に走らせる。終わりの3行は crack_MV の例で、a を b や s に替えればほかの2本もできる。

```bash
cd crack_edit
pip install -r requirements.txt

python3 tools/fetch.py all                               # 素材を取り直す。あるものは飛ばす
ffmpeg -i 元の曲.mp3 -ar 48000 -c:a pcm_s24le mv/a.wav     # 曲をWAVに直す。b の曲は mv/b.wav に書き出す

tools/prep.sh                                            # 縮小、切り抜き、奥行きの推定、3DCGの部品
BLENDER=/置き場所/blender tools/cg.sh                     # 3DCGを描く
python3 tools/mosh.py                                    # 倒れる建物の動きで部屋の絵を引きずる。s だけで使う
python3 film/music.py                                    # s の音を作る

RES=.25 tools/render.sh a                                # 4分の1の大きさで試写
tools/render.sh a                                        # 1080pで描く
tools/encode.sh a                                        # deliver に高画質版と軽量版の MP4 を書く
```

グラフィックボードの無い4コアの機械で、下ごしらえに10分、3DCGにぜんぶで3時間、1080pの描画は1本に6分から11分かかった。

## 素材の一覧

コードでは a(544) や Q(1325) のように、番号で写真を呼ぶ。数字は data/stills.json の n と同じ。この a は写真を置く関数の名前で、映像の記号とは別のもの。

- data/stills.json は、使った写真、絵画、版画の483点。題名、所蔵、権利、配布元のページ、画像のURL、どの映像に出るかを書いてある。映像の欄が空の4点は、3DCGの瞳と聖堂の床に貼った
- data/stills_more.json は、集めたが使わなかった候補の775点。本物の人の顔が写っていないかは、確かめ切っていない
- data/clips.txt は、Internet Archive の記録映画から抜いた49区間。うち ivy_3452 と hands_181 は予備で、いまの3本には映らない
- data/nasa.json は、NASA の映像16本
- data/hdri.txt は、部屋や路地に使った全天球写真21点
- data/cg_jobs.txt は、3DCGの描画の一覧
- 書体、床や壁の質感写真、推定に使うモデル、s に入れた歌声の録音は、tools/fetch.py の頭に入手先を書いてある
- sources は、動画と一緒に渡した出典一覧。3本ぶんある

## 直し方

カットの切り替わりを変えるなら、a は score_a.py、b は score_b.py の PAT を書き換える。1小節を16文字で書いた譜面で、文字の意味は song.py の頭にある。

映すものを変えるなら edl_a.py と edl_b.py を開く。小節ごとに、bk で素材を並べてある。譜面でマスの数を変えたら、こちらの素材も同じ数にそろえる。マスは切る印のある場所のこと。x、L、R、B は1文字で1つ、続いた : や ! は何文字でも1つ。b の8小節から先は自動で配るので、そろえなくていい。

切る印を増やすと、いまの3本に出番の無かった素材が呼ばれることがある。手元に無ければそのコマは緑一色になり、描き終わりに、足りない素材と、それを取るコマンドが出る。

1カットだけ差し替えるときは、まず python3 film/score_a.py 39 のように小節の番号を付けて走らせ、カットの頭のコマ番号を調べる。次に edl_a.py の終わり近く、miss で始まる行の手前に、その番号で1行足す。

```python
P[2119]=s(a(399,fx=.60,fy=.45,z=1.9),"wl")
```

2119コマ目から始まるカットに399番のロケットの写真を置き、1.9倍に寄せた例。wl は見た目の名前で、白熱した地に輪郭だけが焼け残る。a の中の fx と fy は寄る中心の位置で、左上が0、右下が1になる。

見た目の名前は base.py の LOOK に並ぶ。効果は同じファイルの f で始まる関数で、例の行なら "wl" のうしろに ,fx=fr(.01) と足す。こちらの fx は位置ではなく効果を指す。

警告と空虚の場面は film_a.py と film_b.py に書いてある。画面の文字も同じ2つだが、a の高揚に重ねる文字の一部は edl_a.py と edl.py。左下の字幕を墨と白のどちらで刷るかは、film/cap.json に書いた。7-1 は7小節の1番目のカットで、true が墨、false が白。字幕の出る小節で絵や切る印を変えたら、ここも直す。ひび、溶け、ビデオの乱れといった絵の壊し方は eng.py を見る。

s は作りが違う。切り替わりは score.py の CUTS、映すものは edl.py の E、空虚の場面と警告は voids.py で直す。a もこの E の素材を多く借りているので、E を直すと a の絵まで変わる。

打音の表は mv の ev_a.json と ev_b.json。曲のファイルを替えたら、mv/grid.py の SONGS に書いた曲の速さと、最初の小節が始まる秒数を直し、python3 mv/events.py を走らせる。コマ数と小節の位置は、そこから計算し直される。いまの数字は mv/on.py で測って決めた。小節の並びまで変わる曲なら、譜面と場面の区切りも score_a.py か score_b.py で書き直す。

直したら、変えた範囲だけを小さく描いて並べて見る。

```bash
RES=.25 tools/render.sh a 2100-2147
python3 film/sheet.py out/a_.25 2100 2147 sheets/a.jpg
```

範囲はカンマで並べてもいい。2100- のように終わりを省くと、最後まで描く。場面ごとのコマ番号は、a なら python3 film/score_a.py、b なら python3 film/score_b.py を番号なしで走らせると並ぶ。s は1小節が48コマなので、小節の番号に48を掛けると、その小節の頭のコマ番号になる。

空虚の場面には、高揚のコマが映り込む。要るコマがまだ無いか、コードを直す前のものなら、その場で自動的に描かれる。範囲を絞ると1コマに倍ほどの時間がかかるのは、そのため。

写真を足すときは、data/stills.json に1453以降の番号で1件書き足す。書き方はほかの行にそろえ、ファイル名の頭には met や nasa のような所蔵元の印を付ける。そのあと次の順に走らせると、a や Q で呼べるようになる。

```bash
python3 tools/fetch.py stills 1453
python3 tools/prep.py i
python3 tools/focus.py
```

丸いものを画面の真ん中に据える o で呼ぶなら、円の位置も要る。python3 tools/circ.py circ.jpg 1453 を走らせ、sheets/circ.jpg で緑の円が合っているかを見てから、film/circ_auto.json に出た値を film/circ.json へ写す。

奥行きを使うなら tools/prep.py の D に番号を書き足し、python3 tools/prep.py d を走らせる。切り抜きは M に書き足し、python3 tools/prep.py m を走らせる。

出典一覧は、描いたコマに映った素材の記録から作る。範囲を絞って描くと記録もその範囲だけになるので、先に全編を試写しておく。

```bash
python3 tools/credits.py a sources/crack_MV_edit_sources.txt out/a_.25/used.json
```

カット数、素材数、打音とのずれは measure2.py で、書き出した動画の絵と音のずれは check_av.py で測れる。

```bash
python3 film/measure2.py a out/a_.25/used.json      # s は python3 film/measure.py out/s_.25
python3 tools/check_av.py deliver/crack_MV_edit_1080p.mp4 mv/a.wav out/a/%04d.png 2791
```

2行目の終わりの数字は全体のコマ数。b は1742、s は1920にする。

## 守ること

素材に使うのは、パブリックドメインか CC0、または公開に制限がないと示されたものだけ。film/block.json に並ぶ番号は権利を確かめられなかった画像で、呼んでもエラーになり、画面には出ない。

顔のわかる本物の人は映さない。顔、手、体は、彫刻と絵と版画と3DCGで描く。実写の人が入るのは、作業員の手袋や、戦闘機の風防の奥のヘルメットのように、誰なのかわからないものだけ。写真では21、47、269、1398がそれにあたる。18と401は、作業員の入らない所だけに寄せた。寄り方か見た目を変えたら、必ず目で確かめる。tools/faces.py に番号を渡すと、顔らしいものが写っている写真の番号が並ぶ。

記録映像にも人が出てくる。hands2_311 の左上には作業員がいる。a では右下の炎だけに寄せた。その寄り方は edl_a.py の FLAME に、写真の18と401の寄り方は CROP に書いた。s の786コマと1257コマ、b の1005コマから始まるカットは寄せずに使っていて、作業員は崩れた升目や割れたガラスに隠れている。ここの壊し方を変えるなら、FLAME と同じように寄せる。

次の映像には、顔のわかる人や大きく写る人が出てくる。使うのは下の秒数だけにする。この中にも操縦士の袖や豆粒ほどのヘルメットは入るが、顔は見えない。

| 映像 | 使ってよい秒数 |
| --- | --- |
| ivy_2647 | 0から3.9 |
| snapper_408 | 0から2.5 |
| hands3_99 | 1.0から終わり |
| hands_215 | 2.5から終わり |
| MSFC_NG | 105から182 |
| AFRC_2026_14324 | 207から220、252から280、292から355、383から433 |
| Webb | 22から54、74から98 |

a と b の曲の権利は確かめていない。どこかに公開する前に、権利を持つ人に確かめる。
