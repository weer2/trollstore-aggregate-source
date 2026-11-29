#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一数据模型
定义跨所有数据源的标准化 App 记录，以及变更检测结果。
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional

# 没有图标的应用统一使用这张兜底图
DEFAULT_APP_ICON = "https://pics0.baidu.com/feed/30adcbef76094b3603bfdf536dcc7bd68d109d6b.png"


def fingerprint(name: str, bundle_id: str = "", version: str = "") -> str:
    """去重指纹 = 软件标识 + 版本号：同名同版本只留一个，同名不同版本各自保留。

    早期实现用 bundle id 或「去版本号的名称」做键，会把同一软件的多个版本
    误合并。用户要求「相同软件相同版本号只保留一个」，因此版本号必须入键。
    软件标识优先真实 bundle id，否则用规范化名。
    """
    ver = (version or "").strip().lower()
    ident = ("bid:" + bundle_id.strip().lower()) if bundle_id else (
        "name:" + hashlib.md5(normalize_app_name(name).encode("utf-8")).hexdigest()
    )
    return f"{ident}@{ver}"


def normalize_app_name(name: str) -> str:
    """规范化应用名：去版本号/符号/空格，用于名称去重与匹配。"""
    s = name or ""
    s = re.sub(r"\.ipa$", "", s, flags=re.I)
    s = re.sub(r"[_\-]?v?\d+(\.\d+){0,4}.*$", "", s)   # 去版本号及之后
    s = re.sub(r"[@#].*$", "", s)                       # 去 @bundleid / 注释
    s = re.sub(r"[（(].*?[)）]", "", s)                  # 去括号内容
    s = re.sub(r"[\s\u200b\u200e\u200f]+", "", s)       # 去空白和零宽字符
    s = s.lower()
    return s


@dataclass
class AppRecord:
    """标准化 IPA 应用记录"""
    name: str                       # 显示名（保留中文）
    download_url: str               # 真实 IPA 直链
    size: int = 0                   # 字节
    source_key: str = ""            # 来源标识
    source_name: str = ""           # 来源显示名
    source_priority: int = 99       # 去重优先级
    modified: str = ""              # 更新日期（ISO）
    created: str = ""               # 创建日期
    bundle_id: str = ""             # bundleIdentifier（若有）
    version: str = ""               # 版本号（从文件名推断）
    description: str = ""           # 应用描述
    icon_url: str = ""              # 图标
    min_os: str = "14.0"            # 最低系统
    raw_path: str = ""              # 网盘原始路径
    all_sources: List[str] = field(default_factory=list)  # 去重合并后命中的全部网盘源 Key
    source_dates: Dict[str, str] = field(default_factory=dict)  # 源Key -> 该网盘更新日期(YYYY.MM.DD)
    fp: str = ""                    # 去重指纹

    def __post_init__(self):
        # 顺序关键：version / bundle_id 必须先于指纹计算，指纹需含版本号
        if not self.version:
            self.version = extract_version(self.name)
        if not self.bundle_id:
            self.bundle_id = extract_bundle_id(self.name)
        if not self.fp:
            self.fp = fingerprint(self.name, self.bundle_id, self.version)

    @staticmethod
    def _folder_from_url(url: str) -> str:
        """从下载 URL 反解网盘文件夹路径（不含文件名/域名）。"""
        from urllib.parse import urlparse, unquote
        try:
            path = unquote(urlparse(url).path)
        except Exception:
            return ""
        segs = [s for s in path.split("/") if s]
        # 去掉前导 'd'
        if segs and segs[0] == "d":
            segs = segs[1:]
        # 最后一段是文件名
        if segs:
            segs = segs[:-1]
        return "/".join(segs)

    @staticmethod
    def _source_host(url: str) -> str:
        """从下载直链提取网盘域名，如 lm.zgios.top / gfm.zgios.cn。"""
        from urllib.parse import urlparse
        try:
            host = urlparse(url or "").netloc
            if not host:
                m = re.match(r"https?://([^/?#]+)", url or "", re.I)
                host = m.group(1) if m else ""
            host = host.split("@")[-1].split(":")[0].strip()
            return host or "aggregate"
        except Exception:
            return "aggregate"

    # 伪描述模板：无真实介绍时不再生成这类占位文案
    _FAKE_DESC = re.compile(
        r"来自\s*\w+\s*的\s*iOS\s*应用|——\s*[\d.]+\s*iOS\s*应用|iOS\s*应用。",
        re.I,
    )

    # 常用软件：介绍是常识，描述只保留来源 Key + 日期，不写软件介绍。
    # 用规范化名匹配（去版本号/括号/@id 后），覆盖多开/Pro/管替等变体。
    _COMMON_APPS = (
        "微信", "wechat", "抖音", "tiktok", "qq", "支付宝", "alipay",
        "淘宝", "京东", "拼多多", "百度", "高德地图", "腾讯视频", "爱奇艺",
        "优酷", "哔哩哔哩", "bilibili", "网易云音乐", "qq音乐", "微博",
        "小红书", "快手", "美团", "饿了么", "滴滴出行", "12306", "知乎",
        "豆瓣", "闲鱼", "钉钉", "企业微信", "wps", "腾讯会议", "飞书",
        "夸克", "uc浏览器", "youtube", "telegram", "instagram", "facebook",
        "whatsapp", "twitter", "netflix", "spotify", "gmail", "chrome",
        "safari", "百度网盘", "阿里云盘", "迅雷",
        # 用户追加：阅读/音乐/工具类常见软件
        "番茄畅听", "番茄小说", "千阅", "酷狗", "酷我", "美图秀秀",
        "扫描全能王", "youtubemusic", "汽水音乐", "trollinstallerx", "alook",
    )

    @classmethod
    def _is_common_app(cls, name: str) -> bool:
        core = normalize_app_name(name)
        return bool(core) and any(c in core for c in cls._COMMON_APPS)

    @staticmethod
    def _fmt_date(value: str) -> str:
        """把 ISO 日期转成 YYYY.MM.DD；无效返回空串。"""
        m = re.search(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", value or "")
        return f"{m.group(1)}.{int(m.group(2)):02d}.{int(m.group(3)):02d}" if m else ""

    @classmethod
    def build_source_tag(cls, sources: List[str],
                         source_dates: Optional[Dict[str, str]] = None) -> str:
        """源标签写入 bundleIdentifier：<源Key>·<日期> | <源Key>·<日期>。

        无日期的来源只写 Key；多源按 | 并列。例：qlam·2026.11.28 | zgios·2026.11.26
        """
        keys = list(dict.fromkeys([s.strip() for s in (sources or []) if s and s.strip()]))
        if not keys:
            keys = ["aggregate"]
        dates = source_dates or {}
        parts = []
        for k in keys:
            d = cls._fmt_date(dates.get(k, ""))
            parts.append(f"{k}·{d}" if d else k)
        return " | ".join(parts)

    @staticmethod
    def host_from_url(url: str) -> str:
        """从下载直链提取域名：https://ios.lewsky.top/d/x.ipa -> ios.lewsky.top"""
        from urllib.parse import urlparse
        try:
            host = urlparse(url or "").netloc
        except Exception:
            host = ""
        return host.split("@")[-1].split(":")[0].strip().lower() or "aggregate"

    @classmethod
    def build_bundle_id(cls, sources: List[str],
                        source_dates: Optional[Dict[str, str]] = None,
                        download_url: str = "") -> str:
        """bundleIdentifier = <更新日期 yyyymmdd>.<下载链接域名>。

        例：20261122.ios.lewsky.top。命中多个网盘源时只取实际 downloadURL
        所属那家的域名与日期，不再并列多个源。
        """
        host = cls.host_from_url(download_url)
        dates = source_dates or {}
        date_val = ""
        for k in (sources or []):
            if k and k.lower() in host:
                date_val = cls._fmt_date(dates.get(k, ""))
                break
        if not date_val:
            fmt = [cls._fmt_date(v) for v in dates.values()]
            fmt = [x for x in fmt if x]
            if fmt:
                date_val = max(fmt)
        ymd = date_val.replace(".", "") if date_val else "19700101"
        return f"{ymd}.{host}"

    @classmethod
    def latest_iso_date(cls, source_dates: Optional[Dict[str, str]] = None) -> str:
        """把全部网盘日期里最新的一条转成 versionDate 所需的 ISO 格式。"""
        fmt = [cls._fmt_date(v) for v in (source_dates or {}).values()]
        fmt = [x for x in fmt if x]
        if not fmt:
            return ""
        y, m, d = max(fmt).split(".")
        return f"{y}-{m}-{d}T00:00:00+08:00"

    # 旧格式描述前缀：<key>·<date> | <key>·<date> / 介绍
    _OLD_TAG_SEG = re.compile(r"^[A-Za-z][\w.-]*(?:[·•]\s*\d{4}[-/.]\d{1,2}[-/.]\d{1,2})?$")

    @classmethod
    def build_intro(cls, intro: str) -> str:
        """versionDescription 只保留软件介绍，源 Key/日期已移至 bundleIdentifier。"""
        body = re.sub(r"^来源：\s*[^\n]+\n?", "", intro or "").strip()
        body = re.sub(r"\s*·\s*另见于.*$", "", body).strip()
        # 兼容旧格式残留：前缀是 <key>·<date> | ... 时剥掉，只留 / 后的介绍
        if " / " in body:
            head, _, tail = body.partition(" / ")
            segs = [s.strip() for s in head.split("|") if s.strip()]
            if segs and all(cls._OLD_TAG_SEG.match(s) for s in segs):
                body = tail.strip()
        if cls._FAKE_DESC.search(body):
            body = ""
        return body

    def to_altstore_app(self, settings) -> Dict[str, Any]:
        """转换为巨魔增强版 IPA 源 App 对象。

        字段：name / bundleIdentifier / type / version / versionDate /
        versionDescription / lock / downloadURL / isLanZouCloud / iconURL /
        tintColor / size。按用户要求恢复 lock / versionDate / tintColor /
        isLanZouCloud。

        bundleIdentifier = <更新日期 yyyymmdd>.<实际下载链接域名>，
        多源时只显示下载链接所属网盘。versionDescription 只保留软件介绍。
        """
        srcs = list(dict.fromkeys(
            self.all_sources or ([self.source_key] if self.source_key else [])
        ))
        bid = self.build_bundle_id(srcs, self.source_dates, self.download_url)
        # versionDescription 只留软件介绍；常用软件介绍留空
        intro = "" if self._is_common_app(self.name) else self.description
        desc = self.build_intro(intro)

        return {
            "name": re.sub(r"\.ipa$", "", self.name, flags=re.I),
            "bundleIdentifier": bid,
            "type": 0,
            "version": self.version or "1.0",
            "versionDate": self.latest_iso_date(self.source_dates),
            "versionDescription": desc,
            "lock": "0",
            "downloadURL": self.download_url,
            "isLanZouCloud": "0",
            "iconURL": self.icon_url or DEFAULT_APP_ICON,
            "tintColor": "",
            "size": str(int(self.size or 0)),
        }


def extract_version(name: str) -> str:
    """从文件名提取版本号，如 微信_8.0.78.ipa -> 8.0.78"""
    m = re.search(r"[_ ]v?(\d+(?:\.\d+){1,4})", name or "", re.I)
    if m:
        return m.group(1)
    m = re.search(r"v?(\d+(?:\.\d+){1,4})", name or "")
    return m.group(1) if m else "1.0"


def extract_bundle_id(name: str) -> str:
    """从文件名提取 @com.xxx 形式的 bundle id"""
    m = re.search(r"@([a-zA-Z][\w.]+)", name or "")
    return m.group(1) if m else ""


@dataclass
class ChangeSet:
    """每日变更检测结果"""
    added: List[AppRecord] = field(default_factory=list)
    removed: List[AppRecord] = field(default_factory=list)
    updated: List[AppRecord] = field(default_factory=list)
    timestamp: str = ""

    def summary(self) -> str:
        return (f"新增 {len(self.added)} / 移除 {len(self.removed)} / 更新 {len(self.updated)}")
