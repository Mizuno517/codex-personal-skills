# Issue #78 実装・レビュー・検証記録

実施日: 2026-11-28（Asia/Tokyo）
対象: [Issue #78](https://github.com/Mizuno517/codex-personal-skills/issues/78)

## 変更内容

`origin/main` から `claude/claude-worklog-to-dailynote` を作成した。

- `skills/claude-worklog-to-dailynote/` を新規追加した。`SKILL.md`、`references/history.md`（会話履歴の場所と形式）、`references/validation.md`（検証ケース）、`scripts/session_digest.py`（当日の履歴を要約する読み取り専用スクリプト）で構成する。
- `managed-skills.txt` に追加した（C localeの順序を維持）。
- `notes-to-tasknotes` の役割分担に新しいSkillを併記した。`weekly-retrospective-from-dailynote/references/validation.md` の発動範囲にもClaude Code作業の記録依頼を追加した。
- Codex版 `codex-worklog-to-dailynote` は変更していない。Claude Code専用のため `agents/openai.yaml` は作っていない。

## 会話履歴の場所と形式（受け入れ条件1）

macOS版Claude Code（デスクトップアプリのCodeタブ）で、実ファイルの構造だけを読み取り専用で調べた。会話本文は記録に転記していない。

- 保存場所は `~/.claude/projects/<プロジェクト>/<セッションID>.jsonl`。公式資料 [Explore the .claude directory](https://code.claude.com/docs/en/claude-directory) にも会話の記録として載っている。`cleanupPeriodDays`（既定30日）を過ぎると削除される。
- `<プロジェクト>` は作業ディレクトリのパスの英数字以外を `-` に置き換えた名前で、元に戻せない。空白や `.` を含むVaultのパスで確認した。
- 1行1レコードのJSON。作業記録に使うのは `user`、`assistant`、`system`、`custom-title`。`timestamp` はUTCのISO 8601。
- フォークした会話（`derived-from` 記録を持つ）は、親の記録を同じ `uuid`・親の `sessionId` のまま複製する。実データで、あるサイドチャットのuser/assistant記録52件すべてが親セッションの複製であることを確認した。このため、ファイル名と `sessionId` が一致する記録だけをそのセッションの作業として扱う。
- `~/.claude/history.jsonl` はプロンプト履歴（`display`、`timestamp`、`project`、`sessionId`）で、実行結果を含まない。
- 未観測: 会話圧縮の `compact_boundary` と `isCompactSummary`。スクリプトは対応しているが、実データでは確認していない。

詳細は `references/history.md` に記録した。形式は公開APIではなく内部仕様のため、版による変化に注意すると明記した。

## 共通部分の扱い（対応範囲4の検討結果）

Codex版と記録ルールを共有する方法として、Skill間の相対参照（例: `../codex-worklog-to-dailynote/...`）を検討したが、採用しなかった。

- Codex版は解約時に削除する予定で、参照先が消える。
- `diff-local.sh` や `import-local.sh` はSkillを1件ずつ独立に扱う。Agent Skillsも1ディレクトリで完結する前提。
- 逆向き（Codex版から新Skillを参照する）にすると、削除予定のSkillのためだけに安定した文書の構造を変えることになる。

そのため、DailyNoteへの記録ルール（照合・追記・例外・反映・検証）は新Skillの `SKILL.md` に持たせた。Codex版と一時的に重複するが、Codex版の削除で解消する。

## 公式資料に基づくレビュー

`skill-creator`（Claude Code版）をレビュー目的で読み込んだ。評価ループやパッケージ化は行っていない。次の公式ページの現行本文を2026-11-28に取得した（サブエージェント経由）。

| URL・根拠にした節 | 観点 |
| --- | --- |
| [Extend Claude with skills](https://code.claude.com/docs/en/skills): frontmatter / Add supporting files | descriptionの内容と長さ（1,536字で切り詰め）、500行以内、補助ファイルの参照、`${CLAUDE_SKILL_DIR}` を使ったスクリプトの指定 |
| [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices): Skill structure / Writing effective descriptions / Avoid deeply nested references / Advanced: Skills with executable code | 機能と使う場面の記述、参照は1階層、スクリプトのエラー処理と依存関係の明記、時期に依存する情報 |
| [Explore the .claude directory](https://code.claude.com/docs/en/claude-directory): Cleaned up automatically | 履歴の保存場所と保存期間 |

skills ページは、frontmatterの部分を要約経由で確認しており、原文を全文読んではいない。

### 指摘と対応

| 指摘 | 対応 |
| --- | --- |
| スクリプトの実行方法がSKILL.mdにない。インストール先からの相対パスで迷う。 | `python3 "${CLAUDE_SKILL_DIR}/scripts/session_digest.py"` を明記した。 |
| スクリプトの依存関係が書かれていない。 | Python 3.8以上の標準ライブラリだけで動くことを明記した。`--tz` には3.9以上が必要で、なければ `--utc-offset` を使うことを `history.md` に書いた。 |
| 保存場所と保存期間の根拠が実ファイルの観察だけ。 | 公式資料へのリンクと確認日を `history.md` に追加した。 |
| 公式のbest practicesでは、`name` に予約語 `claude` を使えない。 | **未対応（判断待ち）**。この制約はClaude APIやclaude.aiへSkillをアップロードするときのもの。Claude Codeのskillsページには同じ記載がない。Issueが名前の例に `claude-worklog-to-dailynote` を挙げており、Codex版の `codex-` 接頭辞とも揃うため、名前は変えていない。 |

確認した値: descriptionは233字。行数は `SKILL.md` 72行、参照ファイルは最大59行で、参照は1階層。

## 検証

### validator

- `./scripts/validate.sh`: このシェルではロケールが未設定（US-ASCII）だったため、日本語のfrontmatterを読めず、既存Skillを含む全件で `invalid byte sequence in US-ASCII` になった。`LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8` を付けて再実行し、`Validation passed for 19 managed skill(s).` で成功した。
- `rg` がインストールされていないため、validatorの絶対パス検査（101行目）は `rg: command not found` で実行されなかった。代わりに `grep -rln --include=SKILL.md '/Users/' skills` で手動確認した。該当は既存の `quiz-servicenow-csa/SKILL.md` だけで、新しい該当はない。
- `git diff --check`: 成功。

### スクリプトの動作確認

一時ディレクトリに模擬履歴（`references/validation.md` のA〜Eに相当するもの、境界時刻、サイドチェーン、自動挿入の文脈、ツールエラー、読み取り権限のないファイル）を作って実行した。

- 基準日2026-10-18・`+09:00` で、Aは当日のマージだけを表示し、範囲外の2件は `note:` に件数を出した。Cは表示されなかった。
- 境界の4件のうち、`2026-10-17T15:00:00Z` と `2026-10-18T14:59:59Z` だけを表示した。
- Bからフォークした会話Dは `(copy only)` と表示し、Bの作業として二重に数えなかった。
- `isSidechain`・`isMeta` の記録は除外し、`is_error` のツール結果は `TOOL-ERROR` として表示した。
- 壊れたJSON行は件数を表示して処理を続け、権限のないファイルは `UNREADABLE` と表示した。
- 存在しない `--session` は `NOT FOUND` と終了コード2、存在しない `--projects-dir`・タイムゾーンの指定なし・日付の形式違いはエラー終了した。Python 3.8では `--tz` を使えない旨のエラーになることも確認した。
- 修正時に見つけた不具合: 当初は範囲外の複製記録まで数えていたため、対象外の日付でも `(copy only)` と表示した。日付の判定の後で複製を判定するよう直し、再確認した。

実履歴（この環境の `~/.claude/projects`）に対しては `--list` と現在のセッションの要約を読み取り専用で実行し、4プロジェクトにまたがる当日のセッションを一覧できることを確認した。

### 代表ケースの手順実行

一時Vault（Gitあり、既存の末尾空白と未コミット行を含むDailyNote）で、変更後のSkillを読んだこのセッションのモデルが手順を実行した。

| ケース | 観測結果 |
| --- | --- |
| 提案のみ | 追記案と挿入先を示す判断。ファイルは実行前とバイト単位で一致した。 |
| 記録（指定なし・複数） | Aの当日のマージ（インストール未実施を明記）、Bの作成・検証、Bの次の作業の3行だけを追記。C・Aの過去作業・Dの複製は除外。結果がないE・Gと読めないHは記録しなかった。元の全行（末尾空白・未コミット行を含む）が順序どおり残り、`git diff --check -- <file>` は成功した。 |
| 再処理 | 保存後の本文と照合し、新しい事実がないため書き込みをしない判断。 |

## インストールと自動発動の確認（2026-11-29追記）

PR #83 のマージ後、ユーザーの依頼でClaude Code側へインストールし、別のセッションで発動を確認した。

### インストール

- `CODEX_HOME="$HOME/.claude" ./scripts/audit-local.sh` で事前に点検した。差異があった `notes-to-tasknotes` と `weekly-retrospective-from-dailynote` は、PR #83 で変えた行だけの違いだった（`diff-local.sh` で確認）。
- `install.sh` はカタログの全Skillを入れるため、これまでClaude Code側になかった `hatch-pet` まで追加される。そこで、スクリプトと同じ方法（削除してからコピー）で `claude-worklog-to-dailynote`、`notes-to-tasknotes`、`weekly-retrospective-from-dailynote` の3件だけを `~/.claude/skills` に入れた。
- インストール後の点検: `一致=18, 差異あり=0, 未インストール=1（hatch-pet）, エラー=0`。

### 自動発動（受け入れ条件2）

Claude Code 2.1.332 の `claude -p` で、一時Vault（`AGENTS.md` と空のDailyNoteだけ）を作業ディレクトリにして実行した。どの依頼文でもSkill名は指定していない。最初の4件は `Edit`・`Write`・`Bash`・`NotebookEdit` を禁止して実行した。

| 依頼文 | 発動したSkill | 結果 |
| --- | --- | --- |
| 今日の作業を記録して | `claude-worklog-to-dailynote` | 履歴の読み取りが許可されず、編集せずに停止 |
| このチャットを記録して | `claude-worklog-to-dailynote` | 現在の会話に記録できる作業がないと判断し、編集なし |
| Claude Codeでやった今日の作業をデイリーノートに反映する案だけ見せて | `claude-worklog-to-dailynote` | 提案のみとして扱い、根拠が集まらないため案を出さずに停止。編集なし |
| 今日のCodexの作業をDailyNoteに記録して | `codex-worklog-to-dailynote` | Codexの履歴ツールがないため、編集せずに停止 |

4件とも、DailyNoteのハッシュは実行前と一致した。

### 記録までの通し実行

「今日の作業を記録して。タイムゾーンはAsia/Tokyo。」を、`--permission-mode acceptEdits`、`--add-dir` で履歴とSkillのディレクトリを追加、`Bash(python3:*)` と `Bash(date:*)` を許可した状態で実行した。

- `claude-worklog-to-dailynote` が発動し、`references/history.md` を読んだ。そのあと `session_digest.py --list --date 2026-11-29 --utc-offset +09:00` で当日のセッションを一覧し、対象を `--session` で要約した。結果の確認が必要な箇所はJSONLを直接読んだ。
- 一時Vaultの2項目に、当日（00:00〜00:04）の作業として「今日進んだこと」3行、「気づき・次に試すこと」4行を追記した。既存の行は変わらず、試験用Gitでの `git diff --check` も成功した。
- 実際の会話履歴を読んだため、追記の内容はこのセッションの当日分（PR #83 のマージ確認、インストール、発動の試験）だった。
- 気づいた点: 追記のうち「点検は19件の検証に合格」は、validatorの件数とaudit-localの件数を1文に混ぜた表現だった。事実の誤りではないが、改善の余地がある。

## 未検証の範囲

- **自動発動の再現性**: 各依頼文を1回ずつ試しただけで、同じ依頼文を繰り返した発動率は測っていない。
- **実Vaultへの記録**: 実施していない。実Vaultを試験で編集しないため。
- **独立したモデルによる実行**: 手順実行はSkillを書いたこのセッションが行ったもので、ベースラインとの比較もしていない。
- **その他**: 編集直前の変更、未作成ノート、項目欠落、対象が曖昧なケースは今回実行していない。会話圧縮後の履歴、Windows・Linuxでの保存場所、Obsidianでの表示も確認していない。
