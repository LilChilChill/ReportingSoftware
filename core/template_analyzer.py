import json
import base64
import os
from pathlib import Path

import anthropic
import openpyxl
from openpyxl.utils import get_column_letter

from core.schema_manager import save_schema


def _excel_to_text(file_path: str) -> str:
    """Convert Excel file to a readable text representation for Claude."""
    wb = openpyxl.load_workbook(file_path, data_only=True)
    lines = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        lines.append(f"=== Sheet: {sheet_name} ===")
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is not None:
                    col_letter = get_column_letter(cell.column)
                    lines.append(f"  [{col_letter}{cell.row}] {cell.value}")
    return "\n".join(lines)


def analyze_template(file_path: str, report_name: str) -> dict:
    """
    Send Excel content to Claude and extract a schema of fillable fields.
    Returns a schema dict ready to be saved.
    """
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

    excel_text = _excel_to_text(file_path)

    prompt = f"""Bạn đang phân tích một file Excel báo cáo của một chi nhánh kinh doanh.

Dưới đây là nội dung file Excel (theo định dạng [CộtHàng] Giá_trị):

{excel_text}

Nhiệm vụ của bạn:
1. Xác định tất cả các ô (cells) chứa số liệu cần điền vào báo cáo (không phải tiêu đề, nhãn, công thức cố định).
2. Với mỗi ô số liệu, hãy xác định:
   - "name": tên ngắn gọn mô tả số liệu đó (ví dụ: "Gạo trắng", "Doanh thu buổi sáng")
   - "cell": tọa độ ô (ví dụ: "B5")
   - "sheet": tên sheet
   - "description": mô tả chi tiết hơn về số liệu
   - "unit": đơn vị tính nếu có (kg, lít, đồng, ...), để trống nếu không có

Trả về JSON theo đúng định dạng sau, KHÔNG có text nào khác ngoài JSON:
{{
  "name": "{report_name}",
  "template_path": "{file_path}",
  "fields": [
    {{
      "name": "tên số liệu",
      "cell": "B5",
      "sheet": "Sheet1",
      "description": "mô tả",
      "unit": "kg"
    }}
  ]
}}"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    # Remove markdown code blocks if Claude wraps in them
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    schema = json.loads(raw)
    schema["template_path"] = file_path
    return schema


def analyze_and_save(file_path: str, report_name: str) -> tuple[dict, str]:
    """Analyze template and save schema. Returns (schema, saved_path)."""
    schema = analyze_template(file_path, report_name)
    path = save_schema(schema)
    return schema, path
