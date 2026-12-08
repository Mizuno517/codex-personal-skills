# Issue #64 実装・レビュー・検証記録

実施日: 2026-12-08（UTC）
対象: [Issue #64](https://github.com/Mizuno517/codex-personal-skills/issues/64)

## 変更内容

`main` から `claude/project-thread-xohwgb` を作成した。

- `skills/coordinate-vault-tasks/SKILL.md`（新規、98行）: 未完了TaskNotesを、直近の週次ノートの「T: 次にやること」と今月のフォーカス（前月MonthlyNoteの「来月のフォーカス」）に照らし、「今日進める」「私の判断待ち」「相手の返事・前提作業待ち」の3区分でチャットに出す。プロジェクトノートは書式が未確定（Vault側 issue #43）のため任意の入力とし、特定の見出しを前提にしない。
- `skills/coordinate-vault-tasks/references/validation.md`（新規）: 発動範囲と架空Vaultの検証ケース。
- `skills/coordinate-vault-tasks/agents/openai.yaml`（新規）: 近いSkill（`notes-to-tasknotes`）と同じフィールド構造。
- `managed-skills.txt`: `coordinate-vault-tasks` をC localeの順で追加。
- `skills/notes-to-tasknotes/SKILL.md`: 他Skillとの分担に1文追加。変更案の提示・承認をこのSkillへ引き継ぐため、担当の記述を一致させる最小限の変更。

インストールは実施していない。

## 公式資料に基づくレビュー（静的レビュー）

`skill-creator`（Claude Code版）をレビュー目的で読み込んだ。評価ループ、description最適化、パッケージ化は行っていない。次の公式ページの現行本文を2026-12-08に取得した。

| URL・根拠にした節 | 観点 |
| --- | --- |
| [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices): Writing effective descriptions / Token budgets / Progressive disclosure / Workflows and feedback loops / Use consistent terminology | descriptionに何をするかと使う場面を書くこと（1,024字以内）、本文500行以内、参照は1階層、反映後の読み戻し、用語の統一 |
| [Extend Claude with skills](https://code.claude.com/docs/en/skills): Frontmatter reference / Add supporting files | 主な用途をdescriptionの先頭に置くこと、補助ファイルをいつ読むかの明記 |
| [Build skills — Plugins](https://developers.openai.com/plugins/build/skills): Define the workflow boundary / Test the skill | 入力・手順・出力、推測してはいけない事実、確認・停止する条件、発動・非発動と欠落入力のテスト |

### 指摘と対応

架空Vaultでの模擬実行中に見つかったものを含む。

| 指摘 | 対応 |
| --- | --- |
| 未完了タスクだけを読むと、依存先が完了済みかを確かめられない | 完了済みタスクは候補にしないが、依存先の状態の確認に使うと明記した |
| 週次ノートの判断欄が空欄の行をすべて判断待ちに入れると、着手に関係しない行で一覧が膨らむ | 判断が着手の可否や時期に関わる行だけを入れるよう限定した |
| 使える時間の指定で、複数件の合計が時間を超え得る | 選んだ作業の合計が時間に収まるように絞ると改めた |
| Issueの呼び出し例2（判断待ちだけ番号付きで）に、常に3区分を出す形式が合わない | 区分を指定された場合はその区分と「確認した範囲」だけを出すと追加した |

確認した値: descriptionは194字。`SKILL.md` は98行、参照は1階層。

## 架空Vaultでの模擬実行

`/tmp` に架空Vault（TaskNotes 10件、週次ノート、前月・今月のMonthlyNote、プロジェクトノート、運用文書、`data.json`）を作り、gitで差分を追跡した。Skillを書いた本人（同じセッション）がSkillに従って実行したもので、独立したモデルによる実行ではない。出力は `docs/validation/issue-64/` に保存した。

| 受け入れ条件 | 確認内容 | 結果 |
| --- | --- | --- |
| 範囲と時間で絞る | 「私用だけ、30分」で仕事タスクを除外。`due` 超過の60分のタスクを1件選び、30分の区切りを提示 | 合格 |
| `scheduled` の経過を期限超過にしない | `scheduled` だけ過ぎたタスクを「期限超過ではない」と区別 | 合格 |
| 依存先が未完了なら候補から外す | 「内見を予約する」を待ちに入れた。依存先が実在しない「本棚を組み立てる」は推測せず確認事項にした | 合格 |
| 判断待ちと返事待ちを分ける | 未決定のA/B選択は判断待ち01、大家さんの返事待ちは次の確認日付きで待ちに入れた | 合格 |
| 不足・矛盾を推測で確定しない | 状態 `in-progress` だが本文に完了の記録があるタスクを、完了と確定せず判断待ち03にした | 合格 |
| 今月のフォーカスの取り違え | 前月ノートの「来月のフォーカス」を使い、今月ノートの「来月のフォーカス」を使わなかった | 合格 |
| 提案・方針選択で差分なし | 3区分の出力後、`01 A、02 保留` の返答後とも `git status` で差分0。具体的な変更案（対象・変更前・変更後）を提示 | 合格 |
| 承認した項目だけ反映 | 2項目の案のうち `status` 変更だけを承認した想定で、書き込み前に現在値を確認して反映。差分は `status: todo → done` の1行だけ | 合格 |
| 提案後に対象が変わる | 承認前にユーザーが `in-progress` へ変えた場合は書き込まず再提案、`done` へ変えた場合は書き込まず反映済み。いずれも差分0 | 合格 |

## 実行した検証

| 区分 | 内容 | 結果 |
| --- | --- | --- |
| 構造 | `LANG=C.UTF-8 ./scripts/validate.sh` | 成功（14 managed skills）。warning 1件は既存の `quiz-servicenow-csa` の `/Users/` パスで、今回の変更による増加はない |
| 構造 | `git diff --check` | 問題なし |
| 静的レビュー | 公式資料に照らした本文の確認 | 上記の指摘4件に対応した |
| 模擬実行 | 架空Vaultで上記9項目 | すべて合格（同じセッションによる実行） |
| 実アプリ検証 | Codex・Claude Codeでの発動、実Vaultでの出力 | 未実施。インストールしていない |

## 未検証の範囲と影響

- 独立したモデルでの実行と、発動・非発動の確認はしていない。description が週次振り返りSkillと競合しないかは未確認。
- 実Vaultの依存関係プロパティ名（`blockedBy` など）や見積もり時間のプロパティの有無は確認していない。Skillは運用文書と `data.json` から確かめる手順にしている。
- プロジェクトノートの書式が決まった後（Vault #43）、読み方を具体化する余地がある。
