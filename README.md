# ⭐️ 夸克网盘 + WorkBuddy 自动签到

GitHub Actions 每日自动完成：

- **夸克网盘**：签到领空间奖励（09:00 主签，13:00 补签）
- **WorkBuddy**：每日签到 + 派猫猫旅行领积分（08:10）
- 两者结果**合并成一条微信推送**（配 `PUSH_ONLY_FAIL=1` 可只在失败时推送）
- 每月在 `heartbeat` 分支产生一次空提交保活，防止 GitHub 停用定时任务

零第三方依赖（纯 Python 标准库），结果同时显示在 Actions 的 **Job Summary** 页面。

---

## 🚀 3 步开始

### 第 1 步：Fork 并启用 Actions

Fork 本仓库 → 进入 **Actions** → 若提示工作流未启用，点 **I understand my workflows, go ahead and enable them**。

### 第 2 步：配置 Secrets

进入仓库 **Settings → Secrets and variables → Actions → New repository secret**，按需要添加：

| Secret 名 | 必填 | 说明 |
|-----------|------|------|
| `COOKIE_QUARK` | ✅ | 夸克签到参数（[获取方法](#-夸克签到参数获取)） |
| `WORKBUDDY_TOKEN` | ❌ | WorkBuddy 单账号 token（[获取方法](#-workbuddy-token-获取)） |
| `WORKBUDDY_ACCOUNTS` | ❌ | WorkBuddy 多账号 JSON 数组；与上面二选一，都填则优先多账号 |
| `SERVER_CHAN` | ❌ | [Server酱](https://sct.ftqq.com/) SendKey，推送到个人微信 |
| `PUSHPLUS` | ❌ | [PushPlus](http://www.pushplus.plus/) Token，推送到微信 |
| `WECHAT_WEBHOOK` | ❌ | 企业微信群机器人 Webhook 地址，推送到群 |
| `PUSH_ONLY_FAIL` | ❌ | 填 `1` = 仅签到失败时推送；不填或 `0` = 每次运行都推送。**推荐填 `1`**，避免 09:00 / 13:00 重复推送 |

> 推送渠道三选一即可，都配会同时推送；不配也能正常运行，只看 Job Summary。

### 第 3 步：手动测试

进入 **Actions → 每日自动签到（夸克 + WorkBuddy）→ Run workflow**，跑完后查看 **Job Summary** 和微信推送。

---

## 🦀 夸克签到参数获取

### 签到入口在哪

**夸克 App → 底部「网盘」→ 首页顶部「每日签到 / 领空间」轮播图（Banner）** → 进入成长签到页 → 点「立即签到 / 领取空间」。

该页面实际地址类似 `https://b.quark.cn/apps/EEV2eKN50/routes/qkspace2026?entry=banner`；**只有点签到/领取按钮**才会发出带凭证的请求，光打开页面是抓不到的。

### 抓包步骤（MuMu 模拟器 + ProxyPin）

新版夸克 App 在 Android 上证书校验严格，仅装「用户 CA」通常无法解密 HTTPS。**推荐 MuMu 模拟器 + Root + ProxyPin 系统证书**，无需 Root 自己的手机。

工具：[MuMu 模拟器](https://mumu.163.com/) · [ProxyPin](https://github.com/wanghongenpin/proxypin)

1. 安装并启动 MuMu，在设置中开启 **Root**。
2. 模拟器内安装 **夸克 App** 和 **ProxyPin**，并登录你的夸克账号。
3. ProxyPin 按提示安装 HTTPS 证书，并将 CA 装为 **Android 系统证书**（不是用户证书）——**这是最容易漏的关键点**。
4. 打开 ProxyPin 的 HTTPS 抓包开关，再打开夸克 App，按上面的「签到入口」点进签到页并**点一次签到/领取**。
5. 回 ProxyPin 搜索 `drive-m.quark.cn`，找到请求：
   ```text
   https://drive-m.quark.cn/1/clouddrive/capacity/growth/sign?...&kps=xxx&sign=xxx&vcode=xxx
   ```
   （新版也可能是 `/1/clouddrive/act/growth/reward?...`，两者都兼容；重点看 URL 里带 `kps`、`sign`、`vcode` 三个参数的那个请求）
6. **原样复制完整 Request URL**，不要改动其中的 `+`、`=`、`%xx`。脚本会自动从中解析 `kps`、`sign`、`vcode`，无需手动拆分。

### 关键点（出错先看这里）

| 现象 | 原因 / 处理 |
|------|-------------|
| 抓不到夸克请求、夸克提示网络异常、ProxyPin 报 SSL 错误 | CA 没装成**系统证书**，重装后重试；普通用户证书无效 |
| ProxyPin 里只有 `capacity/growth/info` 却没有 `sign` | 只打开了页面没点签到按钮，回 App 点一次「立即签到 / 领取」 |
| 复制 URL 后脚本报「缺少必要参数」 | URL 必须同时含 `kps`、`sign`、`vcode`；复制时漏字符或手动改过 `+`/`%xx` |
| 签到报 `code=31001` / `15000` | 参数过期（实测通常能维持十几小时至数天），按上面步骤重新抓并更新 Secret |
| 多账号 | 换行或 `&&` 分隔，每个账号各填一套完整参数 |

填入 `COOKIE_QUARK`（`user` 可自定义备注名）：

```text
user=我的夸克账号; url=https://drive-m.quark.cn/1/clouddrive/capacity/growth/sign?...&kps=xxx&sign=xxx&vcode=xxx;
```

旧版手填格式也兼容：

```text
user=我的夸克账号; kps=<你的kps>; sign=<你的sign>; vcode=<你的vcode>
```

多账号示例（换行或 `&&` 分隔）：

```text
user=账号一; url=https://drive-m.quark.cn/...;
user=账号二; url=https://drive-m.quark.cn/...;
```

> `kps`、`sign`、`vcode` 和完整 URL 都是账号凭证，只放 GitHub Secret，不要贴到代码、Issue 或截图里。

---

## 🤖 WorkBuddy Token 获取

### 获取入口与步骤

1. 在电脑浏览器打开并登录 [WorkBuddy Web 版](https://www.workbuddy.cn/)（或已登录客户端的内置页面）。
2. 按 **F12** 打开开发者工具 → 切到 **Network（网络）** 面板 → 刷新页面。
3. 筛选 `copilot.tencent.com`，点开任意一条请求 → 查看 **Request Headers（请求标头）**。
4. 找到 `Authorization: Bearer eyJ...`，**只复制 `Bearer ` 后面 `eyJ` 开头的整段字符串**（三段用 `.` 分隔的 JWT）。

### 关键点（出错先看这里）

| 现象 | 原因 / 处理 |
|------|-------------|
| 复制时带上了 `Bearer `、引号或换行 | 脚本会自动清洗，但建议只复制纯 token；不要截断末尾字符，JWT 必须是完整的 3 段 |
| 报 `401` / `token 未被接受` | token 已失效或被顶下线，重新登录 WorkBuddy 后按上面步骤重抓并更新 Secret |
| 不知道填不填 `uid` / `domain` | **都不用填**，脚本自动从 JWT 的 `sub` / `iss` 解析 |
| 提示「token 将在 X 天内到期」 | 脚本解析 JWT 的 `exp` 字段，剩余 ≤7 天会在 Job Summary 和推送中提醒，此时重抓即可 |
| 多账号其中一个失效 | 每个账号独立，401 只影响该账号，其余照常签到；重抓失效账号的 token 更新即可 |
| token 多久过期 | 由服务端 JWT `exp` 决定，无法自动刷新；过期后重新登录抓取即可，无需改代码 |

> token 是账号凭证，只填 GitHub Secrets，不要提交到代码、Issue 或公开截图。

**单账号**：填入 `WORKBUDDY_TOKEN`：
```text
eyJhbGciOiJSUzI1NiIs...
```

**多账号**（推荐）：填入 `WORKBUDDY_ACCOUNTS`，JSON 数组：

```json
[
  {"token": "eyJ...账号1", "uid": "可选", "domain": "www.workbuddy.cn", "location_id": 1},
  {"token": "eyJ...账号2", "uid": "可选", "domain": "www.workbuddy.cn", "location_id": 1}
]
```

| 字段 | 必填 | 说明 |
|------|------|------|
| `token` | ✅ | accessToken，eyJ 开头的 JWT |
| `uid` | ❌ | 不填自动从 JWT 的 `sub` 解析 |
| `domain` | ❌ | 不填从 `iss` 解析，兜底 `www.workbuddy.cn` |
| `location_id` | ❌ | 派猫地点 ID，默认 `1`，积分与地点无关 |

> 两者都填时优先 `WORKBUDDY_ACCOUNTS`；都不填则报 `no_token`。

---

## 📅 定时任务一览

| 时间（北京时间） | 任务 | 说明 |
|------------------|------|------|
| 每天 08:10 | WorkBuddy | 签到 + 派猫猫旅行，等待夸克 job 后合并推送 |
| 每天 09:00 | 夸克主签到 | 随机延迟 0–60 秒，避免整点拥堵 |
| 每天 13:00 | 夸克补签 | 主签到失败时的补签窗口，幂等不重复领奖 |
| 每月 1 日 17:00 | 分支保活 | 独立 workflow，在 `heartbeat` 分支产生空提交 |

> GitHub Actions 定时任务可能延迟几分钟到几十分钟，属平台正常调度。签到均幂等：今日已签 / 旅行中会自动跳过，重复运行不会重复领取。

**推送控制**：默认每次运行推一条汇总报告；配 `PUSH_ONLY_FAIL=1` 后，只有出现失败才推，09:00 成功则静默，13:00 补签成功也不推，避免一天两条。

---

## 📱 微信推送配置（可选）

| 渠道 | 配置项 | 获取方式 |
|------|--------|----------|
| 个人微信（Server酱） | `SERVER_CHAN` | 打开 [sct.ftqq.com](https://sct.ftqq.com/) 微信扫码登录，复制 SendKey（形如 `SCT...`） |
| 个人微信（PushPlus） | `PUSHPLUS` | 打开 [pushplus.plus](http://www.pushplus.plus/) 扫码登录，复制 Token |
| 企业微信群 | `WECHAT_WEBHOOK` | 群设置 → 群机器人 → 添加 → 复制 Webhook 地址 |

配置方法同上：**Settings → Secrets and variables → Actions → New repository secret**。

推送示例（夸克 + WorkBuddy 合并为一条）：

```text
📋 每日签到汇总报告

夸克网盘签到 — 2026-12-29 09:00:02
整体状态：✅ 全部成功
【xjzhjb666】 ✅ 签到成功 +20.00 MB，连签(1/7)
  总容量: 14.65 GB  累计签到容量: 4.65 GB  连签: 1/7

---

WorkBuddy 签到 — 2026-12-29 08:10:10
整体状态：ok
【账号 0】
✅ 签到成功 +100 积分（累计 400，连续 5 天）
🐾 派猫旅行：领取成功
```

推送失败只在 Job Summary 打印错误，不影响签到。

---

## 🧪 本地测试

```powershell
# 夸克
$env:COOKIE_QUARK = "user=测试; kps=XXX; sign=XXX; vcode=XXX"
python checkIn_Quark.py

# WorkBuddy
$env:WORKBUDDY_TOKEN = "eyJ..."
python workbuddy_points.py --mode all

# 单元测试
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m unittest discover -s tests -v
```

---

## 📁 项目结构

```text
.
├── checkIn_Quark.py                     # 夸克签到脚本
├── workbuddy_points.py                  # WorkBuddy 签到 + 派猫脚本
├── .github/workflows/
│   ├── daily_signin.yml                 # 夸克 + WorkBuddy 合并签到与推送
│   └── empty-commit-keepalive.yml       # 每月分支保活
├── tests/                               # 单元测试
├── LICENSE
└── README.md
```

---

## ⚠️ 安全与常见问题

- **所有 token / cookie 只填 GitHub Secrets**，不要提交到仓库、Issue 或公开截图；怀疑泄露立即重新抓取并更新 Secret。
- **提示「缺少必要参数」**：检查每个账号是否含 `kps`、`sign`、`vcode`，或完整 URL 是否带这三个参数。
- **提示「凭证失效 / 401」**：重新抓包获取参数或 token，更新对应 Secret 后重跑。
- **定时任务不准点**：GitHub 调度延迟属正常现象；09:00 失败还有 13:00 补签。
- **保活分支 `heartbeat`**：独立孤儿分支，每月一条空提交，不改动 `main`。

本项目仅供学习交流，请勿用于非法用途。基于 [Liu8Can/Quark_Auot_Check_In](https://github.com/Liu8Can/Quark_Auot_Check_In) 修改而来，采用 MIT License。

---

## 🔄 变更历史

| 版本 | 日期 | 说明 |
|------|------|------|
| v2.3 | 2026-12-29 | 合并夸克 + WorkBuddy 为单次推送；新增 `PUSH_ONLY_FAIL` 失败推送控制；修复连签进度与累计容量显示不一致、推送容量字节未格式化；精简 README 并补全详细抓包说明；清理仓库多余旧文件 |
| v2.2 | 2026-12-19 | 整合 WorkBuddy 签到 + 派猫猫旅行；`WORKBUDDY_ACCOUNTS.md` 内容合并进 README；保活工作流改为每月独立运行 |
| v2.1 | 2026-12-07 | 零依赖（纯 urllib）、GitHub Job Summary 网页报告、Server酱/PushPlus 推送、北京时间输出、POST 网络失败自动复查 |
| v2.0 | 2026-12-06 | 初始合并：保留原版核心逻辑，新增网页报告与推送通道 |
| v1   | —    | Liu8Can 原版（依赖 requests，UTC 输出，无网页报告，无推送） |
