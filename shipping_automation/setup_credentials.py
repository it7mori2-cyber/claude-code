"""初回セットアップ用: SSOのID/パスワードをWindows資格情報マネージャーに登録する。

一度実行すればよい。パスワードは画面に表示されず、
コンソールにも保存されない(getpassで入力)。
"""
import getpass

from config import CRED_TARGET_SSO
from credentials import set_credential


def main() -> None:
    print("=== SSOログイン情報の登録 (Windows資格情報マネージャーに保存) ===")
    username = input("ユーザーID: ").strip()
    password = getpass.getpass("パスワード: ")
    if not username or not password:
        print("ユーザーID/パスワードが空です。中断しました。")
        return
    set_credential(CRED_TARGET_SSO, username, password)
    print(f"資格情報を '{CRED_TARGET_SSO}' として保存しました。")
    print("コントロールパネル > 資格情報マネージャー > Windows資格情報 から確認・変更・削除できます。")


if __name__ == "__main__":
    main()
