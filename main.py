import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

if not os.environ.get("ANTHROPIC_API_KEY"):
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Thiếu API Key", "Không tìm thấy ANTHROPIC_API_KEY trong file .env")
    raise SystemExit(1)

from ui.main_window import MainWindow

if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
