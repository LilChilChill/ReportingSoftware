import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from core import schema_manager, template_analyzer


class TemplateSetupWindow(ctk.CTkToplevel):
    def __init__(self, parent, on_done=None):
        super().__init__(parent)
        self.on_done = on_done
        self.title("Thêm template báo cáo mới")
        self.geometry("600x560")
        self.resizable(True, True)
        self.minsize(560, 480)
        self.grab_set()

        self._schema = None
        self._schema_path = None
        self._file_path = None

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 20, "pady": 10}

        ctk.CTkLabel(self, text="Thêm template báo cáo mới", font=ctk.CTkFont(size=18, weight="bold")).pack(**pad)

        # Report name
        name_frame = ctk.CTkFrame(self, fg_color="transparent")
        name_frame.pack(fill="x", **pad)
        ctk.CTkLabel(name_frame, text="Tên báo cáo:").pack(side="left")
        self.name_entry = ctk.CTkEntry(name_frame, placeholder_text="VD: Báo cáo kho hàng ngày", width=380)
        self.name_entry.pack(side="left", padx=(10, 0))
        self.name_entry.bind("<KeyRelease>", lambda e: self._check_ready())

        # File picker
        file_frame = ctk.CTkFrame(self, fg_color="transparent")
        file_frame.pack(fill="x", **pad)
        ctk.CTkLabel(file_frame, text="File Excel mẫu:").pack(side="left")
        self.file_label = ctk.CTkLabel(file_frame, text="Chưa chọn file", text_color="gray")
        self.file_label.pack(side="left", padx=(10, 0))
        ctk.CTkButton(file_frame, text="Chọn file", width=100, command=self._pick_file).pack(side="right")

        # Analyze button
        self.analyze_btn = ctk.CTkButton(
            self, text="Phân tích template", command=self._start_analyze, state="disabled"
        )
        self.analyze_btn.pack(**pad)

        # Status / progress
        self.status_label = ctk.CTkLabel(self, text="", text_color="gray")
        self.status_label.pack()

        # Fields preview
        ctk.CTkLabel(self, text="Các trường số liệu tìm thấy:", anchor="w").pack(fill="x", padx=20)

        # Bottom buttons — pack trước để luôn hiện ở dưới
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(side="bottom", fill="x", padx=20, pady=10)

        ctk.CTkButton(btn_frame, text="Hủy", fg_color="gray", command=self.destroy).pack(side="left")
        self.save_btn = ctk.CTkButton(btn_frame, text="Lưu template", command=self._save, state="disabled")
        self.save_btn.pack(side="right")
        ctk.CTkButton(btn_frame, text="+ Thêm trường thủ công", command=self._add_field_dialog).pack(side="right", padx=10)

        # Fields list — fill phần còn lại
        self.fields_frame = ctk.CTkScrollableFrame(self)
        self.fields_frame.pack(fill="both", expand=True, padx=20, pady=(5, 0))

    def _pick_file(self):
        path = filedialog.askopenfilename(
            title="Chọn file Excel mẫu",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")],
        )
        if path:
            self._file_path = path
            short = path if len(path) <= 50 else "..." + path[-47:]
            self.file_label.configure(text=short, text_color="white")
            self._check_ready()

    def _check_ready(self):
        if self._file_path and self.name_entry.get().strip():
            self.analyze_btn.configure(state="normal")

    def _start_analyze(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập tên báo cáo.")
            return

        self.analyze_btn.configure(state="disabled", text="Đang phân tích...")
        self.status_label.configure(text="Đang gửi lên AI để phân tích...", text_color="orange")

        def run():
            try:
                schema, path = template_analyzer.analyze_and_save(self._file_path, name)
                self._schema = schema
                self._schema_path = path
                self.after(0, self._on_analyze_done)
            except Exception as e:
                self.after(0, lambda: self._on_analyze_error(str(e)))

        threading.Thread(target=run, daemon=True).start()

    def _on_analyze_done(self):
        self.status_label.configure(
            text=f"Tìm thấy {len(self._schema.get('fields', []))} trường số liệu.", text_color="green"
        )
        self.analyze_btn.configure(state="normal", text="Phân tích lại")
        self.save_btn.configure(state="normal")
        self._render_fields()

    def _on_analyze_error(self, err):
        self.status_label.configure(text=f"Lỗi: {err}", text_color="red")
        self.analyze_btn.configure(state="normal", text="Phân tích template")

    def _render_fields(self):
        for w in self.fields_frame.winfo_children():
            w.destroy()

        for i, field in enumerate(self._schema.get("fields", [])):
            row = ctk.CTkFrame(self.fields_frame, fg_color=("gray90", "gray20"))
            row.pack(fill="x", pady=2)

            ctk.CTkLabel(row, text=f"{field['name']}", font=ctk.CTkFont(weight="bold"), width=160, anchor="w").pack(side="left", padx=8, pady=4)
            ctk.CTkLabel(row, text=f"{field.get('cell','')} | {field.get('unit') or 'no unit'}", text_color="gray").pack(side="left")
            ctk.CTkButton(row, text="Xóa", width=50, fg_color="red", hover_color="darkred",
                          command=lambda n=field["name"]: self._remove_field(n)).pack(side="right", padx=4)

    def _remove_field(self, name):
        self._schema = schema_manager.delete_field(self._schema, name)
        self._render_fields()

    def _add_field_dialog(self):
        if not self._schema:
            messagebox.showinfo("Chưa có template", "Vui lòng phân tích template trước.")
            return
        AddFieldDialog(self, self._schema, callback=self._on_field_added)

    def _on_field_added(self, field):
        self._schema = schema_manager.add_field(self._schema, field)
        self._render_fields()

    def _save(self):
        schema_manager.save_schema(self._schema, self._schema_path)
        messagebox.showinfo("Thành công", f"Đã lưu template '{self._schema['name']}'.")
        if self.on_done:
            self.on_done(self._schema, self._schema_path)
        self.destroy()


class AddFieldDialog(ctk.CTkToplevel):
    def __init__(self, parent, schema, callback):
        super().__init__(parent)
        self.callback = callback
        self.title("Thêm trường thủ công")
        self.geometry("400x300")
        self.resizable(False, False)
        self.grab_set()

        fields_info = [
            ("Tên trường:", "name_entry", "VD: Gạo trắng"),
            ("Ô Excel (cell):", "cell_entry", "VD: B5"),
            ("Sheet:", "sheet_entry", "VD: Sheet1"),
            ("Mô tả:", "desc_entry", "VD: Số kg gạo trắng tồn kho"),
            ("Đơn vị:", "unit_entry", "VD: kg"),
        ]

        for label, attr, placeholder in fields_info:
            row = ctk.CTkFrame(self, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=5)
            ctk.CTkLabel(row, text=label, width=130, anchor="w").pack(side="left")
            entry = ctk.CTkEntry(row, placeholder_text=placeholder)
            entry.pack(side="left", fill="x", expand=True)
            setattr(self, attr, entry)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(btn_frame, text="Hủy", fg_color="gray", command=self.destroy).pack(side="left")
        ctk.CTkButton(btn_frame, text="Thêm", command=self._submit).pack(side="right")

    def _submit(self):
        name = self.name_entry.get().strip()
        cell = self.cell_entry.get().strip()
        if not name or not cell:
            messagebox.showwarning("Thiếu thông tin", "Tên trường và ô Excel là bắt buộc.")
            return
        field = {
            "name": name,
            "cell": cell,
            "sheet": self.sheet_entry.get().strip() or "Sheet1",
            "description": self.desc_entry.get().strip(),
            "unit": self.unit_entry.get().strip(),
        }
        self.callback(field)
        self.destroy()
