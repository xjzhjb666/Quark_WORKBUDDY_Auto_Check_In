# ⭐️ 夸克网盘 + WorkBuddy 自动签到

通过 GitHub Actions 自动完成夸克网盘每日签到（领空间奖励）和 WorkBuddy 每日签到 + 派猫猫旅行（领积分），支持单账号和多账号，零第三方依赖，直接在 GitHub Actions 上运行。

---

## 📋 项目结构

```
.
├── checkIn_Quark.py            # 夸克网盘签到脚本（纯 urllib，零依赖）
├── workbuddy_points.py         # WorkBuddy 签到 + 派猫脚本（纯 urllib，零依赖）
├── .github/workflows/
│   ├── daily_signin.yml            # 夸克 + WorkBuddy 每日签到（合并工作流）
│   └── empty-commit-keepalive.yml  # 每月分支保活（防止 GitHub 停用定时任务）
├── tests/                      # 单元测试
├── LICENSE
└── README.md                   # 本文件
```

---

## 🚀 快速开始

### 1. Fork 仓库并启用 Actions

Fork 后进入 **Actions** 页面，如果 GitHub 提示工作流未启用，点击 **I understand my workflows, go ahead and enable them**。

### 2. 配置 GitHub Secrets

进入 Fork 仓库的 **Settings → Secrets and variables → Actions → New repository secret**：

| Secret 名 | 必填 | 说明 |
|-----------|------|------|
| `COOKIE_QUARK` | ✅ | 夸克签到参数（见下方） |
| `WORKBUDDY_TOKEN` | ❌ | WorkBuddy accessToken（eyJ... JWT，单账号） |
| `WORKBUDDY_ACCOUNTS` | ❌ | WorkBuddy 多账号 JSON 数组（与上面二选一，都填则优先多账号） |
| `SERVER_CHAN` | ❌ | Server酱 SendKey（推微信） |
| `PUSHPLUS` | ❌ | PushPlus Token（推微信） |
| `PUSH_ONLY_FAIL` | ❌ | 推送时机控制：不配或 `0` = 每次运行都推送；配 `1` = 只有签到失败时才推送（避免 09:00 和 13:00 两次推送） |

不配置任何推送 Secret 也可正常运行，只看 GitHub **Job Summary** 报告。

---

## 🦀 夸克网盘签到（checkIn_Quark.py）

### 获取签到参数（详细抓包教程）

> **新版夸克 App 抓包说明**
>
> 近期版本的夸克 App 在部分 Android 环境下对 HTTPS 证书校验较严格。仅安装普通「用户 CA 证书」时，可能无法正常解密夸克的 HTTPS 请求。实体手机通常需要 Root 后将抓包 CA 安装为**系统证书**，配置相对麻烦。
>
> 因此目前更推荐使用 **MuMu 模拟器 + Root + ProxyPin 系统证书**完成抓包，不需要 Root 自己的实体手机。

#### 推荐方案：MuMu 模拟器 + ProxyPin

- [MuMu 模拟器官网](https://mumu.163.com/)
- [ProxyPin 官方 GitHub](https://github.com/wanghongenpin/proxypin)

操作步骤：

1. 安装并启动 **MuMu 模拟器**。
2. 在 MuMu 设置中开启 **Root 权限**。
3. 在模拟器中安装 **夸克 App** 和 **ProxyPin**。
4. 打开 ProxyPin，按照提示安装 HTTPS 抓包证书。
5. 将 ProxyPin 的 CA 证书安装为 Android **系统证书**，而不仅是普通用户证书。
6. 启动 ProxyPin 的 HTTPS 抓包，然后打开夸克 App。
7. 进入夸克网盘的**签到 / 领空间**页面。
8. 回到 ProxyPin，搜索请求域名：

```text
drive-m.quark.cn
```

重点找到类似下面的请求：

```text
https://drive-m.quark.cn/1/clouddrive/act/growth/reward?...
```

（旧版 App 可能是 `https://drive-m.quark.cn/1/clouddrive/capacity/growth/sign?...&kps=xxx&sign=xxx&vcode=xxx`，两种都兼容。）

9. 复制该请求的**完整 Request URL**。

新版 URL 通常会包含较多参数，例如 `device_model`、`mt`、`ut`、`ds`、`xs`、`kps`、`sign`、`vcode` 等。本项目会从完整 URL 中自动解析签到所需的核心参数 `kps`、`sign`、`vcode`，因此**不需要手动拆解新版 URL**。

> **请原样复制完整 URL。** 不要手动修改其中的 `+`、`=`、`%xx` 等字符。新版参数中可能包含字面量 `+`，当前版本已经兼容这种格式。

#### 配置格式

推荐直接填完整抓包 URL（多账号用 `&&` 或换行分隔）：

```text
user=我的夸克账号; url=https://drive-m.quark.cn/1/clouddrive/act/growth/reward?...;
```

旧格式仍然兼容，也可以手动拆出三个参数：

```text
user=我的夸克账号; kps=<你的kps>; sign=<你的sign>; vcode=<你的vcode>
```

将上述内容粘贴到 GitHub Secret `COOKIE_QUARK`。多账号示例（换行或 `&&` 分隔）：

```text
user=账号一; url=https://drive-m.quark.cn/...;
user=账号二; url=https://drive-m.quark.cn/...;
```

#### 如果抓不到夸克请求

如果出现：ProxyPin 能抓到其他 App 但看不到夸克请求、打开夸克后网络异常、ProxyPin 显示 SSL / TLS / Certificate 错误、安装普通用户证书后仍无法解密 HTTPS 请求——优先检查 ProxyPin CA 是否已安装为**系统证书**。如果实体手机没有 Root，建议直接使用上面的 **MuMu + Root + ProxyPin** 方案。

> `kps`、`sign`、`vcode` 以及完整抓包 URL 都属于敏感账号凭证。不要提交到代码、Issue 或公开截图中，只应保存到自己仓库的 GitHub Actions Secret `COOKIE_QUARK`。如果怀疑凭证已经泄露，请重新获取参数并及时更新 Secret。

### 工作流说明

- **主签到**：每天北京时间 09:00 执行（GitHub cron `0 1 * * *` UTC）
- **兜底**：每天北京时间 13:00 执行（GitHub cron `0 5 * * *` UTC），仅在主签到失败时自动补签
- **Job Summary**：运行完成后，在 Actions 运行记录的 **Job Summary** 标签可直接查看 Markdown 报告
- **推送**：配置 `SERVER_CHAN` 或 `PUSHPLUS` 后，微信会收到签到通知；`PUSH_ONLY_FAIL=1` 时仅失败推送

### 本地测试

```powershell
$env:COOKIE_QUARK = "user=测试; kps=XXX; sign=XXX; vcode=XXX"
python checkIn_Quark.py
```

---

## 🤖 WorkBuddy 签到（workbuddy_points.py）

### 获取 accessToken

在已登录 WorkBuddy 客户端（或 Web 版）的浏览器 F12 网络面板，找到请求 `https://copilot.tencent.com/...`，从 `Authorization: Bearer eyJ...` 头部复制 `accessToken`。

### 配置（单账号 + 多账号）

配置在 GitHub 仓库的 **Settings → Secrets and variables → Actions** 中。

**方式 A：单账号（继续兼容）**

| Secret 名 | 必填 | 说明 |
|-----------|------|------|
| `WORKBUDDY_TOKEN` | ✅ | 你的 accessToken，形如 `eyJ...` 的 JWT 字符串 |

**方式 B：多账号（推荐）**

| Secret 名 | 必填 | 说明 |
|-----------|------|------|
| `WORKBUDDY_ACCOUNTS` | ✅ | JSON 数组字符串，每个元素一个账号 |

**多账号示例：**

```json
[
  {
    "token": "eyJhbGciOiJSUzI1NiIs...账号1的accessToken",
    "uid": "7542d9be-c63c-4a2b-bfc0-0b04748b8a55",
    "domain": "www.workbuddy.cn",
    "location_id": 1
  },
  {
    "token": "eyJhbGciOiJSUzI1NiIs...账号2的accessToken",
    "uid": "另一个uid",
    "domain": "www.workbuddy.cn",
    "location_id": 1
  }
]
```

**字段说明：**

| 字段 | 必填 | 说明 |
|------|------|------|
| `token` | ✅ 是 | accessToken，eyJ 开头的 JWT，从已登录 WorkBuddy 客户端的 F12 网络面板获取 |
| `uid` | ❌ 否 | 用户 UID，不填会从 token JWT 的 `sub` 字段自动解析 |
| `domain` | ❌ 否 | X-Domain，不填会从 token 的 `iss` 解析，再兜底 `www.workbuddy.cn` |
| `location_id` | ❌ 否 | 派猫猫旅行的地点 ID，默认 `1`，积分由系统随机，与地点无关 |

**优先级规则：**

1. 若 `WORKBUDDY_ACCOUNTS` 非空且解析成功 → 使用**多账号模式**，逐个账号签到 + 派猫。
2. 若 `WORKBUDDY_ACCOUNTS` 为空或解析失败 → 回退到 `WORKBUDDY_TOKEN`，**单账号模式**。
3. 两者都为空 → 报错 `no_token`，签到失败。

**注意事项：**

- **不要把真实 token 提交到代码仓库**，只填在 GitHub Secrets 里。
- 每个账号的 token 独立过期，过期后该账号会返回 `401`，其他账号不受影响，继续正常签到。
- **Token 提前过期提醒**：脚本会解析 token 的过期时间。当 `token_days_left <= 7` 时，签到结果会带 `warning` 提示，并在 GitHub Job Summary 与微信推送中显示“token 还剩 X 天”，提前告知你更新。
- 微信推送会按账号分段展示，每个账号一段，一眼看出哪个号成功、哪个号 token 失效。
- 脚本不依赖本机 WorkBuddy 客户端，也不读取任何本地文件，全部凭证在运行时通过环境变量注入。

### 工作流说明

**夸克网盘签到**（在 `daily_signin.yml` 的 `quark` 任务中）：
- **主签到**：每天北京时间 09:00（GitHub cron `0 1 * * *` UTC）
- **兜底**：每天北京时间 13:00（GitHub cron `0 5 * * *` UTC），仅在主签到失败时自动补签
- **Job Summary**：运行完成后，在 Actions 运行记录的 **Job Summary** 标签可直接查看 Markdown 报告
- **推送**：配置 `SERVER_CHAN` 或 `PUSHPLUS` 后，微信会收到签到通知；`PUSH_ONLY_FAIL=1` 时仅失败推送

**WorkBuddy 签到 + 派猫**（在 `daily_signin.yml` 的 `workbuddy` 任务中）：
- **执行时间**：每天北京时间 08:10（GitHub cron `10 0 * * *` UTC）
- **操作**：签到 + 派猫猫旅行（自动先领已到家奖励，再派空闲猫出去）
- **幂等安全**：今日已签 / 今日已派 / 旅行中 均自动跳过，不重复操作
- **推送**：配置 `SERVER_CHAN` 或 `WECHAT_WEBHOOK` 后，微信/企业微信会收到结果

**每月分支保活**（`empty-commit-keepalive.yml`）：
- 每月 1 日 UTC 09:00（北京时间 17:00）在独立 `heartbeat` 分支生成一次空提交，防止 GitHub 长期无活动自动停用定时任务，不污染 `main` 历史。

### 本地测试

```powershell
$env:WORKBUDDY_TOKEN = "eyJ..."
python workbuddy_points.py --mode all
```

多账号：

```powershell
$env:WORKBUDDY_ACCOUNTS = '[{"token":"eyJ...","uid":"xxx","domain":"www.workbuddy.cn"},{"token":"eyJ...2","uid":"yyy"}]'
python workbuddy_points.py
```

### 微信推送配置（可选）

签到结果除了写入 GitHub Job Summary，还可以推送到微信或企业微信群。二选一即可，都配了会同时推送。

**方案 1：Server酱（推送到个人微信）**

1. 打开 https://sct.ftqq.com/ 登录，获取你的 **SendKey**
2. GitHub 仓库 **Settings → Secrets and variables → Actions** 新增 Secret：
   | Secret 名 | 值 |
   |-----------|-----|
   | `WECHAT_SENDKEY` | Server酱的 SendKey（如 `SCT12345xxtxxx`） |

**方案 2：企业微信群机器人（推送到企业微信群）**

1. 在企业微信群内添加“群机器人”，复制 Webhook 地址（形如 `https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx`）
2. GitHub 仓库 **Settings → Secrets and variables → Actions** 新增 Secret：
   | Secret 名 | 值 |
   |-----------|-----|
   | `WECHAT_WEBHOOK` | 企业微信群机器人 Webhook 地址 |

**推送内容示例：**

```
WorkBuddy 每日签到 — 2026-11-24 08:10:10
整体状态：partial

【账号 0】
✅ 签到成功 +100 积分（累计 400，连续 5 天）
🐾 派猫旅行：领取成功

【账号 1】
❌ 签到失败：WORKBUDDY_TOKEN 已失效（401）
ℹ️ 派猫旅行：traveling
```

**注意：**

- 未配置 `WECHAT_SENDKEY` 和 `WECHAT_WEBHOOK` 时，跳过推送，不影响签到本身。
- 推送失败（如 SendKey 错误）只在 Job Summary 中打印错误，不会导致工作流失败。

## 🧪 运行测试

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m unittest discover -s tests -v
```

---

## ⚠️ 注意事项

- 夸克 `kps`、`sign`、`vcode` 以及 WorkBuddy `accessToken` 都属于敏感账号凭证，**不要提交到代码、Issue 或公开截图中**，只保存在 GitHub Secrets。
- 接口和参数可能随官方更新而变化；出现集中失效时请重新抓取并更新 Secret。
- GitHub Actions 定时任务可能延迟数分钟到数十分钟，属平台调度机制正常现象。
- 本项目仅供学习交流，请勿用于非法用途。

---

## 🔄 变更历史

| 版本 | 日期 | 说明 |
|------|------|------|
| v2.1 | 2026-12-07 | 零依赖（纯 urllib）、GitHub Job Summary 网页报告、Server酱/PushPlus 推送、北京时间输出、POST 网络失败自动复查 |
| v2.0 | 2026-12-06 | 初始合并：100% 保留原版核心逻辑，新增网页报告与推送通道 |
| v1   | —    | Liu8Can 原版（依赖 requests，UTC 输出，无网页报告，无推送） |
