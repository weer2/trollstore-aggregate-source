#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 GitHub Git Data API 提交本地改动（git 走代理 502 时的兜底通道）。

不依赖本地 git 对象与远端 sha 的对应关系：分别取本地 HEAD 的 tree（git ls-tree）
与远端分支的 tree（GitHub API recursive），按 blob sha 对比，只上传差异文件，
再构造新 tree / commit 并更新分支 ref。
"""
from __future__ import annotations

import base64
import json
import os
import ssl
import subprocess
import sys
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "weer2/trollstore-aggregate-source"
BRANCH = "main"


def load_token() -> str:
    """从环境变量或 git 凭据管理器读取 token，避免硬编码触发 Secret Scanning。"""
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    try:
        out = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            capture_output=True, text=True, check=True,
        ).stdout
        for line in out.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1].strip()
    except Exception:
        pass
    raise RuntimeError("未找到 GitHub token：请设置 GH_TOKEN 或配置 git credential")


TOKEN = load_token()
CTX = ssl._create_unverified_context()
HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/vnd.github+json",
    "Authorization": "Bearer " + TOKEN,
    "Content-Type": "application/json",
}


def api(path: str, method: str = "GET", payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        "https://api.github.com/repos/" + REPO + path,
        data=data, headers=HEADERS, method=method,
    )
    with urllib.request.urlopen(req, context=CTX, timeout=90) as r:
        return json.loads(r.read().decode("utf-8"))


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=BASE, capture_output=True, text=True, check=True
    ).stdout.strip()


def local_tree() -> dict[str, str]:
    """本地 HEAD 的 path -> blob sha（git blob sha1 与 GitHub 一致）。"""
    out = git("ls-tree", "-r", "HEAD")
    result = {}
    for line in out.splitlines():
        meta, path = line.split("\t", 1)
        _, typ, sha = meta.split()
        if typ == "blob":
            result[path] = sha
    return result


def remote_tree(tree_sha: str) -> dict[str, str]:
    d = api("/git/trees/" + tree_sha + "?recursive=1")
    return {
        item["path"]: item["sha"]
        for item in d.get("tree", [])
        if item.get("type") == "blob"
    }


def main() -> int:
    remote = api("/git/ref/heads/" + BRANCH)
    remote_sha = remote["object"]["sha"]
    base_commit = api("/git/commits/" + remote_sha)
    base_tree_sha = base_commit["tree"]["sha"]

    local = local_tree()
    remote_files = remote_tree(base_tree_sha)

    # 差异：本地新增或 blob sha 变化的文件
    changed = sorted(p for p, sha in local.items() if remote_files.get(p) != sha)
    # 远端存在但本地已不存在的文件 -> 删除
    deleted = sorted(p for p in remote_files if p not in local)

    if not changed and not deleted:
        print("无改动")
        return 0
    print("远端 HEAD", remote_sha[:10], "| 变更", len(changed), "删除", len(deleted))

    tree = []
    for path in changed:
        full = os.path.join(BASE, path)
        if not os.path.isfile(full):
            continue
        with open(full, "rb") as f:
            content = f.read()
        blob = api("/git/blobs", "POST", {
            "content": base64.b64encode(content).decode("ascii"),
            "encoding": "base64",
        })
        tree.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        print("  blob", path, blob["sha"][:8])
    for path in deleted:
        tree.append({"path": path, "mode": "100644", "type": "blob", "sha": None})
        print("  delete", path)

    new_tree = api("/git/trees", "POST", {"base_tree": base_tree_sha, "tree": tree})
    message = git("log", "-1", "--pretty=%B")
    new_commit = api("/git/commits", "POST", {
        "message": message,
        "tree": new_tree["sha"],
        "parents": [remote_sha],
    })
    api("/git/refs/heads/" + BRANCH, "PATCH", {
        "sha": new_commit["sha"], "force": False,
    })
    print("已提交", new_commit["sha"][:10], "->", BRANCH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
