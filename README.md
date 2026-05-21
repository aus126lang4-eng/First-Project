# SAP CSM Engagement Auto-Logger

Outlookの会議をClaudeで分類・整形し、Gainsight Timelineに記録するルーティン自動化ツール。

## できること

1. 当日(または指定日)のOutlook会議を取得
2. Claudeが「顧客エンゲージメント or 内部会議」を判定
3. 顧客エンゲージメントのみ抽出し、Gainsight Timeline用に整形
   - 顧客名・Activity Type・サマリ・次アクション・所要時間
4. Gainsight Timeline APIに下書き投稿(`DRY_RUN`で安全に確認可能)
5. ローカルに `output/YYYY-MM-DD.json` として記録を保存

## セットアップ

### 1. 依存インストール

```bash
./run.sh --date 2026-05-21    # 初回起動時に自動で venv 作成 + pip install
```

または手動で:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. 設定ファイル作成

```bash
cp .env.example .env
```

`.env`を編集して以下を埋める:

- `ANTHROPIC_API_KEY`: console.anthropic.com で発行
- `MS_CLIENT_ID`: Azure ADでアプリ登録(下記)
- `GAINSIGHT_DOMAIN` / `GAINSIGHT_ACCESS_KEY`: Gainsight Admin → Connectors 2.0
- `MODE`: 最初は `mock`、本番接続は `live`
- `DRY_RUN`: 最初は `true`、本投稿時のみ `false`

### 3. Azure ADアプリ登録 (Outlook用)

[Microsoft公式手順](https://learn.microsoft.com/en-us/graph/auth-register-app-v2)

- Supported account types: 自分の組織のみ(SAPテナント)
- Authentication → "Allow public client flows" を **Yes** にする
- API permissions → Microsoft Graph → Delegated → `Calendars.Read` を追加
- Client IDを `.env` の `MS_CLIENT_ID` に設定
- (シークレット不要。device code flowを使用)

### 4. Gainsight APIキー取得

Gainsight管理画面 → **Administration → Connectors 2.0 → Gainsight API** → アクセスキー発行

## 使い方

### お試し実行(モックデータ、Gainsight投稿なし)

```bash
./run.sh
```

→ `sample_data/meetings.json` のダミー会議4件を処理し、3件のうち2件を顧客エンゲージメントとして判定。`output/`にJSONが出力される。

### 当日のOutlookを処理 (DRY_RUN, Gainsightに投げない)

`.env`で `MODE=live`、`DRY_RUN=true` にして:
```bash
./run.sh
```

### 昨日分を実際にGainsightに投稿

`.env`で `MODE=live`、`DRY_RUN=false` にして:
```bash
./run.sh --yesterday
```

### 特定日を処理

```bash
./run.sh --date 2026-05-20
```

## ルーティン化(毎日自動実行)

### macOS / Linux: cronで毎日17:30に実行

```bash
crontab -e
```

```cron
30 17 * * 1-5 cd /path/to/First-Project && ./run.sh --yesterday >> run.log 2>&1
```

→ 平日17:30に昨日分の会議をGainsightに下書き登録。

### Windowsの場合: タスクスケジューラ

「タスクの作成」→ トリガー: 毎日17:30 → 操作: `run.sh` を WSL/Git Bash経由で実行

## アーキテクチャ

```
src/
├── config.py       # .env読み込み
├── outlook.py      # Microsoft Graph (Calendars.Read) + モックローダー
├── classifier.py   # Claudeによる顧客判定 + 要約 + 次アクション抽出
├── gainsight.py    # Gainsight Timeline API クライアント
└── main.py         # オーケストレーション + CLI
```

## カスタマイズポイント

| やりたいこと | 触る場所 |
|---|---|
| 判定基準(QBRだけ、特定アカウントだけ等)を変える | `src/classifier.py` の `CLASSIFY_PROMPT` |
| サマリの文体・言語を変える | 同上 |
| Gainsightの追加フィールド(`activityTypeId`等GUID)を埋める | `src/gainsight.py` の `build_timeline_payload` |
| 投稿前にSlack/Teams通知 | `src/main.py` の `run()` 内に追加 |
| メールスレッドの内容も使う | `src/outlook.py` に `/me/messages` 検索を追加 |

## セキュリティ注意

- `.env` は `.gitignore` 済み。**絶対にcommitしない**
- `.token_cache.json` (MSAL認証キャッシュ) も `.gitignore` 済み
- 顧客データはClaude APIに送信される。SAPの正式運用前にIT/セキュリティに確認推奨
- 個人検証はOK、組織展開時は社内承認を取ること

## トラブルシュート

- **`AADSTS500113: No reply address registered`**: Azure ADアプリで "Allow public client flows" を Yes に
- **Gainsight 401**: アクセスキーのコピペミス、または期限切れ
- **Claudeの判定が外れる**: `CLASSIFY_PROMPT` に「自分のアカウントの命名規則」「顧客の例」を追記すると精度が上がる
