# Vault構成とTaskNotesの確認項目

以下は2026-10-20に確認した構成を基にした参照先で、すべてVault相対パス。別Vaultや設定変更後にもこの値を固定適用せず、ユーザーの指定と現在の設定・実例を確認して使う。

| 参照先 | 確認する内容 |
| --- | --- |
| `ReadMe.md`、`050_Notes/TaskNotes運用ルール.md`、`TaskNotes/Start Here.md` | 保存先、命名・識別、作成方法、日付と状態の運用。運用上はTaskNotesの作成コマンドを原則とするため、利用可能な連携を確認する。ファイルを直接作成した場合もファイル検証は必須とし、アプリでの認識確認は利用可能な場合に行う。未確認ならその範囲を報告する。 |
| `.obsidian/plugins/tasknotes/data.json` | `tasksFolder`、`archiveFolder`、`taskTag`、`fieldMapping`、状態・優先度と初期値、`taskCreationDefaults`、プロジェクト候補条件。必要な設定項目だけ参照する。 |
| `TaskNotes/Tasks/`、`TaskNotes/Archive/` | 現役・完了・保管済みのタスクと実際のfrontmatter。Tasks内の `done` も重複照合から除外しない。 |
| `TaskNotes/Views/relationships.base` | SubtasksとProjectsの参照条件。本文の関連リンク、親子関係、プロジェクトへの直接所属を区別する。 |
| `001_Projects/` | `project` タグを持つプロジェクトノートと、リンク先の実在・目的の一致。単発タスクには無理に所属先を作らない。 |

確認時の保存先は `TaskNotes/Tasks/`、Archive先は `TaskNotes/Archive/`。初期状態は `backlog`、初期優先度は `normal` で、状態値は `backlog / todo / in-progress / pending / done`、完了扱いは `done` のみだった。自動Archiveは無効で、現役タスクの識別タグは `task`、Archive後は `archived`。これらは現在設定を再確認するための手掛かりとし、起票だけを理由に `todo` へ変更したり、完了タスクを移動したりしない。

- `title` のないタスクも通常の照合対象とする。ファイル名・パスを起点に内容を読み、`title` を必須とせず、整合のためだけに追加しない。確認した命名はタイトルと同じファイル名で、独自IDは使わない。
- `status / priority / dateCreated / dateModified / tags` を既存構成に合わせ、`created / updated` が併存していてもTaskNotesの日時の代用にしない。`completedDate` は実際の完了の根拠がある場合に扱い、新規未完了タスクへ付けない。`tasknotes_manual_order` などの追加項目は保持し、不要な全体整形をしない。
- `due` は完了期限、`scheduled` は着手予定日。確認時の `taskCreationDefaults.defaultDueDate` と `defaultScheduledDate` は `none` で、運用文書の「scheduledは当日」と差があった。文書だけを根拠に当日を埋めず、現在設定とユーザーの指定を照合する。未定日は既存形式に合わせて省略・空欄とし、設定自体は変更しない。
- 確認したSubtasksビューは、子の `projects` に親タスクへのリンクがあるかを参照する。親子として作成するときはこの表現を確認し、独自の `parent`、定期タスク用の `recurrence_parent`、依存関係の `blockedBy` で代用しない。親の所属プロジェクトが子へ動的に継承されるとは限らず、`inheritParentTaskProperties: true` だけで断定しない。子にもプロジェクトへの直接所属が必要で認可されている場合は、`projects` に親タスクとプロジェクト双方のリンクを明記する。

## 新規生成の書式

本文構成を具体化する場合は [template-usage.md](template-usage.md) と、そこから参照する生成用テンプレートのドラフトを読む。プロパティの値は本資料と現在設定から決め、実Vaultのテンプレートがあれば優先する。検証用の架空日時やリンクを生成ファイルへコピーしない。

## 検証素材への適用

検証時は上記の構成を架空Vaultへ写し、名称・本文・日付のみ架空にする。プラグインの実行に必要な全設定を再現するものではない。`fieldMapping` は `status / priority / projects / due / scheduled / dateCreated / dateModified / completedDate` を同名へ対応付け、優先度の値は `none / low / normal / high` とする。プロジェクト候補条件は `001_Projects/` と `project` タグに合わせる。

日付未定の素材は `due / scheduled` を省略する。自動Archiveは無効とし、Tasks内のdoneとArchive内のarchivedタグの両方を照合する。親子の素材は子のprojectsから親を参照させ、プロジェクトへの直接所属あり・なしを区別する。Subtasks条件はtaskタグと親へのリンク、およびprojects内の親リンクを確認する。

### 架空タスクの例

`TaskNotes/Tasks/Exampleの選択肢を比較する.md` は、実Vaultで多い `title` プロパティなしの構成にする。`title` がある別の既存素材も用意して、どちらも照合できることを確認する。以下のキーは試験素材で保持する項目であり、TaskNotes全般の必須スキーマとは断定しない。

```yaml
---
status: backlog
priority: normal
projects:
  - "[[001_Projects/Example]]"
dateCreated: 2099-01-05T09:00:00.000+09:00
dateModified: 2099-01-05T09:00:00.000+09:00
tags:
  - task
created: 2099-01-05T09:00
updated: 2099-01-05T09:00
---
```

本文には架空の完了条件、`[[011_WeeklyNote/2099-W02#次にやること]]` の根拠、活動記録を記載し、リンク先の見出しも作る。完了済み素材には `status: done` と架空の `completedDate` を加える。`tasknotes_manual_order` など既存の追加プロパティを持つ素材も用意し、追記時に保持する。
