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
    def build_description(cls, sources: List[str], intro: str = "",
                          source_dates: Optional[Dict[str, str]] = None) -> str:
        """描述格式：<源Key>·<日期> | <源Key>·<日期> / <软件介绍>。

        - 有真实介绍：gfm·2026.11.28 | lewsky·2026.11.27 / 微信——腾讯出品…
        - 无真实介绍：qlam·2026.11.29（仅列来源与日期）
        无日期的来源只写 Key；绝不生成「XX 来自 YY 的 iOS 应用」占位文案。
        """
        keys = list(dict.fromkeys([s.strip() for s in (sources or []) if s and s.strip()]))
        if not keys:
            keys = ["aggregate"]
        dates = source_dates or {}
        parts = []
        for k in keys:
            d = cls._fmt_date(dates.get(k, ""))
            parts.append(f"{k}·{d}" if d else k)
        prefix = " | ".join(parts)
        body = re.sub(r"^来源：\s*[^\n]+\n?", "", intro or "").strip()
        body = re.sub(r"\s*·\s*另见于.*$", "", body).strip()
        if cls._FAKE_DESC.search(body):
            body = ""
        return f"{prefix} / {body}" if body else prefix

    def to_altstore_app(self, settings) -> Dict[str, Any]:
        """转换为巨魔增强版 IPA 源 App 对象（最小化 7 字段）。

        输出字段（按用户要求精简）：
            name / bundleIdentifier / versionDescription / version /
            downloadURL / iconURL / size
        已移除：identifier / developerName / description / versionDate /
            lock / type / isLanZouCloud / localizedDescription / tintColor /
            versions[]。
        来源信息不丢：源 Key 与日期已合并进 versionDescription 前缀。
        标识符用 bundleIdentifier（setBundleIdentifier: 选择器确认客户端读取）。
        size 保持数值，供客户端按 NSNumber 展示大小。
        """
        srcs = list(dict.fromkeys(
            self.all_sources or ([self.source_key] if self.source_key else [])
        ))
        # 常用软件（微信/抖音等）只列来源 Key 与日期，不写软件介绍
        intro = "" if self._is_common_app(self.name) else self.description
        desc = self.build_description(srcs, intro, self.source_dates)

        # bundle id：优先真实 id，否则用规范化名的 ASCII 部分；全中文名用指纹哈希兜底
        if self.bundle_id:
            bid = self.bundle_id
        else:
            ascii_part = re.sub(r"[^a-z0-9]", "", normalize_app_name(self.name))[:32]
            suffix = ascii_part if len(ascii_part) >= 4 else hashlib.md5(self.name.encode("utf-8")).hexdigest()[:12]
            bid = f"cn.aggregate.{suffix}"

        return {
            "name": re.sub(r"\.ipa$", "", self.name, flags=re.I),
            "bundleIdentifier": bid,
            "versionDescription": desc,
            "version": self.version or "1.0",
            "downloadURL": self.download_url,
            "iconURL": self.icon_url,
            "size": int(self.size or 0),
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
