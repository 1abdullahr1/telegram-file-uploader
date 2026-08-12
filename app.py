import os
import sys
import json
import threading
import winreg
import requests
import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

DEFAULT_CONFIG = {
    "bot_token": "",
    "chat_id": "",
    "auto_proxy": True,
    "custom_proxy": ""
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                DEFAULT_CONFIG.update(data)
        except Exception:
            pass
    return DEFAULT_CONFIG

def save_config(config_data):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=4)
    except Exception as e:
        print("Failed to save config:", e)

def get_windows_proxy():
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

class TelegramUploaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Telegram File Uploader Pro")
        self.geometry("920x680")
        self.minsize(850, 600)

        self.config_data = load_config()
        self.files_list = []

        self.create_ui()
        self.check_connection_async()

    def create_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.header_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="#1e1e2e")
        self.header_frame.grid(row=0, column=0, padx=15, pady=(15, 5), sticky="ew")
        
        self.title_label = ctk.CTkLabel(
            self.header_frame, text="Telegram File Uploader", 
            font=ctk.CTkFont(size=20, weight="bold"), text_color="#89b4fa"
        )
        self.title_label.pack(side="left", padx=15, pady=12)

        self.status_badge = ctk.CTkLabel(
            self.header_frame, text="Checking connection...", 
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#f9e2af", fg_color="#313244", corner_radius=6, padx=10, pady=4
        )
        self.status_badge.pack(side="right", padx=15, pady=12)

        self.settings_frame = ctk.CTkFrame(self, corner_radius=10)
        self.settings_frame.grid(row=1, column=0, padx=15, pady=5, sticky="ew")
        self.settings_frame.columnconfigure((1, 3), weight=1)

        ctk.CTkLabel(self.settings_frame, text="Bot Token:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, padx=(15, 5), pady=10, sticky="w")
        self.token_entry = ctk.CTkEntry(self.settings_frame, placeholder_text="Enter Telegram Bot Token")
        self.token_entry.insert(0, self.config_data.get("bot_token", ""))
        self.token_entry.grid(row=0, column=1, padx=5, pady=10, sticky="ew")

        ctk.CTkLabel(self.settings_frame, text="Chat ID:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=2, padx=(15, 5), pady=10, sticky="w")
        self.chat_entry = ctk.CTkEntry(self.settings_frame, placeholder_text="Enter Telegram Chat ID")
        self.chat_entry.insert(0, self.config_data.get("chat_id", ""))
        self.chat_entry.grid(row=0, column=3, padx=5, pady=10, sticky="ew")

        self.save_btn = ctk.CTkButton(self.settings_frame, text="Save Settings", width=110, command=self.save_settings, fg_color="#a6e3a1", text_color="#11111b", hover_color="#94e2d5")
        self.save_btn.grid(row=0, column=4, padx=5, pady=10)

        self.fetch_btn = ctk.CTkButton(self.settings_frame, text="Auto-Fetch ID", width=110, command=self.auto_fetch_chat_id, fg_color="#fab387", text_color="#11111b", hover_color="#f9e2af")
        self.fetch_btn.grid(row=0, column=5, padx=(5, 15), pady=10)

        self.content_frame = ctk.CTkFrame(self, corner_radius=10)
        self.content_frame.grid(row=2, column=0, padx=15, pady=5, sticky="nsew")
        self.content_frame.columnconfigure(0, weight=3)
        self.content_frame.columnconfigure(1, weight=1)
        self.content_frame.rowconfigure(0, weight=1)

        self.file_section = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.file_section.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.file_section.columnconfigure(0, weight=1)
        self.file_section.rowconfigure(1, weight=1)

        self.action_bar = ctk.CTkFrame(self.file_section, fg_color="transparent")
        self.action_bar.grid(row=0, column=0, sticky="ew", pady=(0, 5))

        self.add_files_btn = ctk.CTkButton(self.action_bar, text="+ Add Files", width=100, command=self.add_files, fg_color="#89b4fa", hover_color="#74c7ec")
        self.add_files_btn.pack(side="left", padx=(0, 5))

        self.add_folder_btn = ctk.CTkButton(self.action_bar, text="+ Add Folder", width=100, command=self.add_folder, fg_color="#89b4fa", hover_color="#74c7ec")
        self.add_folder_btn.pack(side="left", padx=5)

        self.remove_btn = ctk.CTkButton(self.action_bar, text="Remove Selected", width=120, command=self.remove_selected, fg_color="#f38ba8", hover_color="#eba0ac")
        self.remove_btn.pack(side="left", padx=5)

        self.clear_btn = ctk.CTkButton(self.action_bar, text="Clear All", width=80, command=self.clear_all, fg_color="#45475a", hover_color="#585b70")
        self.clear_btn.pack(side="left", padx=5)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#181825", foreground="#cdd6f4", fieldbackground="#181825", rowheight=26, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#313244", foreground="#cdd6f4", font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", "#45475a")], foreground=[("selected", "#89b4fa")])

        self.tree_frame = ctk.CTkFrame(self.file_section, corner_radius=6)
        self.tree_frame.grid(row=1, column=0, sticky="nsew")
        self.tree_frame.columnconfigure(0, weight=1)
        self.tree_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(self.tree_frame, columns=("num", "orig", "new", "size", "status"), show="headings", selectmode="extended")
        self.tree.heading("num", text="#")
        self.tree.heading("orig", text="Original File Name")
        self.tree.heading("new", text="Upload File Name")
        self.tree.heading("size", text="Size")
        self.tree.heading("status", text="Status")

        self.tree.column("num", width=35, anchor="center")
        self.tree.column("orig", width=220, anchor="w")
        self.tree.column("new", width=220, anchor="w")
        self.tree.column("size", width=80, anchor="e")
        self.tree.column("status", width=100, anchor="center")

        self.tree.grid(row=0, column=0, sticky="nsew")

        self.scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.grid(row=0, column=1, sticky="ns")

        self.tree.bind("<Double-1>", self.on_tree_double_click)

        self.rename_panel = ctk.CTkFrame(self.content_frame, corner_radius=8, fg_color="#181825")
        self.rename_panel.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

        ctk.CTkLabel(self.rename_panel, text="Rename Tools", font=ctk.CTkFont(size=14, weight="bold"), text_color="#cba6f7").pack(pady=(12, 8))

        ctk.CTkLabel(self.rename_panel, text="Single File Rename:", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=(5, 2))
        self.single_rename_entry = ctk.CTkEntry(self.rename_panel, placeholder_text="Select a file to edit name")
        self.single_rename_entry.pack(fill="x", padx=10, pady=2)

        self.apply_single_btn = ctk.CTkButton(self.rename_panel, text="Apply Rename", width=120, command=self.apply_single_rename, fg_color="#b4befe", text_color="#11111b", hover_color="#89b4fa")
        self.apply_single_btn.pack(anchor="e", padx=10, pady=(2, 10))

        ctk.CTkLabel(self.rename_panel, text="Batch Rename All:", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=(10, 2))

        self.prefix_entry = ctk.CTkEntry(self.rename_panel, placeholder_text="Add Prefix (e.g. Doc_)")
        self.prefix_entry.pack(fill="x", padx=10, pady=2)

        self.suffix_entry = ctk.CTkEntry(self.rename_panel, placeholder_text="Add Suffix (e.g. _final)")
        self.suffix_entry.pack(fill="x", padx=10, pady=2)

        self.find_entry = ctk.CTkEntry(self.rename_panel, placeholder_text="Find Text")
        self.find_entry.pack(fill="x", padx=10, pady=2)

        self.replace_entry = ctk.CTkEntry(self.rename_panel, placeholder_text="Replace Text")
        self.replace_entry.pack(fill="x", padx=10, pady=2)

        self.apply_batch_btn = ctk.CTkButton(self.rename_panel, text="Apply Batch Rename", command=self.apply_batch_rename, fg_color="#cba6f7", text_color="#11111b", hover_color="#f5c2e7")
        self.apply_batch_btn.pack(fill="x", padx=10, pady=(6, 2))

        self.reset_names_btn = ctk.CTkButton(self.rename_panel, text="Reset Names", command=self.reset_names, fg_color="#45475a", hover_color="#585b70")
        self.reset_names_btn.pack(fill="x", padx=10, pady=(2, 10))

        self.bottom_frame = ctk.CTkFrame(self, corner_radius=10)
        self.bottom_frame.grid(row=3, column=0, padx=15, pady=(5, 15), sticky="ew")
        self.bottom_frame.columnconfigure(1, weight=1)

        self.upload_btn = ctk.CTkButton(
            self.bottom_frame, text="START UPLOAD", font=ctk.CTkFont(size=14, weight="bold"),
            height=40, width=160, command=self.start_upload_thread, fg_color="#a6e3a1", text_color="#11111b", hover_color="#94e2d5"
        )
        self.upload_btn.grid(row=0, column=0, padx=15, pady=15)

        self.progress_bar = ctk.CTkProgressBar(self.bottom_frame)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=0, column=1, padx=15, pady=15, sticky="ew")

        self.log_label = ctk.CTkLabel(self.bottom_frame, text="Ready", font=ctk.CTkFont(size=11), text_color="#a6adc8")
        self.log_label.grid(row=0, column=2, padx=15, pady=15)

    def check_connection_async(self):
        threading.Thread(target=self.check_connection, daemon=True).start()

    def check_connection(self):
        token = self.token_entry.get().strip()
        proxy = get_windows_proxy()
        
        status_text = "Direct Connection"
        if proxy:
            status_text = f"Proxy Detected ({proxy.get('http')})"

        if not token:
            self.update_status("No Bot Token", "#f38ba8")
            return

        try:
            url = f"https://api.telegram.org/bot{token}/getMe"
            res = requests.get(url, proxies=proxy, timeout=5)
            if res.status_code == 200 and res.json().get("ok"):
                bot_name = res.json()["result"]["username"]
                self.update_status(f"Online (@{bot_name}) | {status_text}", "#a6e3a1")
            else:
                self.update_status("Invalid Token", "#f38ba8")
        except Exception:
            self.update_status(f"Offline / Blocked | {status_text}", "#f38ba8")

    def update_status(self, text, color):
        self.status_badge.configure(text=text, text_color=color)

    def save_settings(self):
        self.config_data["bot_token"] = self.token_entry.get().strip()
        self.config_data["chat_id"] = self.chat_entry.get().strip()
        save_config(self.config_data)
        messagebox.showinfo("Saved", "Settings saved successfully.")
        self.check_connection_async()

    def auto_fetch_chat_id(self):
        token = self.token_entry.get().strip()
        if not token:
            messagebox.showwarning("Missing Token", "Please enter a Bot Token first.")
            return

        proxy = get_windows_proxy()
        url = f"https://api.telegram.org/bot{token}/getUpdates"
        try:
            res = requests.get(url, proxies=proxy, timeout=10)
            data = res.json()
            if data.get("ok") and data.get("result"):
                for update in reversed(data["result"]):
                    if "message" in update and "chat" in update["message"]:
                        chat_id = str(update["message"]["chat"]["id"])
                        self.chat_entry.delete(0, "end")
                        self.chat_entry.insert(0, chat_id)
                        self.save_settings()
                        messagebox.showinfo("Found Chat ID", f"Detected Chat ID: {chat_id}")
                        return
            messagebox.showwarning("No Messages", "No messages found. Please open your bot in Telegram and send a message, then try again.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to fetch updates: {e}")

    def add_files(self):
        paths = filedialog.askopenfilenames(title="Select Files to Upload")
        if paths:
            for p in paths:
                self.add_file_to_list(p)
            self.refresh_table()

    def add_folder(self):
        folder = filedialog.askdirectory(title="Select Folder to Upload")
        if folder:
            for root, _, files in os.walk(folder):
                for f in files:
                    self.add_file_to_list(os.path.join(root, f))
            self.refresh_table()

    def add_file_to_list(self, file_path):
        if any(item["path"] == file_path for item in self.files_list):
            return
        orig_name = os.path.basename(file_path)
        size_bytes = os.path.getsize(file_path)
        size_mb = size_bytes / (1024 * 1024)
        size_str = f"{size_mb:.2f} MB"
        
        status = "Pending"
        if size_mb > 50:
            status = "Too Large (>50MB)"

        self.files_list.append({
            "path": file_path,
            "orig_name": orig_name,
            "new_name": orig_name,
            "size": size_str,
            "size_mb": size_mb,
            "status": status
        })

    def refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for idx, f in enumerate(self.files_list, 1):
            self.tree.insert("", "end", iid=str(idx-1), values=(idx, f["orig_name"], f["new_name"], f["size"], f["status"]))

    def remove_selected(self):
        selected = self.tree.selection()
        if selected:
            indices = sorted([int(i) for i in selected], reverse=True)
            for idx in indices:
                del self.files_list[idx]
            self.refresh_table()

    def clear_all(self):
        self.files_list.clear()
        self.refresh_table()

    def on_tree_double_click(self, event):
        selected = self.tree.selection()
        if selected:
            idx = int(selected[0])
            current_name = self.files_list[idx]["new_name"]
            self.single_rename_entry.delete(0, "end")
            self.single_rename_entry.insert(0, current_name)

    def apply_single_rename(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a file from the table to rename.")
            return
        idx = int(selected[0])
        new_val = self.single_rename_entry.get().strip()
        if new_val:
            self.files_list[idx]["new_name"] = new_val
            self.refresh_table()

    def apply_batch_rename(self):
        prefix = self.prefix_entry.get()
        suffix = self.suffix_entry.get()
        find_txt = self.find_entry.get()
        replace_txt = self.replace_entry.get()

        for item in self.files_list:
            base, ext = os.path.splitext(item["orig_name"])
            name = base
            if find_txt:
                name = name.replace(find_txt, replace_txt)
            if prefix:
                name = prefix + name
            if suffix:
                name = name + suffix
            item["new_name"] = name + ext
        self.refresh_table()

    def reset_names(self):
        for item in self.files_list:
            item["new_name"] = item["orig_name"]
        self.refresh_table()

    def start_upload_thread(self):
        token = self.token_entry.get().strip()
        chat_id = self.chat_entry.get().strip()

        if not token or not chat_id:
            messagebox.showerror("Missing Info", "Please ensure Bot Token and Chat ID are entered.")
            return

        if not self.files_list:
            messagebox.showwarning("No Files", "Please add at least one file to upload.")
            return

        self.upload_btn.configure(state="disabled")
        threading.Thread(target=self.upload_process, args=(token, chat_id), daemon=True).start()

    def upload_process(self, token, chat_id):
        proxy = get_windows_proxy()
        total_files = len(self.files_list)
        url = f"https://api.telegram.org/bot{token}/sendDocument"

        for idx, item in enumerate(self.files_list):
            if item["size_mb"] > 50:
                item["status"] = "Skipped (>50MB)"
                self.refresh_table()
                continue

            item["status"] = "Uploading..."
            self.refresh_table()
            self.log_label.configure(text=f"Uploading ({idx+1}/{total_files}): {item['new_name']}")
            self.progress_bar.set((idx) / total_files)

            try:
                with open(item["path"], "rb") as f:
                    files = {"document": (item["new_name"], f)}
                    data = {"chat_id": chat_id}
                    res = requests.post(url, data=data, files=files, proxies=proxy, timeout=300)
                    if res.status_code == 200 and res.json().get("ok"):
                        item["status"] = "Completed"
                    else:
                        item["status"] = "Failed"
            except Exception as e:
                item["status"] = "Error"
                print("Upload error:", e)

            self.refresh_table()
            self.progress_bar.set((idx + 1) / total_files)

        self.log_label.configure(text="All uploads finished.")
        self.upload_btn.configure(state="normal")
        messagebox.showinfo("Upload Finished", "Batch upload process completed.")

if __name__ == "__main__":
    app = TelegramUploaderApp()
    app.mainloop()
