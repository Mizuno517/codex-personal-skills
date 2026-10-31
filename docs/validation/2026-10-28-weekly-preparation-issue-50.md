# Issue #50 実装・レビュー・検証記録

実施日: 2026-10-28（Asia/Tokyo）
対象: [Issue #50](https://github.com/Mizuno517/codex-personal-skills/issues/50)
ブランチ: `codex/issue-50-weekly-preparation`（main `5ddfe32` から作成）

## 変更範囲

`weekly-retrospective-from-dailynote` の目的・入力・手順・出力・検証を更新した。対象週のY/W・習慣レビューに続き、前週T、案件の入口、現在のタスク状態を照合してから翌週Tを決める。「来週の準備」を習慣レビューと総評の間へ追加した。UI説明・起動プロンプトも合わせ、架空ケースを `references/validation.md` に置いた。

実績とレビュー時点の現状、予定と期限、部分完了と全体完了を区別する。前週Tは完了・継続・見送り・確認できずを根拠付きで整理する。案件・タスクの件数やスキーマを固定せず、`projects` と実Vaultの定義を確認する。ユーザーの15分の見直し目安をAIのタイムアウトにしない。

週次作成依頼で保存するのは週次ノートだけ。他ノートは変更前後の案・根拠を示し、TaskNotes更新は `notes-to-tasknotes` の承認手順に委ねる。提案のみではファイル・ディレクトリを作成・変更しない。既存週次のユーザー編集と再実行時の重複防止を明記した。

## 公式資料に基づくレビュー

system `skill-creator` と `references/openai_yaml.md`、リポジトリの `docs/skill-review.md` を参照。system Skillは変更していない。2026-10-28に次の公式HTML本文を取得し、今回の観点と方法を選んだ。

| 公式資料・節 | 選んだ観点と評価方法 |
| --- | --- |
| [Build skills](https://learn.chatgpt.com/docs/build-skills): Best practices、Optional metadata | 週次レビューの目的へ集中し、description・UI・入出力を整合させる。通常作成・提案・隣接Skillへのルーティングを文面で確認する。 |
| [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills): Define success before you write the skill、実行と成果物を評価する説明 | 実績と現状の分離、保存境界、習慣集計、既存編集保持を成功条件とし、架空Vaultで実ファイルを生成して差分を見る。構造検証だけで動作合格にしない。 |

Build skillsの `.md` 版は取得ツールのcontent-type非対応で取得できなかったが、HTML本文で必要な節を確認した。

### 指摘・対応

- 既存のY統合ルールが「現在の未確定状態」をYに記載する指示だった。対象週時点の状態へ限定し、レビュー時点で新たに判明した現状は「来週の準備」へ分けるよう修正した。
- 既存の「対象期間のDailyNoteだけを読む」という指示を、実績・習慣抽出の範囲として明確化した。現状確認で期間外の記録を読んでもYに混ぜない。
- 既存Tテンプレートの分野別4件は試行時3件以内の目安と合わないため、照合後の重点だけを記載する形式へ変更した。

## 構造検証

- `./scripts/validate.sh`: 18 Skillsで成功。既存の絶対パスwarning 1件（対象外 `quiz-servicenow-csa`）のみ。新規warningなし。
- `git diff --check`: 対象差分に空白エラーなし。
- UIメタデータ: Ruby YAMLで解析し、既存interfaceの3フィールド、short_descriptionの長さ、default_promptのSkill名を確認して成功。
- systemの `quick_validate.py`: ホストPython・バンドルPythonともPyYAMLがなく実行不能。共通validatorのRuby YAML検査でfrontmatter・name・descriptionを確認し、未置換のscaffoldや追加リソースへのリンクは文面で確認した。quick_validate自体の成功とは扱わない。

## 架空Vaultの動作確認

試験場所: `/private/tmp/issue-50-eval`。実Vault・個人情報・業務資料は使っていない。system `skill-creator` のIndependent Forward-Testingに基づき、変更版Skill・生の架空資料・依頼だけを渡した独立サブエージェントが実行する。期待回答や修正意図を渡さず、親側で生成物と差分を確認する。

入力・生成物・差分・初期ハッシュ・判断を試験場所の `result.md`、`checks.json`、各ケースのdiffへ残した。親側も標準生成物と参照除外・欠落の来週の準備を読み、変更ファイル集合とリンクの一意解決を確認した。

| ケース | 観測結果 |
| --- | --- |
| 通常作成 | 週次W43だけ変更。活動なしの期限超過タスクは来週の準備にだけ出現。週後の受付回答受領と候補適合は現状として分離し、Yへ混入なし。 |
| 前週T・矛盾・部分完了 | 未チェックでも完了条件全体を満たした項目は完了。明示的な継続・見送り、記録なしの確認できずを区別。下書きだけは継続、doneだが残作業のあるタスクは要確認。予定日経過と期限超過を区別し日付補完なし。 |
| 再実行 | 同じ入力・生成物を読み戻し、既存の目的・リンクと照合して変更不要と判断。週次はSHA-256一致、T・提案・持ち越しを重複追加せず、updatedも不変。 |
| 提案のみ（既存／未作成） | 両ケースでVault内のファイル・ディレクトリ変更0件。提案文の試験控えはVault外に保存。 |
| TaskNotes参照不要 | 案件入口・資料は確認し、TaskNotesの状態・期限・リンクを出力に使わない。差分は週次のみ。 |
| Vault内メモ参照不要 | プロジェクト・関連資料・TaskNotesを除外。別途除外されていない前週WeeklyNoteとDailyNoteだけで判定。差分は週次のみ。 |
| 前週WeeklyNote・入口・TaskNotes欠落 | 欠落と影響を明記し、DailyNoteから作成。架空リンクや前週Tを復元しない。差分は週次のみ。 |
| 習慣集計 | walkはtrue1・false3・未記録2・未作成1、readはtrue1・false0・未記録5・未作成1で各1/7。walkの3連続falseだけを空白と判定。全Boolean習慣、WのDailyNote根拠、未作成日の非リンク化を確認。 |

標準生成物のid・created・custom・自由記述・既存完了済みTを保持し、新規未完了重点は3件。全リンクが実在する対象へ一意に解決することを親側で確認した。非Boolean試験値のunquoted yesはYAMLバージョンで解釈が異なるため、入力を引用済み文字列 `"yes"` に修正し、初期ハッシュと集計を再確認した。Skillの不具合ではなく試験入力の補正である。

変更版の模擬実行では追加の動作不具合は**指摘なし**。同じ評価者による順次ケースのため厳密なコンテキスト隔離はなく、参照不要は出力・判断上の除外を確認した範囲であり、独立したアクセス制限試験とは扱わない。新規週次の実保存、資料のOS読み取りエラー、同時編集の競合、案件を対話で絞る過程、承認後のTaskNotes連携は未検証。今回の変更の模擬実行が、実環境全体の動作を保証するものではない。

## 未検証・対象外

アプリによる自動発動、Obsidian上の表示、継続的な同時編集、2週間の実運用は未検証。2案件・重点3件以内の試行は任意の運用設定であり、今回の実装検証と区別する。インストール、実Vault反映、定期実行設定は実施しない。既存の未追跡 `docs/research/` は変更・commit対象に含めない。
