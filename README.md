# Telegram File Uploader

A desktop GUI utility to upload files and folders directly to a Telegram account using Telegram Bot API. Built with Python and CustomTkinter.

## Features

- Single and batch file uploading
- Individual and bulk file renaming before upload (add prefix, suffix, find & replace)
- Automatic Windows system proxy detection for restricted networks
- Auto-fetching Chat ID from Bot updates
- Standalone executable build support via PyInstaller

## Quick Start (Executable)

Download TelegramUploader.exe from the latest Release page. No Python installation is required.

1. Launch TelegramUploader.exe.
2. Enter your Telegram Bot Token and Chat ID (or click Auto-Fetch ID after messaging your bot).
3. Click Save Settings.
4. Add files or folders and click START UPLOAD.

## Running from Source

Requirements:
- Python 3.10+
- customtkinter
- requests

```bash
pip install customtkinter requests
python app.py
```

## License

MIT
