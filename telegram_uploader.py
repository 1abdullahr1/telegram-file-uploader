import sys
import os
import requests
import winreg

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
DEFAULT_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

def get_system_proxy():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Internet Settings")
        enabled, _ = winreg.QueryValueEx(key, "ProxyEnable")
        if enabled:
            proxy_server, _ = winreg.QueryValueEx(key, "ProxyServer")
            proxies = {}
            if "=" in proxy_server:
                parts = proxy_server.split(";")
                for part in parts:
                    if part.startswith("http="):
                        proxies["http"] = "http://" + part.split("=")[1]
                    elif part.startswith("https="):
                        proxies["https"] = "http://" + part.split("=")[1]
            else:
                proxies["http"] = "http://" + proxy_server
                proxies["https"] = "http://" + proxy_server
            return proxies
    except Exception:
        pass
    return None

def get_chat_id(token, proxy=None):
    if DEFAULT_CHAT_ID:
        return DEFAULT_CHAT_ID
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    try:
        response = requests.get(url, proxies=proxy, timeout=15)
        data = response.json()
        if data.get("ok") and data.get("result"):
            for update in reversed(data["result"]):
                if "message" in update and "chat" in update["message"]:
                    return update["message"]["chat"]["id"]
    except Exception as e:
        print(f"Error connecting to Telegram: {e}")
    return None

def upload_file(file_path, token, chat_id, proxy=None):
    if not os.path.isfile(file_path):
        print(f"File not found: {file_path}")
        return False

    file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if file_size_mb > 50:
        print(f"Skipping '{os.path.basename(file_path)}' ({file_size_mb:.1f} MB) - Telegram Bot API limit is 50MB per file.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendDocument"
    print(f"Uploading '{os.path.basename(file_path)}' ({file_size_mb:.2f} MB)...", end="", flush=True)
    
    try:
        with open(file_path, 'rb') as f:
            files = {'document': f}
            data = {'chat_id': chat_id}
            res = requests.post(url, data=data, files=files, proxies=proxy, timeout=300)
            if res.status_code == 200 and res.json().get("ok"):
                print(" SUCCESS!")
                return True
            else:
                print(f" FAILED: {res.text}")
    except Exception as e:
        print(f" ERROR: {e}")
    return False

def main():
    proxy = get_system_proxy()
    token = BOT_TOKEN or input("Enter Bot Token: ").strip()
    chat_id = get_chat_id(token, proxy)
    if not chat_id:
        chat_id = input("Enter Chat ID: ").strip()
        if not chat_id:
            print("Could not obtain Chat ID.")
            return

    print(f"Connected to Chat ID: {chat_id}")
    
    if len(sys.argv) > 1:
        targets = sys.argv[1:]
    else:
        path = input("\nEnter file or folder path to upload: ").strip('"')
        targets = [path]

    for target in targets:
        if os.path.isfile(target):
            upload_file(target, token, chat_id, proxy)
        elif os.path.isdir(target):
            for root, _, files in os.walk(target):
                for file in files:
                    upload_file(os.path.join(root, file), token, chat_id, proxy)
        else:
            print(f"Invalid path: {target}")

if __name__ == "__main__":
    main()
