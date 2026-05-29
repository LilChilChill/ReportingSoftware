import base64
import json
import os
from pathlib import Path

import anthropic


def _encode_image(image_path: str) -> tuple[str, str]:
    """Return (base64_data, media_type)."""
    suffix = Path(image_path).suffix.lower()
    media_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    media_type = media_map.get(suffix, "image/jpeg")
    with open(image_path, "rb") as f:
        data = base64.standard_b64encode(f.read()).decode("utf-8")
    return data, media_type


def extract_data_from_image(image_path: str, schema: dict) -> dict:
    """
    Send handwritten note image to Claude Vision.
    Returns {field_name: value} mapping based on schema fields.
    """
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

    img_data, media_type = _encode_image(image_path)

    fields_desc = "\n".join(
        f'- "{f["name"]}": {f["description"]} (đơn vị: {f.get("unit") or "không có"})'
        for f in schema.get("fields", [])
    )

    prompt = f"""Đây là một tờ giấy ghi tay số liệu của một chi nhánh kinh doanh.

Báo cáo cần các số liệu sau:
{fields_desc}

Nhiệm vụ:
1. Đọc toàn bộ nội dung tờ giấy trong ảnh.
2. Map các số liệu tìm được vào đúng tên trường ở trên.
3. Nếu một số liệu không tìm thấy trong ảnh, đặt giá trị là null.
4. Nếu tìm thấy số liệu nhưng không khớp với bất kỳ trường nào, thêm vào "unknown_fields".

Trả về JSON theo định dạng sau, KHÔNG có text nào khác:
{{
  "extracted": {{
    "tên trường 1": giá_trị_số_hoặc_chuỗi,
    "tên trường 2": null
  }},
  "unknown_fields": {{
    "tên không khớp": giá_trị
  }},
  "raw_text": "toàn bộ text đọc được từ ảnh"
}}"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": img_data,
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    )

    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)
