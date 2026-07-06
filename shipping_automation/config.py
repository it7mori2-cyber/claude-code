"""設定値。認証情報以外のパラメータをここに集約する。"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# --- URL ---
SSO_LOGIN_URL = "https://cas-exauth.it-ex.com/idp/profile/SAML2/Redirect/SSO?execution=e1s2"
ECJOY_UPLOAD_URL = "https://www.ecjoy.com/A1434C.doit"

# --- 画面上のメニュー/ラベル文言 ---
MENU_ORDER_INQUIRY = "注文照会"
MENU_DELIVERY_SLIP_INQUIRY = "納品伝票照会"
SEARCH_DATE_LABEL = "出荷日"
SEARCH_BUTTON_TEXT = "検索"
DOWNLOAD_BUTTON_CANDIDATES = ["ダウンロード", "CSV出力", "Excel出力", "出力"]
UPLOAD_BUTTON_CANDIDATES = ["アップロード", "登録", "実行"]

# --- ECJOY アップロード ---
SUPPLIER_NAME = "SBC＆S"

# --- ①(取得Excel)の列 → ②(出力CSV)の列 マッピング ---
# key: 出力CSVの列, value: 取得Excelの列(Excel列記号)
SOURCE_COLUMNS = {
    "A": "J",
    "B": "Z",
    "C": "AF",
    "G": "Y",
    "F": "U",
}
SOURCE_HEADER_ROW = 1  # ①の1行目はヘッダーとみなし、2行目からデータ扱い

# --- 出力CSV ---
OUTPUT_HEADER = ["ECJOY！注番", "JAN", "出荷数", "出荷日", "配送業者コード", "配送業者名", "送り状番号"]
OUTPUT_FILENAME = "出荷情報_ｿﾌﾄﾊﾞﾝｸ.csv"
OUTPUT_DIR = Path.home() / "Desktop"
OUTPUT_ENCODING = "cp932"  # 添付テンプレートの文字コードに合わせる

# --- 配送業者コード変換 ---
TARGET_CARRIER_NAME = "佐川急便"
TARGET_CARRIER_CODE = "10"

# --- 実行時ディレクトリ ---
DOWNLOAD_DIR = BASE_DIR / "downloads"
LOG_DIR = BASE_DIR / "logs"

# --- ブラウザ ---
HEADLESS = True  # 初回動作確認時は False にして目視確認すること

# --- Windows資格情報マネージャーのターゲット名 ---
CRED_TARGET_SSO = "ECJOY_SSO_LOGIN"
