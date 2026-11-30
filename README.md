# Personal Agent Skills

Codex と Claude Code で使う、個人で管理するカスタムSkillの正本リポジトリです。通常は `skills/<name>/` を編集し、検証した内容をローカルへインストールします。

## 管理対象

配布対象は [managed-skills.txt](managed-skills.txt) に集約しています。

```sh
sed '/^[[:space:]]*#/d; /^[[:space:]]*$/d' managed-skills.txt
```

`skills/` 直下のディレクトリとカタログは完全に一致させます。`.system` やCodex管理のruntimeは含めません。

## 通常の開発手順

1. `git status --short` で既存変更を確認し、保持します。
2. mainを更新する場合は `git pull --ff-only origin main` を実行します。
3. 作業ブランチを作成し、リポジトリ側のSkillを編集します。ブランチ名はCodexなら `codex/<topic>`、Claude Codeなら `claude/<topic>` とします。
4. [AGENTS.md](AGENTS.md) と [Skillレビューの運用](docs/skill-review.md) に従ってレビュー・検証します。
5. 依頼に関係する差分だけをcommitし、push・PR作成は明示的な依頼がある場合に行います。

```sh
./scripts/validate.sh
python3 -B tests/test_local_skill_workflow.py
git diff --check
```

共通validatorはカタログ、frontmatter、nameとディレクトリ名の一致、`.DS_Store`、スクリプトの実行権限・shell構文を検査します。Skillの動作や成果物の品質は個別に確認します。同じ構造検査と同期経路の動作テストをCIでも実行します。

## 決定事項の記録（ADR）

リポジトリの構成・運用に関する判断のうち、理由を残す必要があるものは [docs/adr/](docs/adr/) にADRとして記録します。対象の基準、ファイル名、記録の手順は [AGENTS.md](AGENTS.md) の「ADR（決定事項の記録）」を参照してください。

## リポジトリからローカルへインストール

Python 3が必要です。反映先は既定で `${CODEX_HOME:-$HOME/.codex}/skills` です（Claude Codeへの反映は下記の `--target` を参照）。実際のインストールは、ユーザーが対象範囲を明示して依頼した場合に実行します。

```sh
./scripts/install.sh --dry-run            # 全管理対象のプレビュー
./scripts/install.sh --dry-run notes-to-tasknotes
./scripts/install.sh                     # 全管理対象の反映
./scripts/install.sh notes-to-tasknotes   # 1件だけ反映
./scripts/install.sh --target claude --dry-run
```

プレビューはファイルを作成せず、対象ごとに反映先での追加・変更・削除を表示します。UTF-8テキストは行差分も表示し、`-` はローカルから消える行、`+` は正本から加わる行です。バイナリはパスのみ表示します。実際のインストールでも同じ変更概要を表示し、共通validatorで正本を検証します。ファイルの内容・実行権限・ディレクトリ構成が一致するSkillはスキップします。`.DS_Store` は比較とコピーから除外します。管理対象外のSkill、Codexの `.system`、正本は変更しません。インストール対象内のsymlinkと不正な名前はエラーです。

リポジトリとインストール先が同一または包含関係になる指定は、検証やコピーの前にエラーにします。判定はパス文字列ではなくディレクトリの実体で行うため、大文字小文字だけが違うパスや、symlinkの後に `..` を含むパスも検出します。存在しないディレクトリの後に `..` が続くパス、途中にリンク先のないsymlinkがあるパス、実体を確定できないパスはエラーにします。シェルの `CDPATH` は無視します。

入れ替えと復元の単位は**1 Skill**です。同じ反映先へのインストールを直列にするため、反映先の `.codex-skills-install` を作業中に確保します。候補をコピーして検証した後、既存のSkillを退避してから候補を反映し、正本との一致を確認します。途中で失敗した場合は該当Skillの復元を試み、反映済みのSkillを保持し、残りを未処理として報告します。処理前後に内容の変化を確認しますが、エディターなど他のプログラムによる同時変更と競合し得るため、実行中は正本と反映先を編集しないでください。

### 中断後の復旧

通常の割り込みでは実行中のSkillの復元を試みます。強制終了や復元中のエラーで `.codex-skills-install` が残った場合は、後続の実行が止まります。

1. 同じ反映先でインストーラーが終了していることを確認します。
2. `.codex-skills-install/<Skill名>/verified` がある場合、そのSkillは反映後の検証まで完了しています。反映先と正本を照合し、残っている `backup` は後片付け途中の可能性があるため復元に使わないでください。
3. `verified` がなく `backup` がある場合、既存Skillの退避です。反映先に同名のSkillがあれば別の場所へ移し、`backup` を `skills/<Skill名>` に戻します。
4. `backup` がない場合は、反映先と正本を照合します。初回インストールの途中で止まった場合は、反映先の内容を確認し、不完全なものは別の場所へ移します。`candidate` や `rejected` は作業中の候補です。
5. 退避や候補の扱いを確認したら、`.codex-skills-install` を別の場所へ移し、プレビューしてから必要なSkillだけ再実行します。

この手順は一括ロールバックや電源断からの完全な復旧を保証するものではありません。

### 対象エージェントを選ぶ（`--target`）

インストール・差分確認・取り込み・全件点検の各コマンドは、`--target codex|claude` で対象のインストール先を選べます。省略時は `codex` です。

| `--target` | インストール先・比較先 |
| --- | --- |
| `codex`（既定） | `${CODEX_HOME:-$HOME/.codex}/skills` |
| `claude` | `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills` |

環境変数が未設定または空文字のときは既定のディレクトリを使います。`install.sh` では `--target`・`--dry-run`・Skill名を任意の順で指定できます。差分確認・取り込み・全件点検では、`--target` を他の引数より前に置きます。`codex`・`claude` 以外の値、`--target=claude` の形式、同じオプションの重複はエラーです。

CodexとClaude Codeの両方へ入れる場合は、2回実行します。

```sh
./scripts/install.sh
./scripts/install.sh --target claude
./scripts/audit-local.sh --target claude
```

カタログの全Skillを両方へ入れます。エージェントごとに除外する仕組みはありません。必要になった場合は改めて検討します。カタログから外したSkillのコピーはインストールでは削除されず、全件点検で「管理対象外」として名前だけを表示します。`agents/openai.yaml` はCodex向けの表示用メタデータで、Claude Codeでは使われません。

Claude Codeの公式資料では、個人用Skillの場所は `~/.claude/skills/<skill-name>/SKILL.md` です。`CLAUDE_CONFIG_DIR` は設定ディレクトリを変更する環境変数です。ただし、Skillの読み込み先も変わるとは明記されていません。`CLAUDE_CONFIG_DIR` を使う場合は、Claude Code側で `/skills` などを使ってSkillが読み込まれることを確認してください。

## 管理対象Skillを全件点検する

ShellとPythonの処理・入出力・エラー条件は [全件点検コマンド仕様書](docs/audit-local-spec.md) を参照してください。

Python 3が必要です。読み取り専用の全件点検は、実行したディレクトリによらず、このリポジトリの `managed-skills.txt` に登録されたSkillだけを比較します。

```sh
./scripts/audit-local.sh
CODEX_HOME="/path/with spaces/codex" ./scripts/audit-local.sh
./scripts/audit-local.sh --target claude
```

比較元はリポジトリの `skills/`、比較先は `--target` で選んだインストール先です（既定は `${CODEX_HOME:-$HOME/.codex}/skills`）。使用したパスと比較先の実体パスを表示します。各Skillを「一致」「差異あり」「未インストール」に分類し、最後に件数を集計します。インストール先のルート自体がなければ、正本が有効なSkillはすべて未インストールとします。管理対象外の項目は、リンク先やディレクトリ内を調べず、別枠で名前のみ表示します。

差異の明細は、**正本を基準にしたインストール先の状態**です。「追加」はインストール先にだけ存在、「削除」は正本にだけ存在、「変更」は内容またはファイル・ディレクトリ種別の相違を表します。相対パスを表示し、改行などを含む名前はエスケープします。空ディレクトリも比較します。本文は表示しないため、詳細は既存コマンドで確認します。

```sh
./scripts/diff-local.sh notes-to-tasknotes
```

判定は相対パス・種別とファイル内容のSHA-256に基づき、mtimeや権限だけの違いは差異にしません。`.DS_Store` は除外します。ただし、読取不能、通常ファイルでない `SKILL.md`、不正な配置、特殊ファイル、管理対象内のsymlink（壊れたリンクや `.DS_Store` というリンクも含む）はエラーです。カタログの不正・重複・未整列もエラーにします。YAML本文の妥当性は点検対象ではなく、正本の構造検証には `./scripts/validate.sh` を使います。

`CODEX_HOME`・`CLAUDE_CONFIG_DIR` が指すディレクトリ自体、`skills/`、管理対象Skillとその内部のsymlinkは拒否し、リンク先を内容比較しません。それより上位のパスは正規化して表示します。正本とインストール先が同じディレクトリや包含関係になる指定もエラーにし、同一実体を内容一致として扱いません。

| 終了コード | 意味 |
| --- | --- |
| 0 | 管理対象が全件一致（管理対象外の有無は影響しない） |
| 1 | 差異または未インストールあり |
| 2 | 実行エラーあり（差異や未インストールもある場合はエラーを優先） |

個別Skillのエラー後も残りのSkillを点検します。カタログや比較ルートのエラーでは比較を中止します。コマンドはコピー・更新・削除・Git操作を行いません。点検中の同時編集に対する一貫したスナップショットは保証しないため、比較中は両側の編集を避けてください。結果はその時点の差異であり、更新停止・自動同期の有無・同期失敗や差異の原因を示すものではありません。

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

取り込み元は `--target` で選んだインストール先です（既定は `${CODEX_HOME:-$HOME/.codex}/skills`）。空白を含むパスにも対応します。

```sh
CODEX_HOME="/path/with spaces/codex" ./scripts/diff-local.sh notes-to-tasknotes
./scripts/diff-local.sh --target claude notes-to-tasknotes
./scripts/import-local.sh --target claude notes-to-tasknotes
```

両コマンドは、任意の `--target codex|claude` に続けて管理対象の名前を1件だけ受け付けます。未登録名、対象ディレクトリや `SKILL.md` の欠落、同一または包含関係にある取り込み元・先（インストール先のルートと正本の `skills/` の関係も含む）、Skill内のsymlinkはエラーにします。新規Skillの登録はこのコマンドでは行いません。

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
