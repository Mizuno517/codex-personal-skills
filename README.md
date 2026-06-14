# Codex Personal Skills

個人で作成した Codex skills を GitHub で管理するためのリポジトリです。

## 管理対象

このリポジトリでは、`~/.codex/skills` 配下のうち個人作成の skill だけを `skills/` に配置します。

- `skills/knowledgebase-ingest`
- `skills/markdown-to-pptx`
- `skills/monthly-retrospective-from-dailynote`
- `skills/weekly-retrospective-from-dailynote`

`~/.codex/skills/.system` や `codex-primary-runtime` など、Codex 側が管理するものは含めません。

## ローカルへ反映

このリポジトリの内容を `~/.codex/skills` へコピーします。

```sh
./scripts/install.sh
```

既存の同名 skill は上書きされます。

## ローカルから取り込み

現在の `~/.codex/skills` から、このリポジトリの `skills/` へ取り込み直します。

```sh
./scripts/sync-from-local.sh
```

取り込み後は差分を確認してから commit してください。

```sh
git status --short
git diff
```
