# pd-paintings

画家の名前を渡すと、公開ドメインの作品を美術館の公式 API で探して、画像と出典を一緒に保存するプラグイン。

Claude に「ゴッホの絵を保存して」と頼むと、pd-paintings スキルが最大4つの美術館を探して番号つきの一覧を出す。選んだ作品は画像として保存され、題名、作者、制作年、所蔵先、権利、元のページが credits.txt と credits.csv に残る。

公開ドメインの絵画を落とせるサイトとして Artvee がよく紹介されるが、robots.txt で Anthropic と Claude を名指しで断っている。このプラグインは Artvee を使わず、美術館が公開している API だけを使う。

## 入れ方

配布元を登録していなければ、先に一度だけ登録する。

```bash
claude plugin marketplace add 1828828a-glitch/Claude-Code
claude plugin install pd-paintings@harness-kit
```

Python 3.9 以上で動く。Pillow があれば保存した画像の縮小一覧も作る。配布元のリポジトリでは .claude/skills/pd-paintings からリンクで読むので、プラグインを入れなくても使える。

## 探しに行く所

| 所蔵先 | 鍵 | 公開ドメインの見分け方 |
| --- | --- | --- |
| The Metropolitan Museum of Art | 不要 | isPublicDomain |
| Cleveland Museum of Art | 不要 | CC0 |
| SMK, Statens Museum for Kunst | 不要 | public_domain と権利の URL |
| National Gallery of Art, Washington | 不要 | 公開データの openaccess |

ワシントン・ナショナル・ギャラリーは、初回に公開データ約175MBを取り込む。取り込むまでは頼まれたときだけ探す。画像は robots.txt の求めに合わせて10秒に1枚ずつ落とす。

Rijksmuseum とシカゴ美術館は入れていない。Rijksmuseum の画像を配る iiif.micr.io は robots.txt で Anthropic のエージェントを断っている。シカゴ美術館の画像サーバーは、名乗りに Claude を含む取得に 403 を返す。

## 中身

| ファイル | すること |
| --- | --- |
| skills/pd-paintings/SKILL.md | Claude が読む手順。綴りの直し方、一覧の見せ方、渡し方 |
| skills/pd-paintings/scripts/artsave.py | find、save、get の3つのコマンド |
| skills/pd-paintings/scripts/museums.py | 所蔵先ごとの検索と、作者の突き合わせ |

## 自分で回す

```bash
python3 skills/pd-paintings/scripts/artsave.py get "Vincent van Gogh" --out ~/Pictures/gogh
python3 skills/pd-paintings/scripts/artsave.py find "Katsushika Hokusai" --kind print --out ~/Pictures/hokusai
python3 skills/pd-paintings/scripts/artsave.py save --out ~/Pictures/hokusai --pick 1-5
```
