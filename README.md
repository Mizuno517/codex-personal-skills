# Codex Personal Skills

個人で管理するカスタム Codex skills の正本リポジトリです。通常は `skills/<name>/` を編集し、検証した内容をローカルへインストールします。

## 管理対象

配布対象は [managed-skills.txt](managed-skills.txt) に集約しています。

```sh
sed '/^[[:space:]]*#/d; /^[[:space:]]*$/d' managed-skills.txt
```

`skills/` 直下のディレクトリとカタログは完全に一致させます。`.system` やCodex管理のruntimeは含めません。

## 通常の開発手順

1. `git status --short` で既存変更を確認し、保持します。
2. mainを更新する場合は `git pull --ff-only origin main` を実行します。
3. `git switch -c codex/<topic>` で作業ブランチを作成し、リポジトリ側のSkillを編集します。
4. [AGENTS.md](AGENTS.md) と [Skillレビューの運用](docs/skill-review.md) に従ってレビュー・検証します。
5. 依頼に関係する差分だけをcommitし、push・PR作成は明示的な依頼がある場合に行います。

```sh
./scripts/validate.sh
python3 -B tests/test_local_skill_workflow.py
git diff --check
```

共通validatorはカタログ、frontmatter、nameとディレクトリ名の一致、`.DS_Store`、スクリプトの実行権限・shell構文を検査します。Skillの動作や成果物の品質は個別に確認します。同じ構造検査と同期経路の動作テストをCIでも実行します。

## リポジトリからローカルへインストール

ユーザーがインストールを明示的に依頼した場合に実行します。

```sh
./scripts/install.sh
```

カタログに登録された全Skillを `${CODEX_HOME:-$HOME/.codex}/skills` へコピーします。既存の同名Skillディレクトリを置換するため、ローカルだけの変更がある場合は、先に下記の差分確認・取り込みを行ってください。管理対象外のSkillは変更しません。

## ローカルから1 Skillだけ取り込む

ローカル側で修正した内容を正本へ戻す必要がある場合の例外操作です。取り込みはユーザーが明示的に依頼した場合だけ行います。

### 1. 対象と差分を確認する

作業ブランチを用意し、対象Skillの既存のリポジトリ変更も確認します。

```sh
git status --short
git diff -- skills/notes-to-tasknotes
./scripts/diff-local.sh notes-to-tasknotes
```

`diff-local.sh` は読み取り専用です。リポジトリが左側（`-`）、ローカルが右側（`+`）です。終了コードは一致が0、差分ありが1、引数・パスなどのエラーが2です。`.DS_Store` は比較から除外します。

### 2. 指定したSkillだけ取り込む

```sh
./scripts/import-local.sh notes-to-tasknotes
git diff -- skills/notes-to-tasknotes
./scripts/validate.sh
git diff --check
```

`import-local.sh` は指定Skillのディレクトリ全体を置換します。ローカルにないファイルはリポジトリ側からも削除されるため、差分を必ず確認してください。対象に既存変更がある場合は、先にその内容を保存・整理し、取り込みで失わないことを確認します。

取り込み元は `${CODEX_HOME:-$HOME/.codex}/skills` です。空白を含むパスにも対応します。

```sh
CODEX_HOME="/path/with spaces/codex" ./scripts/diff-local.sh notes-to-tasknotes
CODEX_HOME="/path/with spaces/codex" ./scripts/import-local.sh notes-to-tasknotes
```

両コマンドは管理対象の名前を1件だけ受け付けます。未登録名、対象ディレクトリや `SKILL.md` の欠落、同一または包含関係にある取り込み元・先、Skill内のsymlinkはエラーにします。新規Skillの登録はこのコマンドでは行いません。

取り込みでは、現在のリポジトリを検証後、一時コピーから `.DS_Store` を除去し、候補も共通validatorで検証してから置換します。コピー・候補検証に失敗した場合は元の対象を保持します。一致していれば置換しません。対象外のSkill・カタログ・インストール先は変更せず、stage・commit・push・PR作成も行いません。

同じリポジトリへの取り込みは逐次実行し、実行中は対象Skillを別プロセスから編集しないでください。強制終了や電源断時に `.skill-import.*` が残った場合は、中の `original` と対象Skillの状態を確認して復旧します。

### 3. レビュー後にcommit・PRへ進める

変更したSkillは通常の開発と同じレビュー・個別検証を行い、対象差分だけをcommitします。push・PR作成の認可は [AGENTS.md](AGENTS.md) に従います。

## knowledgebase-ingestのVault設定

`knowledgebase-ingest` は、依頼で指定されたVaultパスを優先し、指定がない場合は実行環境の `OBSIDIAN_VAULT_PATH` を使います。Vault内の運用ガイド、raw、wiki、index、logの配置は変わりません。

Macのzshでは、たとえば次の設定を `~/.zshrc` に追加し、新しいターミナルを開くか `source ~/.zshrc` で読み込みます。パスは自分のVaultに置き換えてください。

```sh
export OBSIDIAN_VAULT_PATH="/path/with spaces/My Vault"
```

環境変数は、そのシェルとそこから起動したプロセスに引き継がれます。アプリや別の実行環境に同じ値が渡るとは限らないため、Skillを実行する環境から取得できることを確認してください。取得できない場合は、依頼文でVaultパスを指定できます。シェル設定の変更は自動では行いません。

未設定・空の値や無効なパスでは編集せず、正しい指定を求めます。明示指定が無効な場合も、別のVaultへ切り替えません。処理前にVaultと `KnowledgeBase/OPERATIONS.md` の存在・読み取り可否を確認します。

## 廃止した同期経路

`sync-from-local.sh` による全件取り込みと、`push-local-skills.sh` による自動commit・mainへの直接pushは廃止しました。旧コマンドは移行案内を表示して失敗終了し、ファイル・Git・リモートを変更しません。以前のaliasやショートカットも更新してください。
