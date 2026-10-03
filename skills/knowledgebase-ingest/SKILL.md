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
ページ構成や素材の処理方法については、現在の KnowledgeBase ルールの正として `OPERATIONS.md` を優先する。Git 操作と外部操作の認可は、ユーザーの明示的な依頼および対象リポジトリに適用される `AGENTS.md` に従う。`OPERATIONS.md` やこの Skill に PR 手順があるだけでは、push・PR 作成の認可とはみなさない。

## Git / PR の実行条件

まず実行目的と変更の有無を区別する。対象 Git リポジトリの状態や適用される `AGENTS.md` は、必要に応じて読取専用で確認する。

| 実行条件 | Git 操作 |
| --- | --- |
| 調査・レビュー・診断・試作のみ | 必要な状態確認を行い、ブランチ作成・commit・push・PR 作成は行わない。 |
| 全件スキップなどで、この実行による変更がない | ブランチ作成・commit・push・PR 作成を省略する。空 commit や不要な PR は作らない。事前に作業ブランチを準備していても、変更がなければそこで終了する。 |
| 完成した Ingest 成果物を求められ、変更がある | 編集前に適用ルールに沿ってブランチを準備し、検証後に依頼に関係する差分のみを commit してよい。push・PR 作成は下記の認可条件を満たす場合のみ行う。 |

### 認可と編集前の確認

- push と PR 作成は、それぞれユーザーの明示的な依頼や適用ルールから認可を判断する。適用される `AGENTS.md` が明示的な依頼を要求する場合は、その条件を満たすこと。この Skill の呼び出しや「Ingest して」という依頼だけで外部操作まで認可されたとは扱わない。
- 現在の依頼または同じセッションの既存の依頼で認可済みなら、毎回確認を求めず進める。push のみの認可を PR 作成の認可へ広げない。
- PR 運用が指定・認可されている場合は、編集前に対象 Git リポジトリ、remote、認証状態、push 権限および PR 作成の実行可能性を確認する。確認のために試験的な push や PR 作成は行わない。
- 編集が必要と判断した時点で `git status` と現在のブランチを確認する。`main` 上なら `codex/kb-ingest-YYYY-MM-DD-short-topic` などの作業ブランチを作成し、`main` に直接 commit・push しない。既存の作業ブランチ上では、依頼がない限りそのブランチを継続する。PR 運用では、編集前に Ingest に適した専用の作業ブランチを準備する。
- 無関係な未コミット変更があるだけで一律停止しない。対象ファイルの衝突、ブランチ切替への影響、依頼の差分だけを安全に分離できるかを確認する。既存変更を revert・上書き・無関係に stage しない。安全に分離できない場合は、影響する編集や Git 操作を止めて状況を報告する。

### 変更の確定と外部操作

1. 作成・更新したページ、必要な `index.md` 更新、`log.md` の処理記録を同じ変更単位として確認・検証する。
2. この Ingest の差分だけを stage し、staged diff を確認して commit する。commit message は既存履歴に合わせた簡潔な英語とする。変更がなければ commit しない。
3. 認可された場合のみブランチを push し、認可された場合のみ PR を作成する。PR のタイトルと本文は原則として日本語にする。自動 merge は行わない。
4. 認可がない外部操作は省略し、ローカルで完成した変更と検証結果を報告する。省略した操作と、その実行に必要な認可を明記する。
5. 事前確認や commit・push・PR 作成が認証、ネットワーク、権限などで失敗した場合は、完成済みの変更を保持する。失敗した操作を止め、独立して安全に進められる編集・検証は完了する。ブランチ準備・commit・push・PR 作成のどこまで完了したか、未完了工程、原因、必要な認可や復旧後の再開方法を報告する。再開時は既存の commit、remote ブランチ、PR を確認し、重複作成を避ける。

## ワークフロー

1. `OPERATIONS.md` を読む。
2. 実行目的と Git / PR の認可条件を確認する。PR 運用が指定・認可されている場合は、上記の事前確認を行う。
3. `KnowledgeBase/raw` を確認し、未処理の素材、または最後の wiki/log 記録以降に更新された可能性がある素材を特定する。
4. `KnowledgeBase/wiki` の関連する既存ページを確認する。特に `index.md`、`log.md`、およびタイトル・タグ・出典・概念が重なるページを確認する。新規ページを作る場合は、代表的な既存ページを1件読み、現在の見出し・callout・リンク形式に合わせる。
5. 調査のみなら調査結果を報告して終了する。全件スキップなどで変更が不要なら、その理由を報告して終了する。編集が必要なら上記の条件に従ってブランチを準備し、選定した素材を wiki に取り込む。
   - 1ページ1トピックに分ける。
   - 既に同じトピックが存在する場合は、新規作成よりも既存ページの更新・統合を優先する。
   - 独立した再利用可能なトピックが不足している場合のみ、新規ページを作成する。
   - 必要に応じて、双方向または文脈上有用な `[[WikiLink]]` を追加する。
6. 新規作成または大きく変更したページが見つけやすくなるように、`wiki/index.md` を更新する。
7. `wiki/log.md` に、処理日時、対象素材、作成・更新したページ、判断に迷った点や重要な判断を追記する。
8. 変更ファイルについて、明らかなMarkdown崩れ、frontmatter不足、見出し構造、callout、内部リンク、意図しない上書きがないかを検証する。対象ファイルに `git diff --check -- <files>` を実行する。
9. Git / PR の実行条件に従って変更を確定する。push・PR 作成はそれぞれ認可されている場合のみ行う。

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

本文は、現在の `KnowledgeBase/wiki` の統一形式に合わせる。標準構成は次のとおり。

```md
# Page Title

> [!abstract] 要約
> このページの結論と位置づけを、単独で意味が通る短い文章で記載する。

## 要点

- 重要なポイント

## 詳細

背景、根拠、具体例、注意点を記載する。

## 関連ノート

- [[Related Page]]

## 出典

- [[raw/Source Page]]
```

- H1 は frontmatter の `title` と一致させる。
- 要約は `> [!abstract] 要約` callout にし、本文の各行にも `>` を付ける。
- `要点`、`詳細`、`関連ノート`、`出典` の順序を基本とする。
- 内容がないセクションは無理に作らない。ただし、要約、関連ノート、出典は再利用性と追跡可能性のため可能な限り維持する。
- 既存ページを更新するときは、そのページのH1、callout、日本語見出しを英語見出しへ戻さない。
- `index.md` と `log.md` では、既存の日本語見出しと構造を維持する。

## Ingest ポリシー

- 元素材の意味を保持する。
- 推測を含む場合は、推測であることを明示する。
- 断片的な素材でも、後から再利用できるように構造化する。
- 既存の手書きノートを上書きしない。
- 重複ページを作らない。既存の適切なページがある場合は、そこへ統合または追記する。
- タイトルは短く、検索しやすく、トピック指向にする。
- Obsidian の wiki link は `[[Page Title]]` 形式を使う。
- 出典を意識したノートにする。frontmatter と `## 出典` に、元ファイル名・URL・参照元ページを残す。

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
- 実行目的と変更の有無、検証内容と結果。
- Git 操作の完了状況。実施した場合はブランチ名、commit hash、push 先、Pull Request URL。省略した場合は変更なし・未認可などの理由。
- 失敗がある場合は、完了済み工程と未完了工程、原因、変更の保持状況、再開方法。
- 判断が曖昧なまま残した項目。
