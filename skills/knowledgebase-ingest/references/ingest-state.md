# 処理状態と再実行

`KnowledgeBase/ingest-state.json` に素材ごとの最新状態だけを保存する。人が読む日時・判断・検証結果は既存の `wiki/log.md` に残し、重複する履歴DBは作らない。台帳は取り込み状態であり、Wikiの `draft` / `stable` とは別の状態。

```json
{
  "version": 1,
  "sources": {
    "KnowledgeBase/raw/素材.md": {
      "sha256": "64文字の小文字16進数",
      "targets": ["KnowledgeBase/wiki/トピック.md"],
      "status": "partial",
      "remaining": "比較条件の節を統合し、index・logとリンクを検証する"
    }
  }
}
```

- キーと `targets` は拡張子を含むVault相対パス。`targets` は今回のハッシュについて反映を確認したページの全一覧。追記方式ではないので、再開時は以前の反映先も含めて渡す。
- SHA-256は素材の全バイトから算出する。mtimeを含めない。frontmatter、空白、改行だけの変更も検出するが、Wikiへの実質的な更新が必要かは本文照合で判断する。
- `complete` は選定した取り込み範囲を反映し、出典・本文・必要なindex・log・形式を確認済み。取り込まなかった範囲があればlogに理由を残す。未検証や後続作業がある場合は `partial`。
- `partial` の `remaining` は残る論点、予定の取り込み先、未検証工程や失敗理由を具体的に書く。未反映のページを `targets` に入れない。反映前なら空配列でよい。
- 同一台帳への書き込みは逐次実行する。CLIはJSONを一時ファイルに書いてから置換するが、Wiki・index・logと台帳全体をトランザクションにはしない。

## 判定と記録

以下の `<skill-dir>` はこのSkillの配置先、`$VAULT_ROOT` は特定したVaultルートに置き換える。Python 3.8以降、追加依存なし。

```sh
python3 <skill-dir>/scripts/ingest_state.py --vault "$VAULT_ROOT" status 'KnowledgeBase/raw/素材.md'
```

`status` はファイルを変更せず、現在の `sha256`、前回の `record`、欠けた取り込み先、次の `action` を返す。

| action | 判断と次の作業 |
| --- | --- |
| `skip` | 同じ内容・完了済み・取り込み先あり。本文、updated、index、台帳、logを変更せず、応答でスキップを報告する。 |
| `resume` | 同じ内容だが一部処理。反映済みの本文と残作業を読み、不足分だけ統合する。 |
| `review-changed` | 内容が変わった。以前の取り込み先を読み、変更された主張・条件・出典を照合して必要分だけ更新する。新規ページ化や全文再追記を自動で行わない。 |
| `review-existing` | 台帳未登録。未処理とは限らない。旧log、Wikiのsource・出典・本文を調べ、下記の移行を行う。 |
| `review-missing-targets` | 取り込み先が欠けた。移動先や削除意図を調べ、完了扱いでスキップしない。 |

素材を読む前に取得したハッシュを記録時に `--sha256` に渡す。CLIが記録直前の内容と照合し、処理中に素材が変わっていれば拒否する。変更前の取り込み結果を新しい内容の完了記録にしない。

```sh
# 反映前、ページ単位の反映後、途中失敗時のチェックポイント
python3 <skill-dir>/scripts/ingest_state.py --vault "$VAULT_ROOT" record 'KnowledgeBase/raw/素材.md' \
  --sha256 '<statusで取得したハッシュ>' --status partial \
  --target 'KnowledgeBase/wiki/トピック.md' --remaining '比較条件とindex・logの確認が残る'

# Wiki・出典・index・logの実際の反映と検証がすべて済んだ後だけ実行
python3 <skill-dir>/scripts/ingest_state.py --vault "$VAULT_ROOT" record 'KnowledgeBase/raw/素材.md' \
  --sha256 '<statusで取得したハッシュ>' --status complete \
  --target 'KnowledgeBase/wiki/トピック.md' --verified
```

`--target` は複数回指定できる。完了では `--remaining` を付けない。`--verified` は呼び出すエージェントが内容と導線を検証したという明示的な申告。CLIは内容の意味やlogの対応を検証できず、ハッシュ一致・ファイルの存在・状態の必須条件だけを検査する。同じ記録の再保存は台帳も書き換えない。

## 途中失敗と内容変更

1. 編集前に `partial` と予定の残作業を記録する。反映済みページがまだなければ `--target` を省略する。
2. ページ単位で本文・出典を検証後、反映先一覧と残作業を更新する。例外・中断時も `complete` へ進めない。
3. 再開時は台帳だけでなく実ファイルも読む。Wiki更新後、台帳保存前に停止した場合もあり、未記録だから未反映と決めつけない。既にある説明を二重追記せず、残る論点やindex・logだけを補う。
4. 全体を検証し、必要なlogが一度だけ記録されていることを確認して `complete` にする。素材変更を検出した場合は変更点を再照合してから新しいハッシュで記録する。以前の取り込み先が新しい内容の反映済み先になるとは限らない。

内容変更が空白やメタデータのみなどでWikiに追加が不要なら、照合後に新しいハッシュの状態だけ保存する。本文・updated・index・永続的なlogは触らない。状態台帳が壊れている場合はCLIが停止する。削除・初期化して全件未処理に戻すのではなく、既存記録と実ファイルを確認して修復する。

## 旧logしかない素材の移行

必要な素材ごとに行い、Vault全体の一括再取り込みは行わない。

1. `status` のハッシュを取得し、旧logで素材名・URL・統合先を探す。同名、同URL、同一内容の別パスも候補として照合する。パス変更や別名コピーは自動同一視しない。
2. 取り込み先の全文、source、本文の根拠リンク、indexを現在の素材と照合する。logに名前があるだけでは全内容反映済みとしない。
3. 反映済みなら本文を再生成せず、検証後 `complete` と取り込み先を台帳に記録する。旧logが根拠として十分なら移行のためだけのlog追記やupdated変更は不要。
4. 一部だけ反映済みなら `partial`、反映先と残作業を記録して不足分だけ補う。判断不能なら残作業に照合不足を記載する。未処理と断定して全内容を再生成しない。

移行や状態だけの更新は差分を報告する。調査のみの依頼では台帳作成も行わず、判定結果だけを返す。
