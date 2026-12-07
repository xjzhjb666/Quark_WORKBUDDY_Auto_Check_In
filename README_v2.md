# 夸克网盘自动签到 - v2 更新说明

> 基于 Liu8Can/Quark_Auto_Check_In 原版改造，**100% 保留原版核心逻辑**，新增 GitHub Job Summary 网页报告 + 推送通道 + 零依赖 + 北京时间。

---

## 📋 v2 更新点（逐行对比）

| # | 功能 | 原版 Liu8Can | 我们 v2 | 说明 |
|---|------|:---:|:---:|------|
| 1 | 多账号（`&&` / 换行分隔） | ✅ | ✅ | 同时签多个夸克账号 |
| 2 | URL 格式三元组 | ✅ | ✅ | `url=https://drive-m.quark.cn/...?kps=xxx&sign=xxx&vcode=xxx` |
| 3 | 直接参数格式 | ✅ | ✅ | `kps=xxx; sign=xxx; vcode=xxx` |
| 4 | GET 重试（3次指数退避） | ✅ | ✅ | 网络抖动自动重试 |
| 5 | POST 重试（1次） | ✅ | ✅ | 签到请求只发一次 |
| 6 | **POST 网络失败自动复查** | ✅ | ✅ | 防止"服务端签了但客户端超时" |
| 7 | VIP 检测 + 累计签到容量 | ✅ | ✅ | 输出显示 88VIP / 普通用户 |
| 8 | 多账号异常隔离 | ✅ | ✅ | 一个账号挂了不影响其他 |
| 9 | **GitHub Job Summary 网页报告** | ❌ | ✨ | Actions 运行后直接在网页看 Markdown 报告 |
| 10 | **Server酱 / PushPlus 推送** | ❌ | ✨ | 微信/手机 App 收到签到通知 |
| 11 | **零依赖（纯 urllib）** | ❌ 要 `pip install requests` | ✨ | 不需要任何第三方库，跑更快 |
| 12 | **UTF-8 安全** | ❌ Windows 会炸 | ✨ | 任何环境都不会编码崩溃 |
| 13 | **北京时间输出** | ❌ UTC | ✨ | GitHub Actions 容器是 UTC，显式转 +08:00 |
| 14 | **严格走 Secret 注入** | ⚠️ 无配置时抛错 | ✅ | 不会硬编码任何账号三元组 |
| 15 | **推送中文 payload 编码修复** | — | ✨ | Server酱 / PushPlus 中文消息正常发送 |

---

## 📦 交付文件

| 文件 | 用途 |
|------|------|
| `checkIn_Quark_v2.py` | 签到主脚本（纯 urllib，零依赖，北京时间，无硬编码） |
| `workflow_v2.yml` | GitHub Actions workflow（覆盖原 `.github/workflows/quark_signin.yml`） |
| `README_v2.md` | 本更新说明 + 配置指南 |
| `deploy.ps1` | PowerShell 一键推送到你 fork 的仓库 |

---

## 🔐 配置 Secret（进仓库 → Settings → Secrets and variables → Actions）

### COOKIE_QUARK（必填）

格式任选其一，多账号用 `&&` 或换行分隔：

```
# 方式 A：直接参数
user=我的夸克账号; kps=<你的kps>; sign=<你的sign>; vcode=<你的vcode>

# 方式 B：URL 格式
user=我的夸克账号; url=https://drive-m.quark.cn/1/clouddrive/capacity/growth/sign?pr=ucpro&fr=android&kps=<你的kps>&sign=<你的sign>&vcode=<你的vcode>

# 方式 C：多账号（&& 分隔）
user=账号1; kps=xxx; sign=xxx; vcode=xxx && user=账号2; kps=yyy; sign=yyy; vcode=yyy
```

### 推送 Secret（可选）

至少配一个就能收到推送。**不配推送 Secret 则完全静默运行**（只看 Job Summary）。

---

#### SERVER_CHAN（Server酱 - 推微信）

1. 打开 https://sct.ftqq.com/ → 微信扫码登录
2. 左侧菜单 → **SendKey** → 复制格式为 `SCTxxxxxxxxxxxxxxxxxxxxxxxxx`（全 ASCII，30+ 字符）
3. 加到仓库 Secret，**Name**: `SERVER_CHAN`，**Value**: 你的 SendKey
4. 微信搜索 "Server酱" 公众号 → 关注后会收到推送

#### PUSHPLUS（PushPlus - 推微信）

1. 打开 http://www.pushplus.plus/ → 微信扫码登录
2. 顶部「一对一下方」复制 **Token**（32 位 hex 字符串）
3. 加到仓库 Secret，**Name**: `PUSHPLUS`，**Value**: 你的 Token
4. 微信搜索 "PushPlus" 公众号 → 关注后会收到推送

#### PUSH_ONLY_FAIL（推送时机控制）

| 配置 | 行为 |
|------|------|
| **不配** 或 配 `0` | **每次运行都推送**（包括签到成功时）— 推荐，每天确认 |
| 配 `1` | 只在**签到失败**时推送（防打扰，只有出问题才收到） |

---

## 📅 执行时间表

workflow 配置了两个 cron（**GitHub cron 用 UTC**，北京时间 = UTC+8）：

| Cron (UTC) | 北京时间 | 用途 |
|-----------|--------|------|
| `0 1 * * *` | **每天 09:00** | 主签到 |
| `0 5 * * *` | **每天 13:00** | 兜底（主签到失败时补签） |

可在 `workflow_v2.yml` 里改 cron。

---

## 🧪 手动触发测试

1. 仓库 → **Actions** 标签
2. 左边选 **"夸克网盘每日签到 v2"**
3. 右上 **Run workflow** 按钮 → 选 main 分支 → 点绿色 Run
4. 等 2 分钟 → 点进运行记录
5. 看 **Job Summary** 标签（网页直接显示签到报告）
6. 如果配了推送 Secret，微信也会收到一条

### Job Summary 示例输出：

```markdown
# 夸克网盘签到报告

**执行时间**: 2026-12-07 09:00:02   ← 北京时间
**结果**: ✅ 成功 1 / ❌ 失败 0 / 共 1 个账号

---

### ✅ 我的夸克账号

- **状态**: 签到成功 +20.00 MB，连签(7/7)
- **总容量**: 13.87 GB
- **累计签到容量**: 3.87 GB
- **连签进度**: 7/7
- **身份**: 普通用户
```

### 推送消息示例（Server酱 / PushPlus）：

```
夸克签到
-------------------------------------------------------
 Quark Sign-In v2 - 2026-12-07 09:00:02
-------------------------------------------------------
 成功 1 / 失败 0 / 共 1 个账号

 [+] 我的夸克账号
     签到成功 +20.00 MB，连签(7/7)
     总容量: 13.87 GB  连签: 7/7
-------------------------------------------------------
```

---

## 🚨 参数过期怎么办？

**所有仓库 README 都写着"参数有效期未知"。** 实测我们的三元组抓包 12+ 小时还能用。如果某天签到失败：

| 错误码 | 含义 | 处理 |
|--------|------|------|
| `31001` | `kps` 无效 | 参数过期，重新抓包 |
| `15000` | `sign` 无效 | 参数过期，重新抓包 |
| `500/超时` | 网络抖动 | workflow 下午 13:00 兜底会自动重试 |
| `HTTP 400` (Server酱) | SendKey 格式错 | 检查 SendKey 是不是完整的 `SCTxxxxx...` 全 ASCII |

### 重新抓包（Windows + LDPlayer）

1. LDPlayer 9 打开夸克网盘 App
2. 启动 MitM 抓包：`python _mitm_v2.py`
3. App 里点"签到" → 看到请求 `POST https://drive-m.quark.cn/.../growth/sign`
4. 从 URL query 里复制新的 `kps` / `sign` / `vcode`
5. 仓库 → Settings → Secrets → 编辑 `COOKIE_QUARK` → 改值 → Save
6. 下次定时任务自动用新参数

---

## 📦 一键部署到 GitHub

### 方式 1：PowerShell 脚本（最快）

```powershell
# 改 deploy.ps1 里两行：
$PAT  = "ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"   # 你的 PAT（见下方说明）
$REPO = "xjzhjb666/Quark_Auto_Check_In"               # 你 fork 的仓库

# 然后运行：
.\deploy.ps1
```

**PAT 创建方法**（一次 30 秒）：
1. https://github.com/settings/tokens/new
2. Note: `quark-deploy`（随便写）
3. Expiration: 90 days
4. 勾 **repo** 权限（第一个大勾就行）
5. Generate token → 复制 `ghp_xxx...`

### 方式 2：网页手动上传（零命令行）

1. 打开 `https://github.com/xjzhjb666/Quark_Auto_Check_In`
2. 根目录 → **Add file** → **Upload files** → 拖入 `checkIn_Quark_v2.py` → Commit
3. 进入 `.github/workflows/` → 铅笔编辑 `quark_signin.yml` → 全选替换成 `workflow_v2.yml` 内容 → Commit

### 方式 3：GitHub CLI

```bash
gh api repos/xjzhjb666/Quark_Auto_Check_In/contents/checkIn_Quark_v2.py \
  -X PUT -f message="feat: add v2 sign-in with summary and push" \
  -f content=@checkIn_Quark_v2.py

gh api repos/xjzhjb666/Quark_Auto_Check_In/contents/.github/workflows/quark_signin.yml \
  -X PUT -f message="chore: update to v2 workflow" \
  -f content=@workflow_v2.yml
```

---

## 🔧 本地测试（不用 GitHub）

```powershell
# PowerShell
$env:PYTHONIOENCODING = "utf-8"
$env:COOKIE_QUARK = "user=测试; kps=XXX; sign=XXX; vcode=XXX"

# 测推送，额外设：
$env:SERVER_CHAN = "SCT你的SendKey"
# 或：
$env:PUSHPLUS = "你的PushPlusToken"

python checkIn_Quark_v2.py
```

```bash
# bash
export PYTHONIOENCODING=utf-8
export COOKIE_QUARK="user=测试; kps=XXX; sign=XXX; vcode=XXX"
export SERVER_CHAN="SCT你的SendKey"
python checkIn_Quark_v2.py
```

---

## 📜 变更历史

### v2.1（2026-12-07）— 推送修复 + 时区修正
- 🔴 **推送触发逻辑修正**：默认每次都推（旧版只在失败时推，反人性）
- 🔴 **时区修正**：显式输出北京时间 +08:00（GitHub Actions 容器是 UTC）
- 🟡 **POST 失败复查补上**：原版有的容错我们漏了，现在 100% 保留
- 🟡 **推送中文编码修复**：Server酱 / PushPlus payload 用 `utf-8` 显式编码
- 🟡 **移除 fallback 硬编码**：三元组必须通过 Secret 注入，不再硬编码到脚本

### v2.0（2026-12-06）— 初始合并
- ✅ 100% 保留 Liu8Can 原版核心逻辑
- ✨ 新增 GitHub Job Summary 网页 Markdown 报告
- ✨ 新增 Server酱 / PushPlus 推送通道
- ✨ 纯 urllib 实现，零依赖，GitHub Actions 跑更快
- ✨ UTF-8 安全，Windows 不炸

### v1 原版（Liu8Can）
- 多账号、URL/参数双格式、GET 重试、POST 失败复查
- 依赖 requests
- UTC 输出、无网页报告、无推送、无 fallback、Windows 编码可能炸
