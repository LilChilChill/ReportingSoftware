import os
import subprocess
import threading
from datetime import date
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageTk

from core import image_reader, report_filler, schema_manager


class ReportGenWindow(ctk.CTkToplevel):
    def __init__(self, parent, schema: dict, schema_path: str):
        super().__init__(parent)
        self.schema = schema
        self.schema_path = schema_path
        self.title(f"Tạo báo cáo — {schema['name']}")
        self.geometry("800x620")
        self.grab_set()

        self._image_path = None
        self._extracted = {}
        self._field_entries = {}

        self._build_ui()

    def _build_ui(self):
        # Left panel — image
        left = ctk.CTkFrame(self, width=340)
        left.pack(side="left", fill="y", padx=(15, 5), pady=15)
        left.pack_propagate(False)

        ctk.CTkLabel(left, text="Ảnh tờ giấy ghi tay", font=ctk.CTkFont(weight="bold")).pack(pady=(10, 5))

        self.img_label = ctk.CTkLabel(left, text="Chưa có ảnh\nNhấn để chọn ảnh", text_color="gray",
                                      fg_color=("gray85", "gray25"), corner_radius=8, cursor="hand2")
        self.img_label.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        self.img_label.bind("<Button-1>", lambda e: self._pick_image())

        self.read_btn = ctk.CTkButton(left, text="Đọc ảnh với AI", command=self._start_read, state="disabled")
        self.read_btn.pack(padx=10, pady=(0, 10))

        self.read_status = ctk.CTkLabel(left, text="", text_color="gray", wraplength=300)
        self.read_status.pack(padx=10)

        # Right panel — fields
        right = ctk.CTkFrame(self)
        right.pack(side="left", fill="both", expand=True, padx=(5, 15), pady=15)

        ctk.CTkLabel(right, text="Số liệu điền vào báo cáo", font=ctk.CTkFont(weight="bold")).pack(pady=(10, 5))

        # Date picker row
        date_row = ctk.CTkFrame(right, fg_color="transparent")
        date_row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(date_row, text="Ngày báo cáo:").pack(side="left")
        self.date_entry = ctk.CTkEntry(date_row, placeholder_text="YYYY-MM-DD", width=140)
        self.date_entry.insert(0, date.today().isoformat())
        self.date_entry.pack(side="left", padx=10)

        # Scrollable fields
        self.fields_scroll = ctk.CTkScrollableFrame(right, height=380)
        self.fields_scroll.pack(fill="both", expand=True, padx=10)
        self._render_fields()

        # Bottom buttons
        btn_row = ctk.CTkFrame(right, fg_color="transparent")
        btn_row.pack(fill="x", padx=10, pady=10)

        ctk.CTkButton(btn_row, text="Hủy", fg_color="gray", command=self.destroy).pack(side="left")
        ctk.CTkButton(btn_row, text="Xuất báo cáo Excel", command=self._export).pack(side="right")

    def _render_fields(self, prefill: dict | None = None):
        for w in self.fields_scroll.winfo_children():
            w.destroy()
        self._field_entries.clear()

        for field in self.schema.get("fields", []):
            name = field["name"]
            row = ctk.CTkFrame(self.fields_scroll, fg_color=("gray90", "gray20"))
            row.pack(fill="x", pady=3)

            info_col = ctk.CTkFrame(row, fg_color="transparent", width=200)
            info_col.pack(side="left", fill="y", padx=8, pady=6)
            info_col.pack_propagate(False)

            ctk.CTkLabel(info_col, text=name, font=ctk.CTkFont(weight="bold"), anchor="w").pack(anchor="w")
            unit_text = f"Đơn vị: {field.get('unit')}" if field.get("unit") else ""
            ctk.CTkLabel(info_col, text=f"{field.get('cell','')}  {unit_text}", text_color="gray", font=ctk.CTkFont(size=11)).pack(anchor="w")

            entry = ctk.CTkEntry(row, width=160, placeholder_text="Nhập tay nếu thiếu")
            if prefill and name in prefill and prefill[name] is not None:
                entry.insert(0, str(prefill[name]))
            entry.pack(side="right", padx=8, pady=6)

            self._field_entries[name] = entry

    def _pick_image(self):
        path = filedialog.askopenfilename(
            title="Chọn ảnh tờ giấy",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.gif"), ("All", "*.*")],
        )
        if not path:
            return
        self._image_path = path
        self._show_image(path)
        self.read_btn.configure(state="normal")
        self.read_status.configure(text="")

    def _show_image(self, path):
        try:
            img = Image.open(path)
            img.thumbnail((320, 400))
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
            self.img_label.configure(image=ctk_img, text="")
            self.img_label._image = ctk_img  # keep reference
        except Exception as e:
            self.img_label.configure(text=f"Không load được ảnh:\n{e}")

    def _start_read(self):
        self.read_btn.configure(state="disabled", text="Đang đọc...")
        self.read_status.configure(text="AI đang phân tích ảnh...", text_color="orange")

        def run():
            try:
                result = image_reader.extract_data_from_image(self._image_path, self.schema)
                self.after(0, lambda: self._on_read_done(result))
            except Exception as e:
                self.after(0, lambda: self._on_read_error(str(e)))

        threading.Thread(target=run, daemon=True).start()

    def _on_read_done(self, result: dict):
        self._extracted = result.get("extracted", {})
        unknown = result.get("unknown_fields", {})
        raw = result.get("raw_text", "")

        filled = sum(1 for v in self._extracted.values() if v is not None)
        total = len(self.schema.get("fields", []))

        status_text = f"Đọc xong: {filled}/{total} trường có dữ liệu."
        if unknown:
            status_text += f"\n{len(unknown)} trường không khớp: {', '.join(unknown.keys())}"

        self.read_status.configure(text=status_text, text_color="green")
        self.read_btn.configure(state="normal", text="Đọc lại")
        self._render_fields(prefill=self._extracted)

    def _on_read_error(self, err):
        self.read_status.configure(text=f"Lỗi: {err}", text_color="red")
        self.read_btn.configure(state="normal", text="Đọc ảnh với AI")

    def _export(self):
        # Collect values from entries (user may have edited manually)
        data = {}
        for name, entry in self._field_entries.items():
            val = entry.get().strip()
            if val:
                try:
                    data[name] = float(val) if "." in val else int(val)
                except ValueError:
                    data[name] = val
            else:
                data[name] = None

        date_str = self.date_entry.get().strip()
        try:
            report_date = date.fromisoformat(date_str)
        except ValueError:
            messagebox.showerror("Ngày không hợp lệ", "Vui lòng nhập ngày theo định dạng YYYY-MM-DD.")
            return

        try:
            output_path, filled, missing = report_filler.fill_report(self.schema, data, report_date)
        except Exception as e:
            messagebox.showerror("Lỗi xuất báo cáo", str(e))
            return

        msg = f"Đã xuất báo cáo thành công!\n\nFile: {output_path}"
        if missing:
            msg += f"\n\nCác trường còn trống: {', '.join(missing)}"

        if messagebox.askyesno("Thành công", msg + "\n\nMở file ngay?"):
            os.startfile(output_path)

        self.destroy()
