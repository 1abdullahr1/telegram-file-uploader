import os
import sys
import json
import threading
import winreg
import requests
import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk

# Windows 11 Fluent Dark Theme Configuration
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
        self.title("Telegram File Uploader")
        self.geometry("960x700")
        self.minsize(900, 640)

        # Windows 11 dark background color
        self.configure(fg_color="#1f1f1f")

        self.config_data = load_config()
        self.files_list = []

        self.create_ui()
        self.check_connection_async()

    def create_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header Frame (Windows 11 Mica Surface Style)
        self.header_frame = ctk.CTkFrame(self, corner_radius=8, fg_color="#2b2b2b", border_width=1, border_color="#383838")
        self.header_frame.grid(row=0, column=0, padx=20, pady=(15, 10), sticky="ew")

        self.header_left = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.header_left.pack(side="left", padx=15, pady=12)

        self.title_label = ctk.CTkLabel(
            self.header_left, text="Telegram File Uploader", 
            font=ctk.CTkFont(size=20, weight="bold"), text_color="#ffffff"
        )
        self.title_label.pack(anchor="w")

        self.subtitle_label = ctk.CTkLabel(
            self.header_left, text="Upload and rename files easily to your personal Telegram storage", 
            font=ctk.CTkFont(size=12), text_color="#adadad"
        )
        self.subtitle_label.pack(anchor="w")

        self.status_badge = ctk.CTkLabel(
            self.header_frame, text="Checking connection...", 
            font=ctk.CTkFont(size=11, weight="bold"), text_color="#ffffff", fg_color="#383838", corner_radius=12, padx=12, pady=6
        )
        self.status_badge.pack(side="right", padx=15, pady=12)

        # Main Tabview Navigation (Windows 11 Navigation Style)
        self.tabview = ctk.CTkTabview(
            self, corner_radius=8, fg_color="#2b2b2b", 
            segmented_button_fg_color="#1f1f1f", segmented_button_selected_color="#0078d4",
            segmented_button_selected_hover_color="#005a9e"
        )
        self.tabview.grid(row=1, column=0, padx=20, pady=(0, 15), sticky="nsew")

        self.tab_upload = self.tabview.add("Upload Files")
        self.tab_settings = self.tabview.add("Bot Settings")
        self.tab_guide = self.tabview.add("Setup Guide (Help)")

        self.build_upload_tab()
        self.build_settings_tab()
        self.build_guide_tab()

    def build_upload_tab(self):
        self.tab_upload.columnconfigure(0, weight=3)
        self.tab_upload.columnconfigure(1, weight=1)
        self.tab_upload.rowconfigure(0, weight=1)

        # Left Column: File Table and Action Toolbar
        self.file_left = ctk.CTkFrame(self.tab_upload, fg_color="transparent")
        self.file_left.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="nsew")
        self.file_left.columnconfigure(0, weight=1)
        self.file_left.rowconfigure(1, weight=1)

        # Toolbar Card
        self.toolbar = ctk.CTkFrame(self.file_left, corner_radius=6, fg_color="#333333")
        self.toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10), padx=2)

        self.add_files_btn = ctk.CTkButton(
            self.toolbar, text="+ Select Files", width=110, command=self.add_files, 
            fg_color="#0078d4", hover_color="#005a9e", font=ctk.CTkFont(weight="bold")
        )
        self.add_files_btn.pack(side="left", padx=8, pady=8)

        self.add_folder_btn = ctk.CTkButton(
            self.toolbar, text="+ Select Folder", width=110, command=self.add_folder, 
            fg_color="#3a3a3a", hover_color="#4a4a4a"
        )
        self.add_folder_btn.pack(side="left", padx=4, pady=8)

        self.remove_btn = ctk.CTkButton(
            self.toolbar, text="Remove Selected", width=120, command=self.remove_selected, 
            fg_color="#c42b1c", hover_color="#a82315"
        )
        self.remove_btn.pack(side="left", padx=4, pady=8)

        self.clear_btn = ctk.CTkButton(
            self.toolbar, text="Clear All", width=90, command=self.clear_all, 
            fg_color="#3a3a3a", hover_color="#4a4a4a"
        )
        self.clear_btn.pack(side="left", padx=4, pady=8)

        # File List Table (Custom Styled Treeview)
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Treeview", background="#202020", foreground="#ffffff", 
            fieldbackground="#202020", rowheight=28, font=("Segoe UI", 9)
        )
        style.configure(
            "Treeview.Heading", background="#333333", foreground="#ffffff", 
            font=("Segoe UI", 9, "bold"), borderwidth=0
        )
        style.map("Treeview", background=[("selected", "#0078d4")], foreground=[("selected", "#ffffff")])

        self.tree_frame = ctk.CTkFrame(self.file_left, corner_radius=6, fg_color="#202020", border_width=1, border_color="#383838")
        self.tree_frame.grid(row=1, column=0, sticky="nsew")
        self.tree_frame.columnconfigure(0, weight=1)
        self.tree_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            self.tree_frame, columns=("num", "orig", "new", "size", "status"), 
            show="headings", selectmode="extended"
        )
        self.tree.heading("num", text="#")
        self.tree.heading("orig", text="Original File Name")
        self.tree.heading("new", text="Upload Name")
        self.tree.heading("size", text="Size")
        self.tree.heading("status", text="Status")

        self.tree.column("num", width=35, anchor="center")
        self.tree.column("orig", width=200, anchor="w")
        self.tree.column("new", width=200, anchor="w")
        self.tree.column("size", width=80, anchor="e")
        self.tree.column("status", width=100, anchor="center")

        self.tree.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)

        self.scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.grid(row=0, column=1, sticky="ns")

        self.tree.bind("<Double-1>", self.on_tree_double_click)

        # Right Column: Rename Panel & Upload Controls
        self.file_right = ctk.CTkFrame(self.tab_upload, corner_radius=8, fg_color="#202020", border_width=1, border_color="#383838")
        self.file_right.grid(row=0, column=1, padx=(5, 10), pady=10, sticky="nsew")

        ctk.CTkLabel(self.file_right, text="File Renaming Tools", font=ctk.CTkFont(size=14, weight="bold"), text_color="#ffffff").pack(pady=(15, 5))
        ctk.CTkLabel(self.file_right, text="Change file names before sending", font=ctk.CTkFont(size=11), text_color="#adadad").pack(pady=(0, 10))

        # Single File Rename Box
        ctk.CTkLabel(self.file_right, text="Single File Rename:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=12, pady=(10, 2))
        self.single_rename_entry = ctk.CTkEntry(self.file_right, placeholder_text="Double-click a file to edit")
        self.single_rename_entry.pack(fill="x", padx=12, pady=4)

        self.apply_single_btn = ctk.CTkButton(
            self.file_right, text="Apply New Name", command=self.apply_single_rename, 
            fg_color="#3a3a3a", hover_color="#4a4a4a"
        )
        self.apply_single_btn.pack(fill="x", padx=12, pady=(2, 15))

        # Batch Rename Section
        ctk.CTkLabel(self.file_right, text="Batch Rename All Files:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=12, pady=(10, 2))

        self.prefix_entry = ctk.CTkEntry(self.file_right, placeholder_text="Add Prefix (e.g. Doc_)")
        self.prefix_entry.pack(fill="x", padx=12, pady=3)

        self.suffix_entry = ctk.CTkEntry(self.file_right, placeholder_text="Add Suffix (e.g. _v1)")
        self.suffix_entry.pack(fill="x", padx=12, pady=3)

        self.find_entry = ctk.CTkEntry(self.file_right, placeholder_text="Find text")
        self.find_entry.pack(fill="x", padx=12, pady=3)

        self.replace_entry = ctk.CTkEntry(self.file_right, placeholder_text="Replace text with")
        self.replace_entry.pack(fill="x", padx=12, pady=3)

        self.apply_batch_btn = ctk.CTkButton(
            self.file_right, text="Apply Batch Rename", command=self.apply_batch_rename, 
            fg_color="#3a3a3a", hover_color="#4a4a4a"
        )
        self.apply_batch_btn.pack(fill="x", padx=12, pady=(6, 4))

        self.reset_names_btn = ctk.CTkButton(
            self.file_right, text="Reset Original Names", command=self.reset_names, 
            fg_color="transparent", text_color="#adadad", hover_color="#2b2b2b"
        )
        self.reset_names_btn.pack(fill="x", padx=12, pady=(0, 15))

        # Upload Action Box at Bottom of Right Panel
        self.upload_card = ctk.CTkFrame(self.file_right, corner_radius=6, fg_color="#2b2b2b")
        self.upload_card.pack(fill="x", padx=10, pady=(10, 10), side="bottom")

        self.upload_btn = ctk.CTkButton(
            self.upload_card, text="START UPLOAD", font=ctk.CTkFont(size=13, weight="bold"),
            height=38, command=self.start_upload_thread, fg_color="#107c41", hover_color="#0e6b37"
        )
        self.upload_btn.pack(fill="x", padx=10, pady=(10, 5))

        self.progress_bar = ctk.CTkProgressBar(self.upload_card, height=8, progress_color="#0078d4")
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", padx=10, pady=5)

        self.log_label = ctk.CTkLabel(self.upload_card, text="Ready", font=ctk.CTkFont(size=11), text_color="#adadad")
        self.log_label.pack(pady=(0, 8))

    def build_settings_tab(self):
        self.tab_settings.columnconfigure(0, weight=1)

        self.settings_card = ctk.CTkFrame(self.tab_settings, corner_radius=8, fg_color="#202020", border_width=1, border_color="#383838")
        self.settings_card.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(self.settings_card, text="Telegram Bot Connection Settings", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(20, 5))
        ctk.CTkLabel(
            self.settings_card, 
            text="Configure your Telegram Bot Token and Chat ID below to allow uploading files directly to your account.",
            font=ctk.CTkFont(size=12), text_color="#adadad"
        ).pack(anchor="w", padx=20, pady=(0, 20))

        # Form Fields
        form = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        form.pack(fill="x", padx=20, pady=10)
        form.columnconfigure(1, weight=1)

        # Bot Token
        ctk.CTkLabel(form, text="Bot Token:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, sticky="w", pady=10)
        self.token_entry = ctk.CTkEntry(form, placeholder_text="Paste Bot Token here (e.g. 123456789:ABCdef...)")
        self.token_entry.insert(0, self.config_data.get("bot_token", ""))
        self.token_entry.grid(row=0, column=1, sticky="ew", padx=(15, 0), pady=10)

        # Chat ID
        ctk.CTkLabel(form, text="Chat ID:", font=ctk.CTkFont(weight="bold")).grid(row=1, column=0, sticky="w", pady=10)
        self.chat_entry = ctk.CTkEntry(form, placeholder_text="Your numerical Telegram Chat ID")
        self.chat_entry.insert(0, self.config_data.get("chat_id", ""))
        self.chat_entry.grid(row=1, column=1, sticky="ew", padx=(15, 0), pady=10)

        # Action Buttons
        btn_box = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        btn_box.pack(anchor="w", padx=20, pady=20)

        self.save_btn = ctk.CTkButton(
            btn_box, text="Save Settings", width=140, height=34, 
            command=self.save_settings, fg_color="#0078d4", hover_color="#005a9e", font=ctk.CTkFont(weight="bold")
        )
        self.save_btn.pack(side="left", padx=(0, 10))

        self.fetch_btn = ctk.CTkButton(
            btn_box, text="Auto-Detect My Chat ID", width=180, height=34, 
            command=self.auto_fetch_chat_id, fg_color="#3a3a3a", hover_color="#4a4a4a"
        )
        self.fetch_btn.pack(side="left", padx=10)

    def build_guide_tab(self):
        self.tab_guide.columnconfigure(0, weight=1)

        scroll = ctk.CTkScrollableFrame(self.tab_guide, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=10, pady=10)

        # Welcome Card
        card0 = ctk.CTkFrame(scroll, corner_radius=8, fg_color="#202020", border_width=1, border_color="#383838")
        card0.pack(fill="x", pady=8, padx=10)

        ctk.CTkLabel(card0, text="Beginner Guide: How to Setup Telegram Bot", font=ctk.CTkFont(size=16, weight="bold"), text_color="#ffffff").pack(anchor="w", padx=18, pady=(15, 5))
        ctk.CTkLabel(card0, text="Follow these 3 simple steps below to start uploading files to your Telegram account.", font=ctk.CTkFont(size=12), text_color="#adadad").pack(anchor="w", padx=18, pady=(0, 15))

        # Step 1
        card1 = ctk.CTkFrame(scroll, corner_radius=8, fg_color="#202020", border_width=1, border_color="#383838")
        card1.pack(fill="x", pady=8, padx=10)

        ctk.CTkLabel(card1, text="Step 1: Create your Telegram Bot", font=ctk.CTkFont(size=14, weight="bold"), text_color="#60cdff").pack(anchor="w", padx=18, pady=(12, 4))
        text1 = (
            "1. Open the Telegram application on your phone or PC.\n"
            "2. In the search bar at the top, search for @BotFather and open the verified chat.\n"
            "3. Send the message /newbot to BotFather.\n"
            "4. Choose a name and username for your bot.\n"
            "5. BotFather will send you a HTTP API Token (a long string like 123456789:ABCdef...). Copy this Token."
        )
        ctk.CTkLabel(card1, text=text1, font=ctk.CTkFont(size=12), justify="left", text_color="#d0d0d0").pack(anchor="w", padx=18, pady=(0, 15))

        # Step 2
        card2 = ctk.CTkFrame(scroll, corner_radius=8, fg_color="#202020", border_width=1, border_color="#383838")
        card2.pack(fill="x", pady=8, padx=10)

        ctk.CTkLabel(card2, text="Step 2: Enter Bot Token in App", font=ctk.CTkFont(size=14, weight="bold"), text_color="#60cdff").pack(anchor="w", padx=18, pady=(12, 4))
        text2 = (
            "1. Click on the 'Bot Settings' tab above in this application.\n"
            "2. Paste your copied Token into the 'Bot Token' field.\n"
            "3. Click 'Save Settings'."
        )
        ctk.CTkLabel(card2, text=text2, font=ctk.CTkFont(size=12), justify="left", text_color="#d0d0d0").pack(anchor="w", padx=18, pady=(0, 15))

        # Step 3
        card3 = ctk.CTkFrame(scroll, corner_radius=8, fg_color="#202020", border_width=1, border_color="#383838")
        card3.pack(fill="x", pady=8, padx=10)

        ctk.CTkLabel(card3, text="Step 3: Connect your Chat ID", font=ctk.CTkFont(size=14, weight="bold"), text_color="#60cdff").pack(anchor="w", padx=18, pady=(12, 4))
        text3 = (
            "1. Search for your new bot in Telegram and click START (or send any text message like 'hi').\n"
            "2. Return to the 'Bot Settings' tab in this app and click 'Auto-Detect My Chat ID'.\n"
            "3. The app will automatically connect to your account!\n"
            "4. Go to the 'Upload Files' tab, pick your files, and click 'START UPLOAD'."
        )
        ctk.CTkLabel(card3, text=text3, font=ctk.CTkFont(size=12), justify="left", text_color="#d0d0d0").pack(anchor="w", padx=18, pady=(0, 15))

        # Network Tip
        card4 = ctk.CTkFrame(scroll, corner_radius=8, fg_color="#202020", border_width=1, border_color="#383838")
        card4.pack(fill="x", pady=8, padx=10)

        ctk.CTkLabel(card4, text="Troubleshooting & Network Tip", font=ctk.CTkFont(size=14, weight="bold"), text_color="#f9e2af").pack(anchor="w", padx=18, pady=(12, 4))
        text4 = (
            "If your internet provider restricts Telegram (e.g., in Pakistan), ensure your VPN or Psiphon app is turned ON on your laptop.\n"
            "This application automatically detects Psiphon/Windows system proxy settings and routes your uploads through it."
        )
        ctk.CTkLabel(card4, text=text4, font=ctk.CTkFont(size=12), justify="left", text_color="#d0d0d0").pack(anchor="w", padx=18, pady=(0, 15))

    def check_connection_async(self):
        threading.Thread(target=self.check_connection, daemon=True).start()

    def check_connection(self):
        token = self.token_entry.get().strip()
        proxy = get_windows_proxy()
        
        status_text = "Direct Network"
        if proxy:
            status_text = "Proxy/VPN Active"

        if not token:
            self.update_status("Bot Setup Needed", "#c42b1c")
            return

        try:
            url = f"https://api.telegram.org/bot{token}/getMe"
            res = requests.get(url, proxies=proxy, timeout=5)
            if res.status_code == 200 and res.json().get("ok"):
                bot_name = res.json()["result"]["username"]
                self.update_status(f"Connected (@{bot_name}) | {status_text}", "#107c41")
            else:
                self.update_status("Invalid Bot Token", "#c42b1c")
        except Exception:
            self.update_status(f"Offline / VPN Needed | {status_text}", "#c42b1c")

    def update_status(self, text, color):
        self.status_badge.configure(text=text, fg_color=color)

    def save_settings(self):
        self.config_data["bot_token"] = self.token_entry.get().strip()
        self.config_data["chat_id"] = self.chat_entry.get().strip()
        save_config(self.config_data)
        messagebox.showinfo("Saved", "Bot settings saved successfully.")
        self.check_connection_async()

    def auto_fetch_chat_id(self):
        token = self.token_entry.get().strip()
        if not token:
            messagebox.showwarning("Missing Token", "Please enter your Bot Token first.")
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
                        messagebox.showinfo("Success", f"Detected Chat ID: {chat_id}")
                        return
            messagebox.showwarning("No Message Found", "Please open your bot in Telegram on your phone or PC, send a message (e.g. 'hello'), and click this button again.")
        except Exception as e:
            messagebox.showerror("Connection Error", f"Could not connect to Telegram: {e}\nEnsure your VPN is connected if required.")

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
        
        status = "Ready"
        if size_mb > 50:
            status = "Over 50MB (Skipped)"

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
            messagebox.showwarning("Selection Required", "Please click a file in the table to select it for renaming.")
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
            messagebox.showerror("Bot Setup Required", "Please enter your Bot Token and Chat ID in the 'Bot Settings' tab first.")
            return

        if not self.files_list:
            messagebox.showwarning("No Files Selected", "Please click '+ Select Files' to add files before uploading.")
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
        messagebox.showinfo("Upload Finished", "All files have been uploaded to Telegram.")

if __name__ == "__main__":
    app = TelegramUploaderApp()
    app.mainloop()
