"""Windows資格情報マネージャー(Generic Credential)への読み書き。

スクリプトやリポジトリに平文のID/パスワードを一切保存しないため、
Windows資格情報マネージャー(コントロールパネル > 資格情報マネージャー > Windows資格情報)
に保存した値を実行時に読み出す。
"""
import win32cred


def set_credential(target_name: str, username: str, password: str) -> None:
    win32cred.CredWrite(
        {
            "Type": win32cred.CRED_TYPE_GENERIC,
            "TargetName": target_name,
            "UserName": username,
            "CredentialBlob": password,
            "Comment": "shipping_automation script credential",
            "Persist": win32cred.CRED_PERSIST_LOCAL_MACHINE,
        },
        0,
    )


def get_credential(target_name: str) -> tuple[str, str]:
    try:
        cred = win32cred.CredRead(TargetName=target_name, Type=win32cred.CRED_TYPE_GENERIC)
    except Exception as exc:  # pywin32はWinError(ERROR_NOT_FOUND)を送出する
        raise RuntimeError(
            f"資格情報 '{target_name}' がWindows資格情報マネージャーに見つかりません。"
            "先に setup_credentials.py を実行して登録してください。"
        ) from exc
    username = cred["UserName"]
    password = cred["CredentialBlob"].decode("utf-16-le")
    return username, password
