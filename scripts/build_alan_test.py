#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 alan_sidestore_zh.json 转成 LEON 当前 8 字段格式，供客户端显示验证。

字段：name / bundleIdentifier / type / version / versionDate /
versionDescription / lock / downloadURL / iconURL / tintColor / size
bundleIdentifier = <更新日期 yyyymmdd>.<实际下载链接域名>

用法：python scripts/build_alan_test.py
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_PATH = os.path.join(BASE_DIR, "data", "alan_source_raw.json")
OUT_PATH = os.path.join(BASE_DIR, "output", "alan_test.json")

SOURCE_URL = (
    "https://raw.githubusercontent.com/weer2/trollstore-aggregate-source/"
    "refs/heads/main/output/alan_test.json"
)
ICON = (
    "https://raw.githubusercontent.com/weer2/trollstore-aggregate-source/"
    "refs/heads/main/assets/logo.png"
)
APP_ICON = "https://pics0.baidu.com/feed/30adcbef76094b3603bfdf536dcc7bd68d109d6b.png"
ADS = re.compile(
    r"(?:FastSign\s+由\s+CertFish\s+运营|轻松侧载[：:]\s*https?://\S+)"
    r"[\s\S]*$",
    re.I,
)


def host_of(url: str) -> str:
    try:
        host = urlparse(url or "").netloc
    except Exception:
        host = ""
    return host.split("@")[-1].split(":")[0].strip().lower() or "aggregate"


def ymd_of(value: str) -> str:
    m = re.search(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", value or "")
    return (f"{m.group(1)}{int(m.group(2)):02d}{int(m.group(3)):02d}"
            if m else "19700101")


def clean_desc(text: str) -> str:
    body = ADS.sub("", text or "").strip()
    return re.sub(r"\n{3,}", "\n\n", body)


def main() -> None:
    raw = json.load(open(RAW_PATH, encoding="utf-8-sig"))
    out = []
    for a in raw.get("apps", []):
        versions = a.get("versions") or []
        v = versions[0] if versions else a
        url = v.get("downloadURL") or a.get("downloadURL") or ""
        if not url:
            continue
        date = v.get("date") or a.get("versionDate") or ""
        size = v.get("size") or a.get("size") or 0
        try:
            size_int = int(float(size))
        except (TypeError, ValueError):
            size_int = 0
        desc = (v.get("localizedDescription")
                or a.get("localizedDescription")
                or a.get("subtitle") or "")
        iso_date = (f"{date}T00:00:00+08:00"
                    if re.match(r"^\d{4}-\d{2}-\d{2}$", date) else "")
        out.append({
            "name": a.get("name", ""),
            "bundleIdentifier": f"{ymd_of(date)}.{host_of(url)}",
            "type": 0,
            "version": str(v.get("version") or a.get("version") or "1.0"),
            "versionDate": iso_date,
            "versionDescription": clean_desc(desc),
            "lock": "0",
            "downloadURL": url,
            "isLanZouCloud": "0",
            "iconURL": a.get("iconURL") or APP_ICON,
            "tintColor": "",
            "size": str(size_int),
        })

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    msg = "\n".join([
        "LEON🍎源 · Alan 格式验证源",
        f"📅 生成时间：{ts}",
        f"📦 应用总数：{len(out)}",
        "💡 字段格式与 LEON 主源一致",
    ])
    source = {
        "name": "Alan 格式验证源",
        "identifier": "cn.aggregate.alan.test",
        "subtitle": "LEON 源格式验证",
        "message": msg,
        "description": msg,
        "website": "https://github.com/weer2/trollstore-aggregate-source",
        "sourceicon": ICON,
        "iconURL": ICON,
        "sourceURL": SOURCE_URL,
        "payURL": "",
        "unlockURL": SOURCE_URL,
        "apps": out,
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(source, f, ensure_ascii=False, separators=(",", ":"))
    size = os.path.getsize(OUT_PATH)
    print(f"生成 {len(out)} 条 -> {OUT_PATH}")
    print(f"体积 {size} bytes ({size / 1024:.1f} KB)")
    print("样例:", json.dumps(out[0], ensure_ascii=False)[:400])


if __name__ == "__main__":
    main()
