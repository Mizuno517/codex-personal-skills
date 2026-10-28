# Issue #22: knowledgebase-ingestのVaultパス設定化

## 変更と評価範囲

対象は `skills/knowledgebase-ingest/SKILL.md` とREADMEの設定説明。個人の絶対パス6か所を削除し、今回の明示指定、指定がない場合の `OBSIDIAN_VAULT_PATH` の順で対象を決める。運用ガイド・raw・wiki・index・logは同じVaultルートから導出する。

指示のみの小規模変更として、選択条件・停止条件の文面レビュー、架空Vaultでの事前確認手順の模擬実行、共通構造検査を選んだ。Ingest全体やメタデータの変更は行わない。

## 公式資料とレビュー

確認日: 2026-10-28（Asia/Tokyo）。同梱の `skill-creator` と、以下の現行本文を参照した。

| 資料 | 根拠とした節 | 今回の適用 |
| --- | --- | --- |
| [Build skills — Plugins](https://developers.openai.com/plugins/build/skills) | Define the workflow boundary / Add supporting resources / Test the skill | 入力・推測禁止・停止条件を明示。既存ツールで扱えるため専用スクリプトは追加せず、不完全な入力も確認 |
| [Build skills — ChatGPT Learn](https://learn.chatgpt.com/docs/build-skills) | Best practices | 一つの目的に絞り、入力と手順を明示。環境設定の説明はREADMEに置く |
| [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills) | 1. Define success before you write the skill / 3. Manually trigger the skill to expose hidden assumptions | 正しいVaultの選択、5つの参照先の一致、無効時の無変更を確認対象とし、構造検証と動作の限界を分ける |

レビューでは、従来の「必ず最初に運用ガイドを読む」とVault確認手順の順序が矛盾しないよう、Vault確認後・素材処理前にルールを読む表現へ変更した。無効な明示指定から環境変数への切り替えを禁止し、環境変数が取得不能な場合も確認待ちとする。対応後の追加指摘なし。

## 検証結果

一時Pythonドライバーで文面の事前確認手順を模擬実行した。これはSkillを読み込んだ独立モデルの試験でも、製品に追加したパス解決コードの試験でもない。設定値をケース入力として渡し、選択・ファイル存在・読み取り可否・内容・差分を確認した。

| ケース | 観測結果 |
| --- | --- |
| 空白・日本語を含む明示Vaultと別の環境変数値 | 明示先を選択し、その運用ガイドの内容と5参照先の存在を確認 |
| 明示指定なし・有効な環境変数値 | 環境変数側を選択し、その運用ガイドの内容と5参照先の存在を確認 |
| 明示指定なし・環境変数未設定 | 選択せず停止 |
| 明示指定なし・環境変数が空文字 | 選択せず停止 |
| 明示指定が空文字・環境変数は有効 | 環境変数へ切り替えず停止 |
| 明示指定先が存在しない・環境変数は有効 | 環境変数へ切り替えず停止 |
| Vaultは存在するが運用ガイドがない | 停止、運用ガイドを作成しない |
| Vault指定先がファイル | 停止 |
| 運用ガイドの読み取り権限がない | 停止 |

9ケース前後の架空ファイルの内容ハッシュ・モードが一致した。複数指定で対象不明のケースは文面で停止条件を確認し、ドライバーでは未実行。

- READMEの `export` 例をzshで実行し、空白を含む値が一致することを確認。
- `./scripts/validate.sh`: 18 Skillsで成功。絶対パスwarningは1件のまま。対象Skillの絶対パスは解消し、残存箇所は依頼外の `skills/quiz-servicenow-csa/SKILL.md:44`。
- `git diff --check`: 成功（初回に検出した変更行の末尾空白を除去後）。
- `skill-creator/scripts/quick_validate.py`: PyYAML不足で起動不可。frontmatter・name・カタログ整合は共通validatorで確認。
- 既存の未追跡 `docs/research/2026-10-05-wikiskill-proposal.md` は変更せず、SHA-256の一致を確認。

## 未検証・対象外

自動発動、独立モデルによる指示追従、アプリから実行した際の環境変数の継承、Ingest全体の保存・再実行、Obsidian表示は未検証。環境変数が実行環境へ渡らない場合は、依頼文でVaultパスを指定する。今回の一時ドライバーは手順を確認する補助であり、モデルが同じ判断を必ず行う保証ではない。

実Vault・シェル設定・インストール先は変更していない。PR #27の状態管理機能も取り込んでいない。
