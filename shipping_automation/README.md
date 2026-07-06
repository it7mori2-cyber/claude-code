# 出荷情報アップロード自動化

平日 11:50 / 16:20 に Windows タスクスケジューラから実行し、以下を無人で行う。

1. `cas-exauth.it-ex.com` へSSOログイン
2. 注文照会 → 納品伝票照会 で本日の出荷日データを検索・ダウンロード（①）
3. ①の列を下記マッピングで②（出力CSV）に変換し、デスクトップに
   `出荷情報_ｿﾌﾄﾊﾞﾝｸ.csv` として保存
4. `https://www.ecjoy.com/A1434C.doit` で②をアップロード（仕入先: `SBC＆S`）

## 列マッピング（① → ②）

| ②列 | 内容 | ①列 |
|---|---|---|
| A | ECJOY！注番 | J |
| B | JAN | Z |
| C | 出荷数 | AF |
| D | 出荷日 | （当日日付 `yyyymmdd`） |
| E | 配送業者コード | F列が全行「佐川急便」なら `10`、それ以外は空欄 |
| F | 配送業者名 | U |
| G | 送り状番号 | Y |

## セットアップ手順

1. Python 3.11以降をインストール
2. 依存パッケージをインストール
   ```
   pip install -r requirements.txt
   playwright install chromium
   ```
3. SSOのID/パスワードをWindows資格情報マネージャーに登録（初回のみ）
   ```
   python setup_credentials.py
   ```
   コントロールパネル > 資格情報マネージャー > Windows資格情報 に
   `ECJOY_SSO_LOGIN` として保存される。スクリプトやリポジトリに平文では一切残らない。
4. 動作確認（初回は必ず目視で確認すること）
   - `config.py` の `HEADLESS = False` に変更
   - `python main.py` を実行し、ログイン〜検索〜ダウンロード〜アップロードが
     正しく進むか確認する
   - 確認後 `HEADLESS = True` に戻す
5. タスクスケジューラへ登録
   ```
   powershell -ExecutionPolicy Bypass -File register_task.ps1 -PythonExe "C:\Python312\python.exe"
   ```
   PCがロック/ログオフされた状態でも実行したい場合は `-RunWhenLoggedOff` を付ける
   （実行時にWindowsアカウントのパスワード入力を求められるが保存はされない）。

## 既知の制約・要調整点

`cas-exauth.it-ex.com` と `ecjoy.com/A1434C.doit` はいずれも認証必須のページで、
このセッションからは事前にDOM構造を確認できなかった（アクセスすると403）。
そのため `main.py` 内のセレクタは一般的な業務システムのパターンに基づく
best-effort な実装になっている。手順4の目視確認で失敗した箇所があれば、
以下の関数のセレクタ候補を実際の画面に合わせて修正すること。

- `login()` — ログインフォームの入力欄・ボタン
- `search_today()` — 出荷日の日付欄（「出荷日」ラベルの直後2つのinputと仮定）
- `download_results()` — ダウンロードボタンの文言（`config.DOWNLOAD_BUTTON_CANDIDATES`）
- `upload_to_ecjoy()` — ファイル選択欄・仕入先セレクトボックス・アップロードボタン

その他の前提:

- 出力CSVの文字コードは添付テンプレートに合わせて `cp932` にしている
  （`config.OUTPUT_ENCODING` で変更可）。
- 配送業者コード変換は「全行が佐川急便なら10」のみ仕様化されており、
  それ以外の業者が混在する場合はE列を空欄のままにしてログに警告を出す。
  他業者のコード対応が必要になった場合は `build_output_rows()` を修正する。
- ecjoy.comへのアップロードがSSOと別ログインを要する場合は、
  `upload_to_ecjoy()` の前に別途ログイン処理を追加する必要がある。

## ログ・トラブルシュート

- 実行ログ: `logs/run_YYYYMMDD_HHMMSS.log`
- エラー発生時はその時点の画面スクリーンショットを `logs/error_*.png` に保存
- 異常終了時はプロセスの終了コードが1になるため、タスクスケジューラの
  「履歴」タブで失敗を検知できる
