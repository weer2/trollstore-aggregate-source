# 🍎 多网盘聚合巨魔动态源系统

自动采集 11 个 iOS IPA 网盘 → 智能去重（宅哥 zgios 优先）→ 生成巨魔增强版可直接订阅的动态软件源。
所有 IPA 直链指向各网盘官方 AList 下载接口，带来源/大小/更新日期/应用描述。

## 系统能力

| 能力 | 说明 |
|---|---|
| 多站采集 | 并发递归扫描 11 个 AList 站的 IPA 目录 |
| 免密码直采 | **所有采集目录经 AList 公开 API 空密码可读**，前端 PWD 仅为网站 UI 门禁，无需每日密码侦测 |
| 智能去重 | 按 bundle id / 文件名指纹去重；重复软件以宅哥 zgios 为准 |
| 分类过滤 | **剔除游戏 / 美化 / 越狱 / 电脑 / 安卓 / 证书类应用及插件**，源体积控制在 1MB 内 |
| 元数据增强 | 每条含来源、大小(MB)、更新日期、功能描述 |
| 日期排序 | **最新更新的软件排在最前** |
| 变更检测 | 每日对比快照，记录新增/移除/更新 |
| 动态源 | 输出标准 AltStore/SideStore JSON，巨魔增强版直接订阅 |
| 状态站 | Web 页展示统计、搜索应用、更新历史 |

## 数据源（11 站）

| 优先级 | Key | 站点 | 地址 | 采集路径 |
|---|---|---|---|---|
| 1 | zgios | 宅哥技术网盘（**去重基准**） | gfm.zgios.cn | /ipa分享 |
| 2 | aifeng | 爱锋助手 | alist.aifengzhushou.cn | /iOS应用 等 |
| 3 | yeziku | 叶子库 | pan.yeziku.cn | /IPA分享 等 |
| 4 | lewsky | 乐玩 iOS | ios.lewsky.top | /iOS资源 等 |
| 5 | qlam | 清烟资源库 | pan.qlam.cc | /苹果应用 等 |
| 6 | iossq | IOS神器 | pan.iossq.top | /苹果 |
| 7 | iosi | IOSI 网盘 | pan.iosi.vip | /砸壳 /自签 /巨魔 |
| 8 | nyxz | NYXZ 分享 | share.nyxz166.com | /IOS-Games /IOS-TrollStore |

> 已删除（不再抓取）：`iosqh` 情海网盘、`jiejingfan` 晴天网盘、`w56` 小胡爱折腾（存储损坏）。

> **为什么不需要密码？** 实测 11 站的 `/api/fs/list` 传空密码均返回 `code:200`，所有采集目录（含宅哥 / 清烟 / 叶子库等原"带密码"站的 IPA 目录）都是 AList 公开可读的。网站前端的 `const PWD` / `let password` 只是 UI 门禁，不保护 API。仅真正的 VIP 目录（如 `pan.iosi.vip/VIP`）返回 403，但不在采集范围内。密码抓取模块保留为可选（`--fetch-passwords`），默认关闭。
>

## 目录结构

```
trollstore-source-builder/
├── core/
│   ├── config.py            # 数据源与全局配置（可用 config/*.json 覆盖）
│   ├── models.py            # 统一 AppRecord 模型 / 指纹 / AltStore 转换
│   ├── password_fetcher.py  # 站点密码侦测（可选，默认关闭）
│   ├── scraper.py           # AList 并发递归采集（带时限保护）
│   ├── merger.py            # 去重（宅哥优先）+ 日期排序 + 变更检测
│   ├── filter.py            # 分类过滤（游戏/美化/越狱/电脑/安卓/证书/插件）
│   ├── enricher.py          # 应用描述词典与增强
│   └── generator.py         # 动态源生成
├── config/
│   ├── sites.json           # 站点配置（路径/优先级/深度）
│   └── settings.json        # 全局参数（超时/并发/排序开关）
├── data/
│   ├── passwords.json       # 当前密码（每日刷新）
│   ├── snapshot.json        # 上一轮快照（变更检测用）
│   ├── history.json         # 更新历史
│   └── custom_descriptions.json  # 自定义应用描述（可选）
├── output/
│   ├── source.json          # ★ 巨魔订阅的动态源（压缩）
│   └── source_pretty.json   # 美化版（便于查看）
├── web/app.py               # Flask 状态站
├── scripts/daily_update.py  # 每日更新主入口
├── .github/workflows/
│   └── daily-update.yml     # GitHub Actions 每日定时
├── Dockerfile
└── requirements.txt
```

## 本地运行

```bash
cd trollstore-source-builder
pip install -r requirements.txt          # 仅 Web 站需要 Flask
python scripts/daily_update.py           # 完整流程（默认免密码直采）
python scripts/daily_update.py --fetch-passwords  # 可选：强制跑一遍密码侦测
python web/app.py                        # 启动状态站 http://localhost:8080
```

产出：`output/source.json` 即动态源文件。

## 订阅地址

巨魔增强版 → 软件源 → + 从链接添加 → 粘贴（源名 **LEON🍎源**）：

`https://raw.githubusercontent.com/weer2/trollstore-aggregate-source/refs/heads/main/output/leon.json`

> 使用 `leon.json` 而不是旧的 `source.json`：增强版按 URL 缓存包列表（`.ipasource_pkg_cache`），
> 同时把 ETag/Last-Modified 存在源列表里。换文件名等于换缓存键，能彻底绕开旧 304 缓存导致的空白页／旧游戏残留。
> 若设备仍显示旧内容，先在「设置 → 清理 TrollStore 缓存」，删除旧源后用上面这条重新添加。

## 免费部署方案

### 方案 A：GitHub Actions + GitHub Pages（★ 最推荐，完全免费）

GitHub 提供免费的 Actions 运行时（每月 2000 分钟）和 Pages 静态托管，本系统零改造即可用。

步骤：
1. 在 GitHub 新建一个**公开仓库**（如 `my-troll-source`），把本项目所有文件传上去。
2. 进入仓库 **Settings → Pages**，Source 选 `Deploy from a branch`，分支选 `main`、目录选 `/ (root)`，保存。
3. 确认 `.github/workflows/daily-update.yml` 已存在（本项目自带）。
4. 进入 **Actions** 标签，找到「每日更新巨魔聚合源」，点 **Run workflow** 手动跑一次验证。
5. 跑完后 `output/source.json` 会被自动提交；订阅地址可直接用 raw 链接（见上节），无需等待 Pages。

工作流说明：
- `cron: '0 18 * * *'` = UTC 18:00 = 北京时间次日 02:00 运行。
- 每次运行流程：公开 API 免密码直采 → 多站采集 → 去重排序 → 变更检测 → 生成源 → 自动 git commit。
- 想改运行时间，编辑 workflow 里的 `cron`（注意用 UTC，北京时间减 8 小时）。

> 提示：GitHub Pages 直接托管整个仓库，所以订阅路径带 `/output/` 前缀。
> 如果想让路径更短（`.../source.json`），把 `output/source.json` 复制一份到仓库根目录即可，
> 或在 workflow 的提交步骤加一行 `cp output/source.json ./source.json && git add source.json`。

### 方案 B：Cloudflare Workers + Cron（免费额度大，动态生成）

适合想动态生成、不依赖 git commit 的场景。Cloudflare 免费版每天 10 万请求、Cron 定时免费。
需要把 Python 逻辑改写为 JS/TS（Workers 跑不了 Python），或用 Cloudflare Container（付费）。
**若坚持 Python，用方案 A 或 C 更省事。**

### 方案 C：Render / Fly.io 免费容器（跑完整 Python + Web 状态站）

- Render 免费 Web Service 可直接跑 `Dockerfile`，但免费实例闲置会休眠，定时任务可能漏跑。
- 更稳的做法：Render 跑 Web 状态站 + 用 GitHub Actions 负责定时采集（A+C 组合）。

## 配置与扩展

- **增删数据源**：编辑 `config/sites.json` 的 `sources` 数组：
  - `priority`：去重优先级，数字越小越优先（宅哥=1）。
  - `paths`：要扫描的 AList 目录，`max_depth`：递归深度。
  - `password_key`：对应 `data/passwords.json` 里的 `site` 字段。
- **密码机制**：`core/password_fetcher.py` 里每个站一个 `fetch_xxx()` 函数。新增站点照着加即可。
- **描述词典**：编辑 `data/custom_descriptions.json`（格式 `{"规范化应用名": "描述"}`）覆盖内置词典。
- **排序开关**：`config/settings.json` 的 `sort_by_date`（true=按更新日降序）。
- **应用上限**：`max_apps`（默认 3000），防止源过大导致巨魔解析失败。

## 常见问题

- **某站采集为 0**：检查该站是否触发 WAF（418/502）或路径变更；情海站对部分 IP 有限制，云端 Actions 可正常采。
- **单站很慢**：`site_timeout` 限制单站总时长（默认 75 秒），`max_depth` 控制递归深度。
- **源太大巨魔打不开**：调低 `max_apps`，或减小部分站的 `paths`。
- **下载链接失效**：AList 直链随网盘文件变动，每日采集会自动更新。


## 下载直链说明

- **签名站自动补签**：部分 AList 站（如乐玩 lewsky）的 `/d/` 直链需要签名，否则返回 51 字节的 `{"code":401,"message":"expire missing"}`。采集器会调用 `/api/fs/get` 获取形如 `xxx=:0` 的永久签名并拼到直链，保证下载到真实 IPA。
- **故障站剔除**：晴天网盘 jiejingfan、情海网盘 iosqh 按用户要求删除，小胡 5-6.vip 的 AList 存储配置损坏（`storage not found`），均已从配置中禁用。
- **来源标注**：网盘 KEY 一律用域名主品牌简称（gfm.zgios.cn→`zgios`、pan.qlam.cc→`qlam`，其余 `aifeng`/`yeziku`/`lewsky`/`iossq`/`iosi`/`nyxz` 同理）；应用描述以 `<KEY>·<日期>` 开头，多源以 ` | ` 并列。
- **游戏过滤**：游戏、美化、越狱、电脑、安卓、证书类应用及插件全部剔除；文件名含 `_全功能.ipa` 的条目一律按游戏剔除；源文件控制在 1MB 内。另有 **53 个游戏关键词硬表**（49 词 + 勇士/僵尸/之战/神域），对**应用名称和应用描述**任一命中即剔除；文件名命中即在**采集阶段**不入采集名单，全局生效。
- **停用源**：`jiejingfan`（晴天网盘）与 `iosqh`（情海网盘）已按用户要求删除，不再抓取；重建时仅来自这两源的条目整条剔除，多源条目去掉其来源标记。当前启用 8 源：zgios / aifeng / yeziku / lewsky / qlam / iossq / iosi / nyxz。
- **常用软件描述**：微信、抖音、QQ、支付宝、淘宝、快手、小红书、YouTube、Telegram、番茄畅听/小说、千阅、酷狗、酷我、美图秀秀、扫描全能王、YouTube Music、汽水音乐、TrollInstallerX、Alook 等常见软件的 `versionDescription` 留空（通用介绍无意义）；其他软件保留简短介绍。
- **字段格式**：输出 12 字段 `name` / `bundleIdentifier` / `type` / `version` / `versionDate` / `versionDescription` / `lock` / `downloadURL` / `isLanZouCloud` / `iconURL` / `tintColor` / `size`。`bundleIdentifier` = `<yyyymmdd>.<下载域名>`，多源只取实际下载那家；`size` 用字符串。重建脚本兼容历代格式。


## 图标与来源标注

- 软件源图标：`assets/logo.png`（紫粉渐变随机配色 + 8 个聚合节点），顶层 `iconURL` 指向该文件的 raw 地址，巨魔增强版列表中直接显示。
- 应用图标：`core/icon_enricher.py` 从参考源 `ipa.312752.cn/appstore` 的 564 条图标映射表匹配（精确核心名 + 相似度 ≥0.86 的模糊匹配防错配），不足部分由 iTunes Search API 低频补抓（命中即写入 `data/icon_meta_cache.json`，永久缓存、重复运行零请求；iTunes 出口 IP 被 403 限流时自动熔断）。匹配不到则统一填兜底图 `https://pics0.baidu.com/feed/30adcbef76094b3603bfdf536dcc7bd68d109d6b.png`。
- 应用来源只体现在 `bundleIdentifier` 的下载域名上（如 `ios.lewsky.top`），副标题、公告不出现中文网盘名。**格式**：`<yyyymmdd>.<实际下载链接域名>`，例如 `20261122.ios.lewsky.top`；命中多个网盘源时只显示下载链接所属那家。`versionDescription` 只留软件介绍（如 `悬浮按钮可以开启功能…`）。常用软件与无介绍的软件描述留空，绝不生成「XX —— 来自 YY 的 iOS 应用」占位文案。
- 软件介绍来源：内置词典 → 参考源 `versionDescription` 短句 → iTunes `description` 截取首句（≤46 字），均无则留空。
- 游戏目录硬过滤：`/ipa分享/游戏ipa` 及其全部子目录（5/4/3/游/游1/游2 等）在**采集阶段整棵剪枝**，并在 `filter.py` 再次兜底；不再依赖文件名关键词。
- 源文件约 900KB（8 源、1773 应用、53 词硬过滤 + 常用软件去介绍 + 12 字段 + 兜底图标），低于 1MB。


## 巨魔增强版字段兼容说明

App 对象输出 12 字段，`lock` / `versionDate` / `tintColor` / `isLanZouCloud` 均已按用户要求恢复；`size` 用字符串。

| 字段 | 说明 |
|---|---|
| `name` | 应用名（去 `.ipa` 后缀） |
| `bundleIdentifier` | `<yyyymmdd>.<实际下载域名>`，例 `20261122.ios.lewsky.top`；多源只取下载那家 |
| `type` | `0`（IPA 条目） |
| `version` | 版本号（从文件名解析） |
| `versionDate` | 最新网盘日期，ISO 格式 |
| `versionDescription` | 只有软件介绍（常用软件留空） |
| `lock` | `"0"`（无需解锁码） |
| `downloadURL` | AList 签名永久直链 |
| `isLanZouCloud` | `"0"`（非蓝奏云分享页） |
| `iconURL` | 应用图标；无图标填兜底图 pics0.baidu.com |
| `tintColor` | `""` |
| `size` | 字节数字符串 |

已移除字段：`identifier`、`developerName`、`description`、`localizedDescription`、`versions[]`。顶层另含 `payURL` / `unlockURL`。历代 `bundleIdentifier` 格式（`<源Key>·<日期>`、`com.leon.<源Key>.<日期>`）重建时会自动转成新格式。

### Alan 格式验证源

`output/alan_test.json` 由 `scripts/build_alan_test.py` 从 `data/alan_source_raw.json` 转换而来，998 条，字段与主源完全一致，用于客户端显示验证。订阅地址：`https://raw.githubusercontent.com/weer2/trollstore-aggregate-source/refs/heads/main/output/alan_test.json`

**去重规则**：指纹 = 软件标识 + 版本号，同名同版本只保留一个、同名不同版本各自保留；重复项按源顺序 `zgios → lewsky → iosi → qlam → 其余` 择优保留。**排序规则**：按该软件在全部网盘中的最新更新日期降序，最新的排最前。

`TSIPASource` 读取顶层 `sourceicon`/`iconURL` 作为源图标，`apps`（或 `packages`）作为应用数组——两者都已写入。

情海网盘（wp.iosqh.top）曾做两处修复（`list_dir` 自动翻页 + 指定三目录深递归），但该站已按用户要求删除，不再抓取。
