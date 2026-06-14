---
name: knowledgebase-ingest
description: Obsidian Vault の KnowledgeBase/raw にある素材を KnowledgeBase/wiki の再利用可能なWikiページへ取り込む。KnowledgeBase/raw の処理、KnowledgeBase/wiki のトピックページ更新、wiki/index.md の保守、wiki/log.md への処理履歴追記を依頼された場合に使用する。
---

# KnowledgeBase Ingest

この Skill は、Obsidian Vault 内の KnowledgeBase 素材を、リンクされた再利用可能な wiki ページへ変換するために使用する。

## 固定パス

- Vault: `/Users/ryosukemizuno/Documents/Obsidian Vault_ver.4.0`
- 運用ガイド: `/Users/ryosukemizuno/Documents/Obsidian Vault_ver.4.0/KnowledgeBase/OPERATIONS.md`
- Raw sources: `/Users/ryosukemizuno/Documents/Obsidian Vault_ver.4.0/KnowledgeBase/raw`
- Wiki output: `/Users/ryosukemizuno/Documents/Obsidian Vault_ver.4.0/KnowledgeBase/wiki`
- Index: `/Users/ryosukemizuno/Documents/Obsidian Vault_ver.4.0/KnowledgeBase/wiki/index.md`
- Log: `/Users/ryosukemizuno/Documents/Obsidian Vault_ver.4.0/KnowledgeBase/wiki/log.md`

## 最初に必ず行うこと

必ず最初に `KnowledgeBase/OPERATIONS.md` を読む。  
この Skill と内容が異なる場合でも、現在の KnowledgeBase ルールの正として `OPERATIONS.md` を優先する。

## Git / PR 必須手順

すべての Ingest 実行では、専用ブランチで作業し、必ず Pull Request を作成する。

1. 編集前に git status を確認し、作業ツリーの状態を把握する。
2. Ingest 作業用の新しいブランチを作成、または切り替える。
   - ブランチ名には `codex/` prefix を使う。
   - 例: `codex/kb-ingest-YYYY-MM-DD-short-topic`
3. 既存の無関係な変更は保持する。ユーザーの変更を revert、上書き、または無関係に stage しない。
4. 検証後、この Ingest で変更したファイルのみを commit する。
5. ブランチを push し、Pull Request を作成する。
6. 認証、ネットワーク、権限、未解決の無関係な変更などにより commit、push、PR 作成ができない場合は、そこで止めて、ブランチ名と現在の状態を明確に報告する。

## ワークフロー

1. `OPERATIONS.md` を読む。
2. git status を確認し、編集前に専用の Ingest ブランチを作成する。
3. `KnowledgeBase/raw` を確認し、未処理の素材、または最後の wiki/log 記録以降に更新された可能性がある素材を特定する。
4. `KnowledgeBase/wiki` の関連する既存ページを確認する。特に `index.md`、`log.md`、およびタイトル・タグ・出典・概念が重なるページを確認する。
5. 選定した素材を wiki に取り込む。
   - 1ページ1トピックに分ける。
   - 既に同じトピックが存在する場合は、新規作成よりも既存ページの更新・統合を優先する。
   - 独立した再利用可能なトピックが不足している場合のみ、新規ページを作成する。
   - 必要に応じて、双方向または文脈上有用な `[[WikiLink]]` を追加する。
6. 新規作成または大きく変更したページが見つけやすくなるように、`wiki/index.md` を更新する。
7. `wiki/log.md` に、処理日時、対象素材、作成・更新したページ、判断に迷った点や重要な判断を追記する。
8. 変更ファイルについて、明らかなMarkdown崩れ、frontmatter不足、意図しない上書きがないかを簡単に検証する。
9. Ingest 変更を commit し、ブランチを push して Pull Request を作成する。

## ページルール

各ナレッジページは `OPERATIONS.md` のルールに従う。最低限、次の frontmatter を含める。

```yaml
---
title: Page Title
tags:
  - knowledge-base
  - topic-tag
source:
  - source-file-or-url
created: YYYY-MM-DD
updated: YYYY-MM-DD
status: draft
---
```

新規ページでは `created` を設定する。既存ページを更新する場合は、元の `created` を保持する。  
実質的な変更を行った場合は、`updated` を現在日付に更新する。

推奨する本文セクション:

```md
## Summary
## Key Points
## Details
## Related
## Sources
```

すべてのセクションが必須ではない。ノートを再利用可能に保つために、最小限で十分な構成を選ぶ。

## Ingest ポリシー

- 元素材の意味を保持する。
- 推測を含む場合は、推測であることを明示する。
- 断片的な素材でも、後から再利用できるように構造化する。
- 既存の手書きノートを上書きしない。
- 重複ページを作らない。既存の適切なページがある場合は、そこへ統合または追記する。
- タイトルは短く、検索しやすく、トピック指向にする。
- Obsidian の wiki link は `[[Page Title]]` 形式を使う。
- 出典を意識したノートにする。frontmatter と `## Sources` に、元ファイル名・URL・参照元ページを残す。

## 変更時の安全ルール

既存ページを編集する前に、そのページを十分に読み、手書きで整えられた内容と、生成・追記された内容を区別する。  
ページに実質的な手書き内容がある場合は、それを保持し、置き換えるのではなく自然に統合されたセクションとして追記する。

素材の処理状態が曖昧な場合は、保守的に判断する。

- 素材が既存ページや log に明確に反映済みの場合は、スキップするか、不足しているリンクだけを追加する。
- 素材が一部だけ取り込まれている場合は、不足している構造を補完し、log に継続処理であることを記録する。
- 統合先候補が複数ある場合は、最も具体的な既存ページを選び、その判断を `log.md` に記録する。

## 最終応答

次の内容を要約する。

- 処理またはスキップした素材。
- 作成または更新したページ。
- `index.md` / `log.md` の更新内容。
- ブランチ名、commit hash、Pull Request URL。
- commit、push、PR 作成を妨げた blocker がある場合はその内容。
- 判断が曖昧なまま残した項目。
