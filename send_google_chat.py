import os
import requests


def send_google_chat(message: str) -> None:
    webhook_url = os.environ["GOOGLE_CHAT_WEBHOOK_URL"]

    response = requests.post(
        webhook_url,
        json={"text": message},
        timeout=15,
    )
    response.raise_for_status()


if __name__ == "__main__":
    send_google_chat(
        "【Amazon自動キャンセル】チェック完了\n"
        "・確認件数：36件\n"
        "・キャンセルの恐れあり：0件\n"
        "・対応が必要な注文：なし"
    )
