# Codex Personal Skills

個人で管理するカスタム Codex skills を GitHub で管理するためのリポジトリです。

## 管理対象

このリポジトリでは、`~/.codex/skills` 配下のうちカスタム skill だけを `skills/` に配置します。管理対象の一覧は [managed-skills.txt](managed-skills.txt) に集約しています。

現在の対象 skill は、次のコマンドで確認できます。

```sh
sed '/^[[:space:]]*#/d; /^[[:space:]]*$/d' managed-skills.txt
```

`~/.codex/skills/.system` や `codex-primary-runtime` など、Codex 側が管理するものは含めません。

## 推奨ワークフロー

`skills/<name>/` が正本、`managed-skills.txt` が配布対象のカタログです。通常はリポジトリ側を編集し、ローカルの `~/.codex/skills` はインストール先として扱います。

```text
skills/<name>/ + managed-skills.txt
        │
        ├─ ./scripts/validate.sh     構造・定義を検証
        ├─ ./scripts/install.sh      repo → local へ反映
        └─ Codexで評価ケースを確認
```

通常の変更は、ブランチと Pull Request を経由します。`main` へ直接 push しません。

```sh
git switch main
git pull --ff-only origin main
git switch -c codex/update-<skill-name>
# skills/<skill-name>/ を編集
./scripts/validate.sh
./scripts/install.sh --skill <skill-name>
# Codexで実タスクまたは評価ケースを確認
git add skills/<skill-name> managed-skills.txt
git commit -m "Update <skill-name>"
git push -u origin HEAD
# GitHubでPRを作成し、CI成功後にmainへマージ
```

マージしてローカルへ配布するまとまりには、必要に応じて `skills-YYYY.MM.N` 形式のタグを付けます。これにより、利用中のskills構成を再現しやすくなります。

## ローカルへ反映

このリポジトリの内容を `~/.codex/skills` へコピーします。

### コピー先

`scripts/install.sh` は、以下のディレクトリへ skill をコピーします。

```sh
~/.codex/skills
```

このREADMEでは、`CODEX_HOME` は未設定である前提で説明します。

### 事前確認

作業前に、リポジトリが最新であることと、未コミットの変更がないことを確認します。

```sh
cd /Users/ryosukemizuno/Documents/codex-skills-skill-github
git status --short
git pull --ff-only origin main
```

`git status --short` に何か表示された場合は、その変更が必要なものか確認してから進めてください。

### インストール

以下を実行すると、`managed-skills.txt` に登録された各 skill が `~/.codex/skills` へコピーされます。コピー前にカタログとSkill定義を検証するため、登録漏れや名前不一致がある場合は変更せず停止します。

```sh
./scripts/install.sh
```

1つのskillだけ反映する場合は、次を実行します。

```sh
./scripts/install.sh --skill weekly-retrospective-from-dailynote
```

既存の同名 skill は、コピー前に削除されてから上書きされます。たとえば `skills/weekly-retrospective-from-dailynote` は `~/.codex/skills/weekly-retrospective-from-dailynote` に反映されます。

### 対象 skill

`install.sh` と `sync-from-local.sh` は、どちらも [managed-skills.txt](managed-skills.txt) から対象を読み込みます。新しい skill を管理対象に加える場合は、対応する `skills/<skill-name>/SKILL.md` を作成し、カタログへソート順で1行追加してください。カタログと `skills/` 配下のディレクトリは完全に一致している必要があります。

`~/.codex/skills/.system` や Codex が管理する runtime はコピー対象ではありません。

### 検証

変更をコミットする前に、次を実行してください。

```sh
./scripts/validate.sh
```

カタログの重複・ソート・実体との一致、`SKILL.md` のYAML frontmatter、`name` とディレクトリ名の一致、Skill配下の `.DS_Store`、スクリプトの実行権限とシェル構文を検査します。同じ検査はPull Requestでも実行されます。

### 実行後確認

コピー後、配置された skill を確認します。

```sh
ls ~/.codex/skills
```

必要に応じて、リポジトリの `skills/` とコピー先の差分を確認します。

```sh
diff -qr skills ~/.codex/skills \
  -x .system \
  -x codex-primary-runtime
```

差分が出る場合は、`~/.codex/skills` 側にこのリポジトリで管理していない個人 skill がある可能性があります。

## ローカルで先に修正した場合の取り込み

緊急修正などで `~/.codex/skills` を先に変更した場合だけ、対象を1 skillに限定して取り込みます。全件同期は使用しません。

```sh
git switch -c codex/import-<skill-name>
./scripts/diff-local.sh <skill-name>
./scripts/import-local.sh <skill-name>
git diff -- skills/<skill-name>
./scripts/validate.sh
git add skills/<skill-name>
git commit -m "Import local <skill-name> changes"
git push -u origin HEAD
# GitHubでPRを作成し、CI成功後にmainへマージ
```

`diff-local.sh` と `import-local.sh` は、`managed-skills.txt` に登録済みのskillだけを受け付けます。ローカル側に対象skillがない場合は停止するため、削除と配置漏れを取り違えません。

以前の `sync-from-local.sh` は全件上書きを防ぐため廃止されています。`push-local-skills.sh` は削除済みで、ローカル変更のcommit・`main` への直接pushは行いません。
