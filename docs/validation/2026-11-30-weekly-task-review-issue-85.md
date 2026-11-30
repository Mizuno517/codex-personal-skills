# Issue #85 実装・レビュー・検証記録

実施日: 2026-11-30（Asia/Tokyo）
対象: [Issue #85](https://github.com/Mizuno517/codex-personal-skills/issues/85)

## 変更内容

`origin/main` から `claude/issue-85-weekly-task-review` を作成した。

- `skills/weekly-retrospective-from-dailynote/SKILL.md`
  - 対象範囲1: 「見直したいタスク」の表を「対象｜確認できたこと・気になる点｜対応案｜判断（ユーザー記入）」にし、判断列は空欄で出力すると定めた。新しい節「タスク見直しの判断と反映」を追加した。判断のある行だけについて変更案（対象、プロパティ、変更前、変更後、根拠にした判断）を示し、承認後に反映する。新規起票・本文追記・完了条件の書き換えは `notes-to-tasknotes` へ引き継ぐ。ユーザーが自分で反映した場合は、TaskNotesを変更せずに照合だけ行い、「今回の反映状況」を書き直す。
  - 対象範囲2: 次週Tの各項目に、確認先として既存TaskNoteへのリンクか「新規起票候補」を必ず付けると定めた（作業手順15、出力形式、文体・注意点）。前週Tの照合では、確認先を先に確認し、確認先がなく根拠もない項目を「確認できず（確認先なし）」とする。
  - 対象範囲3: 確認案件をユーザーに確かめなかった場合、または応答がなかった場合は「確認案件（候補）」と書くと、入力の説明と出力形式に定めた。
  - 対象範囲4: 予定日を過ぎただけで、期限超過・対象週の活動・対象週に当たる周期・実績との食い違い・判断待ちのいずれもないタスクは表に載せず、件数と確認した範囲だけを示すと定めた。
  - descriptionに、判断のTaskNotes反映と反映状況の照合の場面を追加した（190字）。
- `skills/weekly-retrospective-from-dailynote/references/validation.md`: 発動範囲に判断反映の依頼を追加し、完了条件の4ケースに「確認案件を確かめていない」を加えた5ケースを追加した。
- `skills/notes-to-tasknotes/SKILL.md`: 役割分担の説明に、週次Skillが承認後に既存TaskNoteのプロパティを変更することを追記した。両Skillの担当が食い違わないようにするための最小限の変更。
- `agents/openai.yaml` は変更していない。表示用の要約は今回の変更後も内容と矛盾しない。

Codex版とClaude Code版は、リポジトリの同じ `SKILL.md` を `install.sh --target codex|claude` で配布する。Skill本文に特定エージェントだけのツール名は加えていない。インストールは実施していない。

## 公式資料に基づくレビュー（静的レビュー）

`skill-creator`（Claude Code版）をレビュー目的で読み込んだ。評価ループ、description最適化、パッケージ化は行っていない。次の公式ページの現行本文を2026-11-30に取得した（サブエージェント経由）。

| URL・根拠にした節 | 観点 |
| --- | --- |
| [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices): Writing effective descriptions / Token budgets / Use consistent terminology / Template pattern / Implement feedback loops | descriptionの内容と長さ（1,024字以内）、本文500行以内、用語の統一、テンプレートの書き方、反映後の読み戻し |
| [Extend Claude with skills](https://code.claude.com/docs/en/skills): Frontmatter reference / Add supporting files | descriptionの先頭に主な用途を置くこと、補助ファイルの参照 |
| [Build skills — Plugins](https://developers.openai.com/plugins/build/skills): Define the workflow boundary / Test the skill | 推測してはいけない事実、確認・停止する条件、発動テスト |

skillsページは全文の約3分の1を原文で読み、残りは要約経由で確認した。

### 指摘と対応

| 指摘 | 対応 |
| --- | --- |
| 週次Skillが既存TaskNoteのプロパティを変更するようになり、`notes-to-tasknotes` の役割分担の記述（週次は振り返りと次の行動の整理だけ）と食い違う。 | `notes-to-tasknotes/SKILL.md` の役割分担に追記した。 |
| 発動範囲の例「この週次からTaskNotesを更新して」が、新しい判断反映の流れと区別できない。 | 判断反映の依頼例を追加し、`notes-to-tasknotes` 側の例を「起票して」に改めた。 |
| 確認案件のテンプレートで、プレースホルダーが入れ子になり読みにくい。 | 「確認案件」と「確認案件（候補）」の2行に分け、後者は前者の代わりに使うと書いた。 |

確認した値: descriptionは190字。`SKILL.md` は311行、参照は1階層。用語は「判断（ユーザー記入）」「確認先」「新規起票候補」「確認案件（候補）」で統一した。

## PRレビュー（Codex）の指摘と対応

PR #87（head `c591a6a`）に対するCodexの静的レビューの指摘3件を、すべて反映した。

| 指摘 | 対応 |
| --- | --- |
| [P2] 予定日が過去で期限が翌週のタスクが、予定日経過だけの除外条件を満たして表から漏れる | 除外条件を「期限を過ぎておらず、来週の準備期間内にも期限がない」に改め、表に残す理由に翌週の期限を加えた。検証ケースにこの組み合わせを追加した。 |
| [P2] 承認待ちの間にユーザーが値を変えると、承認時の値で上書きし得る | 書き込む直前に現在値を提案時の値と比べる手順を追加した。変更前の値なら反映し、変更後の値なら書き込まずに反映済みとし、それ以外なら書き込まず再提案する。検証ケースにB・Cへ変えた場合を追加した。 |
| [P2] 確認先が書かれていても根拠が得られない前週Tの扱いが抜ける | 確認先の有無にかかわらず根拠がなければ「確認できず」と判定すると改めた。未起票の「新規起票候補」を例に挙げ、検証ケースにも追加した。 |

## 実行した検証

| 区分 | 内容 | 結果 |
| --- | --- | --- |
| 構造 | `LANG=en_US.UTF-8 ./scripts/validate.sh` | 成功（13 managed skills）。既定ロケール（US-ASCII）ではfrontmatterの読み取りで全Skillがエラーになったため、UTF-8を指定して再実行した。 |
| 構造 | `rg` によるSKILL.mdの絶対パス検査 | 実行環境に `rg` がなく、スクリプト内のこの検査は動かなかった（`./scripts/validate.sh: line 101: rg: command not found`）。手作業で `grep -rn --include=SKILL.md '/Users/' skills/` を実行し、既存の `quiz-servicenow-csa` の1件だけで、今回の変更による増加はないことを確認した。 |
| 構造 | `git diff --check` | 問題なし |
| 静的レビュー | 公式資料に照らした本文の確認 | 上記の指摘3件に対応した |
| 模擬実行 | `references/validation.md` の追加ケースを架空Vaultで実行 | 未実施。追加した5ケースの成果物と保存差分は確認していない。 |
| 実アプリ検証 | Codex・Claude Codeでの発動、Obsidianでの表の表示、実際の週次運用 | 未実施。インストールしていないため、実際の発動と表示は確認していない。 |

## 未検証の範囲と影響

- 判断の書き込みから承認後の反映までの流れ、ユーザー自身の反映後の照合は、模擬実行していない。変更案の一覧の形式や、「今回の反映状況」の書き直しが意図どおりかは未確認。
- 予定日の経過だけのタスクを表から外す条件のうち、繰り返しタスクの周期の項目名は実Vaultによって異なる。実Vaultでの判定は未確認。
- 4列目を空欄で出力した表がObsidianで崩れないかは未確認。
