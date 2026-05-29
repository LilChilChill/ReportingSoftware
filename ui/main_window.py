import os
from tkinter import messagebox

import customtkinter as ctk

from core import schema_manager
from ui.template_setup import TemplateSetupWindow
from ui.report_gen import ReportGenWindow


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Phần mềm hỗ trợ báo cáo")
        self.geometry("720x520")
        self.minsize(600, 400)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._schemas: list[dict] = []
        self._selected_schema: dict | None = None
        self._selected_schema_path: str | None = None

        self._build_ui()
        self._load_schemas()

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, height=60, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="Phần mềm hỗ trợ báo cáo", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left", padx=20)

        # Main layout
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=15, pady=15)

        # Left sidebar — template list
        sidebar = ctk.CTkFrame(body, width=240)
        sidebar.pack(side="left", fill="y", padx=(0, 10))
        sidebar.pack_propagate(False)

        ctk.CTkLabel(sidebar, text="Template báo cáo", font=ctk.CTkFont(weight="bold")).pack(pady=(12, 6))

        self.schema_list = ctk.CTkScrollableFrame(sidebar)
        self.schema_list.pack(fill="both", expand=True, padx=8)

        ctk.CTkButton(sidebar, text="+ Thêm template mới", command=self._open_template_setup).pack(
            padx=8, pady=10, fill="x"
        )

        # Right content area
        content = ctk.CTkFrame(body)
        content.pack(side="left", fill="both", expand=True)

        self.content_label = ctk.CTkLabel(
            content,
            text="Chọn một template báo cáo\nở bên trái để bắt đầu",
            font=ctk.CTkFont(size=15),
            text_color="gray",
        )
        self.content_label.pack(expand=True)

        # Schema detail panel (hidden until selection)
        self.detail_frame = ctk.CTkFrame(content, fg_color="transparent")

        self._schema_title_var = ctk.StringVar()
        self._schema_info_var = ctk.StringVar()

        ctk.CTkLabel(self.detail_frame, text="", textvariable=self._schema_title_var,
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(20, 5), padx=20, anchor="w")

        ctk.CTkLabel(self.detail_frame, text="", textvariable=self._schema_info_var,
                     text_color="gray").pack(padx=20, anchor="w")

        btn_row = ctk.CTkFrame(self.detail_frame, fg_color="transparent")
        btn_row.pack(pady=20, padx=20, fill="x")

        ctk.CTkButton(btn_row, text="Tạo báo cáo hôm nay", height=42,
                      font=ctk.CTkFont(size=14), command=self._open_report_gen).pack(side="left")

        ctk.CTkButton(btn_row, text="Xóa template", fg_color="red", hover_color="darkred",
                      command=self._delete_schema).pack(side="right")

        # Fields preview inside detail
        ctk.CTkLabel(self.detail_frame, text="Các trường trong template:").pack(padx=20, anchor="w")
        self.fields_preview = ctk.CTkScrollableFrame(self.detail_frame, height=250)
        self.fields_preview.pack(fill="both", expand=True, padx=20, pady=(5, 15))

    def _load_schemas(self):
        for w in self.schema_list.winfo_children():
            w.destroy()

        self._schemas = schema_manager.list_schemas()

        if not self._schemas:
            ctk.CTkLabel(self.schema_list, text="Chưa có template\nnào.", text_color="gray").pack(pady=20)
            return

        for s in self._schemas:
            btn = ctk.CTkButton(
                self.schema_list,
                text=s["name"],
                anchor="w",
                fg_color="transparent",
                hover_color=("gray80", "gray30"),
                command=lambda sc=s: self._select_schema(sc),
            )
            btn.pack(fill="x", pady=2)

    def _select_schema(self, schema_meta: dict):
        self._selected_schema = schema_manager.load_schema(schema_meta["path"])
        self._selected_schema_path = schema_meta["path"]

        self.content_label.pack_forget()
        self.detail_frame.pack(fill="both", expand=True)

        self._schema_title_var.set(self._selected_schema["name"])
        self._schema_info_var.set(
            f"{schema_meta['field_count']} trường  •  Tạo lúc: {schema_meta.get('created_at', '')[:10]}"
        )

        for w in self.fields_preview.winfo_children():
            w.destroy()

        for field in self._selected_schema.get("fields", []):
            row = ctk.CTkFrame(self.fields_preview, fg_color=("gray90", "gray20"))
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=field["name"], font=ctk.CTkFont(weight="bold"), width=160, anchor="w").pack(side="left", padx=8, pady=4)
            ctk.CTkLabel(row, text=f"{field.get('cell','')}  {field.get('unit') or ''}", text_color="gray").pack(side="left")

    def _open_template_setup(self):
        TemplateSetupWindow(self, on_done=lambda s, p: self._load_schemas())

    def _open_report_gen(self):
        if not self._selected_schema:
            return
        ReportGenWindow(self, self._selected_schema, self._selected_schema_path)

    def _delete_schema(self):
        if not self._selected_schema_path:
            return
        name = self._selected_schema.get("name", "")
        if not messagebox.askyesno("Xác nhận xóa", f"Xóa template '{name}'?"):
            return
        schema_manager.delete_schema(self._selected_schema_path)
        self._selected_schema = None
        self._selected_schema_path = None
        self.detail_frame.pack_forget()
        self.content_label.pack(expand=True)
        self._load_schemas()
