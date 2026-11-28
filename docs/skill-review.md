# Skillレビューの公式参照先

レビュー観点と評価方法は、レビュー時に取得した公式資料の現行本文から、今回の変更に関係するものを選ぶ。変更したSkillを使うエージェントの資料を参照し、CodexとClaude Codeの両方で使う場合は両方を参照する。本書にはベストプラクティスの要約や固定チェックリストを置かない。

## 公式資料

### Codex（OpenAI）

- [Build skills — ChatGPT Learn](https://learn.chatgpt.com/docs/build-skills)
- [Build skills — Plugins](https://developers.openai.com/plugins/build/skills)
- [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills)

### Claude Code（Anthropic）

- [Extend Claude with skills — Claude Code Docs](https://code.claude.com/docs/en/skills)
- [Agent Skills — Claude Docs](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- [Skill authoring best practices — Claude Docs](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)

これらを参照の起点とし、今回の変更に必要な資料を読む。公式ドキュメントから新しい案内や後継資料を確認できる場合は、そちらを優先する。記事に固有のモデル・環境・時点に関する助言は、今回の環境に適用できるかを判断する。

## 参照と記録の運用

レビューの実施タイミング、変更の影響に応じた評価、認可境界、完了報告・PR本文への記録は [AGENTS.md](../AGENTS.md#skillレビュー) に従う。これらはリポジトリの運用ルールとして扱う。

実際に参照したURL・確認日・根拠にした節と、今回選んだレビュー観点・評価方法を作業ごとの記録へ残す。指摘・対応・検証結果・未検証範囲を記録し、過去の確認や試験結果を今回実施したものとして扱わない。

リンク切れや参照不能の場合は、その資料の提供元（OpenAIまたはAnthropic）の公式サイト内で移転先・後継資料を探す。確認できなければ、その範囲とレビューへの影響を報告し、現行の公式資料に基づく確認が完了したとは扱わない。
