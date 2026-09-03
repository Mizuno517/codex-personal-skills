# Codex Personal Skills

個人で管理するカスタム Codex skills を GitHub で管理するためのリポジトリです。

## 管理対象

このリポジトリでは、`~/.codex/skills` 配下のうちカスタム skill だけを `skills/` に配置します。

- `skills/create-csa-mistake-notes`
- `skills/grilling`
- `skills/hatch-pet`
- `skills/i-have-adhd`
- `skills/json-canvas`
- `skills/knowledgebase-ingest`
- `skills/markdown-to-pptx`
- `skills/monthly-retrospective-from-dailynote`
- `skills/obsidian-bases`
- `skills/obsidian-markdown`
- `skills/weekly-retrospective-from-dailynote`

`~/.codex/skills/.system` や `codex-primary-runtime` など、Codex 側が管理するものは含めません。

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

以下を実行すると、`skills/` 配下の各 skill が `~/.codex/skills` へコピーされます。

```sh
./scripts/install.sh
```

既存の同名 skill は、コピー前に削除されてから上書きされます。たとえば `skills/weekly-retrospective-from-dailynote` は `~/.codex/skills/weekly-retrospective-from-dailynote` に反映されます。

### 対象 skill

現在、このリポジトリからコピーされる対象は以下です。

```text
create-csa-mistake-notes
grilling
hatch-pet
i-have-adhd
json-canvas
knowledgebase-ingest
markdown-to-pptx
monthly-retrospective-from-dailynote
obsidian-bases
obsidian-markdown
weekly-retrospective-from-dailynote
```

`~/.codex/skills/.system` や Codex が管理する runtime はコピー対象ではありません。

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

## ローカルから取り込み

### 別プロジェクトから1コマンドでcommit・push

`~/.codex/skills` のスキルを変更した後、どのディレクトリからでも次を実行できます。

```sh
/Users/ryosukemizuno/Documents/codex-skills-skill-github/scripts/push-local-skills.sh
```

コミットメッセージも指定できます。

```sh
/Users/ryosukemizuno/Documents/codex-skills-skill-github/scripts/push-local-skills.sh "Update weekly retrospective skill"
```

このリポジトリの `main` と `origin/main` が一致することを確認し、管理対象のスキルを同期、変更があればcommit・pushします。`CODEX_HOME` が設定されている場合は、その配下の `skills` が同期元になります。変更がなければcommitは作りません。

別プロジェクトのCodexでも、次のように依頼できます。

```text
スキルの変更を反映するため、以下を実行してcommit・pushして。
/Users/ryosukemizuno/Documents/codex-skills-skill-github/scripts/push-local-skills.sh
```

短く呼び出したい場合は、`~/.zshrc` に次のaliasを追加してください。

```sh
alias push-skills='/Users/ryosukemizuno/Documents/codex-skills-skill-github/scripts/push-local-skills.sh'
```

設定を読み込むと、`push-skills` または `push-skills "変更内容"` で実行できます。

未コミットの変更がある場合やリモートとの差分がある場合は停止します。このリポジトリで差分を確認・解消してから再実行してください。pushだけ失敗した場合はcommitが残るため、原因を解消してこのリポジトリで `git push origin main` を実行します。

新しいスキルを管理対象に加える場合は、先に `scripts/sync-from-local.sh` の `skills` 一覧とREADMEの一覧を更新してください。

### 同期のみ実行

現在の `~/.codex/skills` から、このリポジトリの `skills/` へ取り込み直します。

```sh
./scripts/sync-from-local.sh
```

取り込み後は差分を確認してから commit してください。

```sh
git status --short
git diff
```
