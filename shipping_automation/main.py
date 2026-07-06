"""平日11:50/16:20にWindowsタスクスケジューラから実行する想定のバッチ処理。

流れ:
  1. cas-exauth.it-ex.com にSSOログイン
  2. 注文照会 > 納品伝票照会 で本日分を検索し結果をダウンロード(①)
  3. ①の指定列を②(出力CSV)にマッピングして
     デスクトップに 出荷情報_ｿﾌﾄﾊﾞﾝｸ.csv として保存
  4. https://www.ecjoy.com/A1434C.doit で②をアップロード(仕入先: SBC＆S)

注意:
  cas-exauth.it-ex.com / ecjoy.com はいずれも認証必須で事前にDOM構造を
  確認できなかったため、フォーム要素の特定は一般的なパターンに基づく
  best-effort な実装になっている。初回は config.HEADLESS = False にして
  目視で動作確認し、失敗した手順があれば該当関数のセレクタ候補を
  実際の画面に合わせて調整すること。
"""
import csv
import datetime as dt
import logging
import sys
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string
from playwright.sync_api import Page, sync_playwright

import config
from credentials import get_credential


def setup_logging() -> Path:
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = config.LOG_DIR / f"run_{ts}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(log_path, encoding="utf-8"), logging.StreamHandler()],
    )
    return log_path


def login(page: Page) -> None:
    page.goto(config.SSO_LOGIN_URL)
    username, password = get_credential(config.CRED_TARGET_SSO)

    login_field_pairs = [
        ("#username", "#password"),
        ("input[name='j_username']", "input[name='j_password']"),
        ("input[name='username']", "input[name='password']"),
        ("input[type='text']", "input[type='password']"),
    ]
    for user_sel, pass_sel in login_field_pairs:
        if page.locator(user_sel).count() and page.locator(pass_sel).count():
            page.locator(user_sel).first.fill(username)
            page.locator(pass_sel).first.fill(password)
            break
    else:
        raise RuntimeError("ログインフォームの入力欄が見つかりません。login()のセレクタを実画面に合わせて修正してください。")

    for btn_sel in ["button[type='submit']", "input[type='submit']", "text=ログイン", "text=Login"]:
        if page.locator(btn_sel).count():
            page.locator(btn_sel).first.click()
            break
    else:
        raise RuntimeError("ログインボタンが見つかりません。login()のセレクタを実画面に合わせて修正してください。")

    page.wait_for_load_state("networkidle")
    logging.info("SSOログイン完了")


def open_delivery_slip_search(page: Page) -> None:
    page.get_by_text(config.MENU_ORDER_INQUIRY, exact=False).first.click()
    page.wait_for_load_state("networkidle")
    page.get_by_text(config.MENU_DELIVERY_SLIP_INQUIRY, exact=False).first.click()
    page.wait_for_load_state("networkidle")
    logging.info("納品伝票照会 画面に遷移")


def search_today(page: Page) -> None:
    today_str = dt.date.today().strftime("%Y/%m/%d")
    label = page.get_by_text(config.SEARCH_DATE_LABEL, exact=False).first
    date_from = label.locator("xpath=following::input[1]")
    date_to = label.locator("xpath=following::input[2]")
    date_from.fill(today_str)
    date_to.fill(today_str)

    for text in [config.SEARCH_BUTTON_TEXT]:
        sel = f"text={text}"
        if page.locator(sel).count():
            page.locator(sel).first.click()
            break
    else:
        raise RuntimeError("検索ボタンが見つかりません。search_today()のセレクタを実画面に合わせて修正してください。")

    page.wait_for_load_state("networkidle")
    logging.info("出荷日 %s で検索実行", today_str)


def download_results(page: Page) -> Path:
    config.DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    for text in config.DOWNLOAD_BUTTON_CANDIDATES:
        sel = f"text={text}"
        if page.locator(sel).count():
            with page.expect_download() as dl_info:
                page.locator(sel).first.click()
            download = dl_info.value
            dest = config.DOWNLOAD_DIR / download.suggested_filename
            download.save_as(dest)
            logging.info("検索結果をダウンロード: %s", dest)
            return dest

    raise RuntimeError(
        "ダウンロードボタンが見つかりません。download_results()のDOWNLOAD_BUTTON_CANDIDATESを実画面に合わせて修正してください。"
    )


def _col_idx(letter: str) -> int:
    return column_index_from_string(letter) - 1


def load_source_rows(path: Path) -> list[list]:
    """①(取得Excel/CSV)を読み込み、データ行(ヘッダーを除く)をリストで返す。"""
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        wb = load_workbook(path, data_only=True)
        ws = wb.active
        rows = [list(row) for row in ws.iter_rows(min_row=config.SOURCE_HEADER_ROW + 1, values_only=True)]
        return [row for row in rows if any(cell not in (None, "") for cell in row)]

    for encoding in ("cp932", "utf-8-sig", "utf-8"):
        try:
            with open(path, encoding=encoding, newline="") as f:
                all_rows = list(csv.reader(f))
            break
        except UnicodeDecodeError:
            continue
    else:
        raise RuntimeError(f"{path} の文字コードを判別できませんでした。")

    return [row for row in all_rows[config.SOURCE_HEADER_ROW :] if any(cell.strip() for cell in row)]


def build_output_rows(source_rows: list[list]) -> list[dict]:
    today_str = dt.date.today().strftime("%Y%m%d")
    idx = {col: _col_idx(letter) for col, letter in config.SOURCE_COLUMNS.items()}

    rows = []
    for src in source_rows:
        rows.append(
            {
                "A": src[idx["A"]],
                "B": src[idx["B"]],
                "C": src[idx["C"]],
                "D": today_str,
                "F": src[idx["F"]],
                "G": src[idx["G"]],
            }
        )

    all_sagawa = bool(rows) and all(str(r["F"]).strip() == config.TARGET_CARRIER_NAME for r in rows)
    carrier_code = config.TARGET_CARRIER_CODE if all_sagawa else ""
    for r in rows:
        r["E"] = carrier_code

    if not all_sagawa:
        logging.warning(
            "配送業者名が全て%sではないため、配送業者コード(E列)は空欄のままにしています。"
            "他業者のコード対応が必要な場合はbuild_output_rows()を修正してください。",
            config.TARGET_CARRIER_NAME,
        )

    return rows


def write_output_csv(rows: list[dict]) -> Path:
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = config.OUTPUT_DIR / config.OUTPUT_FILENAME
    with open(out_path, "w", encoding=config.OUTPUT_ENCODING, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(config.OUTPUT_HEADER)
        for r in rows:
            writer.writerow([r["A"], r["B"], r["C"], r["D"], r["E"], r["F"], r["G"]])
    logging.info("出力CSVを保存: %s (%d行)", out_path, len(rows))
    return out_path


def upload_to_ecjoy(page: Page, csv_path: Path) -> None:
    page.goto(config.ECJOY_UPLOAD_URL)

    file_input = page.locator("input[type='file']").first
    if not file_input.count():
        raise RuntimeError("ファイル選択欄が見つかりません。upload_to_ecjoy()を実画面に合わせて修正してください。")
    file_input.set_input_files(str(csv_path))

    selected = False
    for select in page.locator("select").all():
        options = select.locator("option").all_text_contents()
        if any(config.SUPPLIER_NAME in opt for opt in options):
            select.select_option(label=config.SUPPLIER_NAME)
            selected = True
            break
    if not selected:
        raise RuntimeError("仕入先の選択欄が見つかりません。upload_to_ecjoy()を実画面に合わせて修正してください。")

    for text in config.UPLOAD_BUTTON_CANDIDATES:
        sel = f"text={text}"
        if page.locator(sel).count():
            page.locator(sel).first.click()
            break
    else:
        raise RuntimeError("アップロードボタンが見つかりません。UPLOAD_BUTTON_CANDIDATESを実画面に合わせて修正してください。")

    page.wait_for_load_state("networkidle")
    logging.info("ECJOYへアップロード完了: 仕入先=%s ファイル=%s", config.SUPPLIER_NAME, csv_path.name)


def main() -> int:
    log_path = setup_logging()
    logging.info("=== 出荷情報アップロード処理 開始 ===")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=config.HEADLESS)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()
        try:
            login(page)
            open_delivery_slip_search(page)
            search_today(page)
            source_path = download_results(page)
            source_rows = load_source_rows(source_path)
            output_rows = build_output_rows(source_rows)
            output_path = write_output_csv(output_rows)
            upload_to_ecjoy(page, output_path)
            logging.info("=== 正常終了 ===")
            return 0
        except Exception:
            logging.exception("処理中にエラーが発生しました")
            config.LOG_DIR.mkdir(parents=True, exist_ok=True)
            ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = config.LOG_DIR / f"error_{ts}.png"
            try:
                page.screenshot(path=str(screenshot_path), full_page=True)
                logging.info("エラー時のスクリーンショットを保存: %s", screenshot_path)
            except Exception:
                pass
            return 1
        finally:
            browser.close()
            logging.info("ログファイル: %s", log_path)


if __name__ == "__main__":
    sys.exit(main())
