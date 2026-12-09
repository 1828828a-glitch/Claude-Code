# match-cut

公開ドメインの画像だけで、マッチカット動画を作るプラグイン。円なら車輪、時計、硬貨、月が、画面の同じ位置で同じ大きさのまま次々に入れ替わる。編集ソフトも素材の購入も要らない。

Claude に「円のマッチカットを5秒で作って」と頼むと、match-cut スキルが図書館や美術館など9つの所蔵先から画像を探し、形を見つけて揃え、mp4 に書き出す。形の見つけ違いは Claude が一覧の画像を見て外し、最後に重ね合わせの確認画像で揃い具合を確かめてから渡す。

## 入れ方

配布元を登録していなければ、先に一度だけ登録する。

```bash
claude plugin marketplace add 1828828a-glitch/Claude-Code
claude plugin install match-cut@harness-kit
```

ffmpeg と、Python の OpenCV、numpy、Pillow が要る。Python の分は pip install -r skills/match-cut/requirements.txt で入る。配布元のリポジトリでは .claude/skills/match-cut からリンクで読むので、プラグインを入れなくても使える。

## 探しに行く所

| 所蔵先 | 鍵 | 公開ドメインの見分け方 |
| --- | --- | --- |
| Wikimedia Commons | 不要 | 構造化データの著作権の状態とライセンス |
| Europeana | 任意 | Public Domain Mark か CC0 |
| Internet Archive | 不要 | licenseurl が公開ドメイン。投稿者の自己申告 |
| Library of Congress | 不要 | No known restrictions on publication |
| Smithsonian Open Access | 任意 | CC0 |
| The Met | 不要 | isPublicDomain |
| New York Public Library | 要る | publicDomainOnly で検索 |
| NASA Image and Video Library | 不要 | 米国では著作権の対象外。説明に著作権表示があるものは外す |
| National Gallery of Art | 不要 | 公開データの openaccess |

Rijksmuseum は 0.1.1 で外した。画像を配る iiif.micr.io の robots.txt が、Anthropic のエージェントを名指しで断っている。

鍵の環境変数は SMITHSONIAN_API_KEY、NYPL_API_TOKEN、EUROPEANA_API_KEY。無ければ、NYPL は飛ばし、スミソニアンと Europeana は共用のお試し鍵で回す。スミソニアンのお試し鍵は回数制限にすぐかかるので、api.data.gov で無料の鍵を取っておく。

## 中身

| ファイル | すること |
| --- | --- |
| skills/match-cut/SKILL.md | Claude が読む手順。形の決め方、一覧の見方、外す画像の基準 |
| skills/match-cut/scripts/matchcut.py | search、detect、pick、render、make の5つのコマンド |
| skills/match-cut/scripts/sources.py | 9つの所蔵先の検索と、公開ドメインかどうかの確認 |
| skills/match-cut/scripts/shapes.py | 形の検出、位置と大きさと向きの揃え、確認用の一覧 |

円はハフ変換で候補を出し、輪の上で明るさや色の変わる向きが中心から外へ揃っているかを見る。硬貨や時計なら縁に1ピクセル単位で乗る。

多角形と星は輪郭を折れ線で近似して点を出す。輪郭が折れ線にどれだけ収まるかに加えて、三角なら角の大きさ、四角なら直角かどうか、星なら星形の型との近さを見る。こちらはまだ試作で、写真の中の空の切れ端や額縁の角も拾う。三角で試したときは、使えると判定した11枚のうち本物は3枚だった。どちらの形でも、一覧を見て選ぶ手順は省かない。
