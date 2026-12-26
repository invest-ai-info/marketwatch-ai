# 🤖 自動売買の研究日誌 — 運用SOP（2026-12-19〜）

（routine `autotrade-lab-daily（自動売買の研究日誌）`＝毎朝 06:10 JST はこの手順に従う。元の `signal-lab-daily` はシグナルの研究の指示文のまま止めてある＝有効に戻さない。人が編集する手順書＝SYNC_FILES 入り）

> オーナー（2026-12-19）：「昨日シグナル研究を停止させたので、それを自動売買の研究に変えて毎日記事を書いていってください」「研究日誌の内容は、シグナル研究ではなく、自動売買の研究にするということです」。
> シグナルの研究は 2026-12-18 に幕引きした（`PILLAR_PREREG.md`「SW2」）。研究日誌（`guide-signal-lab-NNN.html` の連番）は続け、**中身を「自動売買の研究」に入れ替える**。

## 0. 何を書くか（ひとことで）

**毎朝1本、「機械に任せられる売買の決まり」を1つ取り上げ、過去のデータで確かめた結果を記事にする。**
材料は今までどおり Actions の `method-lab.yml` が毎晩作る「今日の新しい方法」（`method-lab.json` の `batches["<D>"]`）。
この方法は、どれも「条件・入る時・損切り・手じまい」が全部決まっていて人の判断が入らない＝**そのまま自動売買の決まりとして書ける形**になっている。
シグナルの研究との違い：

| | シグナルの研究（〜#183） | 自動売買の研究（#184〜） |
|---|---|---|
| 主役 | サイトのシグナル・登録した仮説の途中経過 | 今日の新しい売買の決まり（機械で動かす形） |
| 読む人に渡すもの | 「この場面のシグナルは成績がどうか」 | 「この決まりを機械に任せたら、過去ではどうだったか・機械にするときどこでつまずくか」 |
| 前向きの記録 | 前向きトラッカー表（仮説52本） | 研究中の方法の一覧（`<!-- MW:RESEARCH_LIST -->`）＋自動化の候補くらべへのリンク |
| やらないこと | — | スイープ・登録（`signal_lab_sweep`／`register`）・トラッカー表・出口の相性の回・朝1記事の選び方 |

決まり（何を試し・何を合格とし・何を外すか）は**変えない**＝`PILLAR_PREREG.md`「毎日の新しい方法と入れ替え」（第2版）と「100万円の物差し」（第3版）のまま。変えるのは**記事の書き方と見出し**だけ（新しい検証ではないので事前登録の追加は無い）。

## 1. 毎朝の手順（06:10 JST）

```bash
# 固定の道具を元に戻す（誰も編集しない）
git checkout -- signal_lab_verify.py signal_lab_tracker.py method_lab.py method_lab_verify.py research_rotation.py \
  check_plain_japanese.py finalize_signal_lab.py publish_article.py check_site_consistency.py svg_layout_check.py
# 1) tracker の日付だけそろえる（finalize_signal_lab.py が「今日 update してコミット済み」を求めるため。記事には使わない）
#    週1回の番付の見直しは 2026-12-26 の回で止めた（オーナー「見直しを止める」・WEEKLY_AUTO=False）＝update の中では動かない
python signal_lab_tracker.py update --date <D>
# 2) 今日の新しい方法の候補があるか（無いときだけ自分で作る：pip install yfinance && python method_lab.py daily --for-date <D>）
python -c "import json;b=json.load(open('method-lab.json'))['batches'];print('<D>' in b)"
#    それも失敗したら REVIEW.md に「method-lab の候補が無い」と1行書き、その日は公開しない（シグナルの題材に戻らない）
# 3) 1つ入れて1つ外す（同じ日に2回動かしても2回目は何もしない）
python research_rotation.py daily --date <D>
# 4) 下書きを書いたあとで、表と箱と100万円の試算を差し込む（何度動かしてもよい）
python research_rotation.py report --date <D> --into drafts/draft-signal-lab-NNN.html
# 5) 検査（全部緑で公開へ）
python signal_lab_verify.py drafts/draft-signal-lab-NNN.html drafts/labnotes/lab-NNN-claims.json; echo EXIT=$?
python method_lab_verify.py drafts/draft-signal-lab-NNN.html drafts/labnotes/lab-NNN-method-claims.json; echo EXIT=$?
python check_plain_japanese.py drafts/draft-signal-lab-NNN.html; echo EXIT=$?
python svg_layout_check.py drafts/draft-signal-lab-NNN.html; echo EXIT=$?
```

- 番号 NNN・台帳（`signal-lab-ledger.md`）・下書きの置き場所・claims の形・「直せる赤」・コンプラ Opus の2段（確認→修正→別の Opus の独立確認）・PUSH-MAIN は、今までの研究日誌と同じ（`SIGNAL_LAB_SOP.md`「🆕 毎日の新しい方法の回」の「claims」「数字の書き方」「言い方」「コミット」「台帳の行」「エスカレ」と「直せる赤」の節）。
- `lab-NNN-claims.json` は `{"article_id":"NNN","asof":"<生成時刻>","claims":[]}` でよい（signals-log の数字は使わない）。
- 書き方の改善メモ `drafts/method-writing-notes.md` は今までどおり**書く前に読み・公開のあとで1行足す**。初心者の読者役（model=sonnet・Read だけ）も今までどおり呼ぶ。

## 2. 記事の形（手本の HTML の構造は `guide-signal-lab-015.html`・文体はやさしい日本語）

1. **題名**＝問いの形＋回数＋`【研究日誌 #NNN】`（トップページがこの形を読むので変えない）。例「株価指数を月末の下げで買う決まりは、機械に任せても通じる？ 過去1,667回で確かめた【研究日誌 #184】」。h1・カード題名も同じ。
2. **30秒まとめ**（`SIGNAL_LAB_SOP.md` の決まりのまま＝% は書かない・損益は「損切り幅の0.20倍のもうけ」の形）。最後の1行は必ず「これは機械に任せる決まりを過去のデータで確かめた研究の記録で、売買をすすめるものではありません」。
3. **今日の自動売買の決まり**（見出しは問いの形でもよい）＝`chosen` の中身を、機械に渡す注文の形の箱にまとめる（言葉で・数字は claim にあるものだけ）：
   - 対象（`universe_ja`）／向き（買い・売り）
   - 入る条件（`conds_ja`）＝「その日の終値が出たあとに判断する」
   - 入る時＝次の日の始値／損切り＝ATR（ふだんの1日の値動きの幅）の1.5倍／手じまい（`exit_ja`）
   - 同じ方法・同じ銘柄で持っている間は、次の合図では入らない
   - 1回に失ってよい額をそろえる（「100万円の試算」の節と同じ考え方）
   チャート風の図解を1枚（入る瞬間・損切り・手じまいの位置。手本＝`guide-signal-anatomy.html` の図1・図2・「※ 概念を示すイメージ図です（実際の値動きではありません）」）。「なぜ効くかもしれないか」は `chosen.why` があればそれ、無ければ「〜という考えもできる（確かめていない）」。
4. **過去ではどうだった？**＝`<!-- MW:METHOD_RESULT -->` と `<!-- MW:METHOD_CHECKS -->`（道具が表と年ごとの棒グラフを入れる）＋本文。落ちた確かめ・差が小さい・p が大きいなど**弱いところを必ず書く**。
5. **機械に任せるとき、どこでつまずく？**（🆕 この回の芯）＝この決まりを自動売買にしたときに、過去の数え方と実際がずれやすい所を2〜4つ、**この決まりに当てはまるものだけ**選んで言葉で書く（数字は claim にあるものだけ）：
   - 始値で入る決まり＝週明け・指標のあとは始値が前の終値から飛ぶ（窓）。売り買いの差（スプレッド）も広がりやすい
   - 費用は「いつもの売り買いの差の1.5倍」で数えている＝広がる時間（日本時間の早朝など）に入る決まりは、それより悪くなりうる
   - 月末・曜日などの日付の条件＝休場日の扱い（機械は「次の営業日」をどう数えるか）を先に決めておく
   - 株価指数・ビットコインなどまとめて買う決まり＝同じ日に何本も同時に持つ（同じ向きの賭けが重なる）
   - 1日だけ持つ決まり＝回数が多い＝費用と滑り（思った値で約定しないこと）の影響が大きい
   - 先物のつなぎ目・ビットコインの週末など、値段のデータの癖
   最後に「実際の口座で動かす前に、必ずデモ口座で同じ決まりを動かして、ずれを確かめる」を1文。
6. **今日ためした数**＝`<!-- MW:METHOD_BATCH -->`／**今日外した方法**＝`<!-- MW:CULL_BOX -->`／**研究中の決まり**＝`<!-- MW:RESEARCH_LIST -->`（道具が入れる）。「たくさん試すほど偶然よく見えるものが混じる→だから登録した日より後のデータ（前向き）で確かめる」を本文でも書く。
7. **自動売買の研究のいま**（数行・数字は書かない）＝「研究中の決まりの成績は、登録した日より後のデータで数え続けている」「いくつもの研究を、元手と1回の損切りの額をそろえて比べた表」へのリンク＝`track-record.html#auto-candidates`（🤖 自動化の候補くらべ）と `track-record.html#auto-watching`（👀 番付に入らない検証中）。
8. **おわりに：この決まりを100万円で使っていたら？**＝`<!-- MW:MONEY_ESTIMATE -->`（手順4が節ごと置く・書かなくてよい）。
9. **昨日との違い**（1〜2文・数字は claim）→ 関連カード（`guide-signal-anatomy.html` を含める）→ 免責（kinsho-v1 を冒頭・本文末・フッターの3か所）。

## 3. 公開

```bash
python finalize_signal_lab.py NNN <D>
python publish_article.py --file guide-signal-lab-NNN.html --category "自動売買の研究日誌" --emoji 🤖 \
    --card-title "<短い題名（【研究日誌 #NNN】を含む）>" --desc "<説明>"
python check_site_consistency.py; echo EXIT=$?
git add guide-signal-lab-NNN.html guides.html generate_market_news.py sync_to_github.py drafts/ signal-lab-ledger.md \
    signal-lab-tracker.json method-lab-registry.json
git commit -m 'feat: auto-publish 自動売買の研究日誌 NNN (verified+compliance)'   # → PUSH-MAIN
```
- `--category` は **「自動売買の研究日誌」**（guides.html の `#cat-lab` の欄）。🧪 と「AIシグナル研究日誌」は #183 までの記事のもの。
- 台帳の行は `方法-<chosen.id>`（惜しかった日は `方法-<id>-惜`）＋先頭に `🤖`。

## 4. してはいけないこと（コンプラ Opus への指示にも入れる）

- **自動売買のプログラム（EA・MQL・Python の売買コード）を記事に載せない・配らない**（EA は手元の `research/ea/` だけ＝Pages が全ファイルを配信するため）。決まりは言葉と図で書く
- 「この決まりで自動売買しましょう」「設定はこれがおすすめ」「放っておいても増える」と読める書き方をしない。過去の成績は「過去ではこうだった」まで
- 証券会社・FX 会社・自動売買の商品やサービスの名前を出さない・比べない
- 100万円の試算の円の数字は試算の箱の中だけ（本文・題名・SNS に書かない）
- 発火エンジン・シグナルのメールの設定（`--no-email`）・ゲートの道具に触れない

## 5. 読者の質問

`drafts/READER_QUESTIONS.md` の「受付中」に、**売買の決まり・自動売買についての質問**があれば、記事の終わりに短い節で触れてよい（`SIGNAL_LAB_SOP.md`「読者の質問」の決まり＝個人情報を書かない・READER_QUESTIONS.md は編集しない）。シグナルについての質問は「シグナルの研究は 12/18 に終えた」と REVIEW.md に1行書いて扱わない。
