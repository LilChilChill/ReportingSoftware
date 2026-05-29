import shutil
from datetime import date
from pathlib import Path

import openpyxl

OUTPUTS_DIR = Path(__file__).parent.parent / "data" / "outputs"


def fill_report(schema: dict, extracted: dict, report_date: date | None = None) -> str:
    """
    Copy template Excel and fill in extracted values.
    Returns path to the generated output file.
    """
    if report_date is None:
        report_date = date.today()

    template_path = schema.get("template_path")
    if not template_path or not Path(template_path).exists():
        raise FileNotFoundError(f"Template không tìm thấy: {template_path}")

    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    date_str = report_date.strftime("%Y-%m-%d")
    safe_name = schema["name"].replace(" ", "_").replace("/", "-")
    output_path = str(OUTPUTS_DIR / f"{safe_name}_{date_str}.xlsx")

    shutil.copy2(template_path, output_path)

    wb = openpyxl.load_workbook(output_path)

    missing_fields = []
    filled_fields = []

    for field in schema.get("fields", []):
        name = field["name"]
        value = extracted.get(name)

        if value is None:
            missing_fields.append(name)
            continue

        sheet_name = field.get("sheet")
        cell_addr = field.get("cell")

        if sheet_name and sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
        else:
            ws = wb.active

        try:
            ws[cell_addr] = value
            filled_fields.append(name)
        except Exception as e:
            missing_fields.append(f"{name} (lỗi: {e})")

    wb.save(output_path)

    return output_path, filled_fields, missing_fields


def get_output_files() -> list[dict]:
    """List all generated report files."""
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    files = []
    for f in sorted(OUTPUTS_DIR.glob("*.xlsx"), reverse=True):
        files.append({
            "name": f.stem,
            "path": str(f),
            "size_kb": round(f.stat().st_size / 1024, 1),
        })
    return files
