"""夸克网盘每日签到 - 零依赖版
  - 兼容 Liu8Can 的 COOKIE_QUARK 格式
  - 原生支持 GitHub Actions Job Summary（网页直接看报告）
  - 可选推送：Server酱 / PushPlus
  - 纯 urllib，零第三方依赖
"""
from __future__ import annotations

import json, os, re, ssl, sys, io, time, random
import urllib.parse, urllib.request, urllib.error
from urllib.parse import unquote, urlparse

# ===== 强制 UTF-8 =====
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from datetime import datetime, timezone, timedelta

# ===== API 常量 =====
INFO_URL  = "https://drive-m.quark.cn/1/clouddrive/capacity/growth/info"
SIGN_URL  = "https://drive-m.quark.cn/1/clouddrive/capacity/growth/sign"
REQUIRED  = ("kps", "sign", "vcode")
UA        = "Mozilla/5.0 (Linux; U; Android 9; zh-CN; Quark/7.14.2.872) AppleWebKit/537.36"
CTXP      = ssl._create_unverified_context()

# ===== 无 Fallback —— 三元组必须通过环境变量注入 =====
# 如果没有 COOKIE_QUARK，split_entries 会直接抛 ConfigError


# ============================================================
#  参数解析（兼容 Liu8Can 格式）
# ============================================================
def extract_params_from_url(url: str) -> dict:
    q = {}
    for part in urlparse(url).query.split("&"):
        if not part: continue
        k, _, v = part.partition("=")
        if k not in q: q[k] = unquote(v)
    return {name: q.get(name, "") for name in REQUIRED}

def parse_account(entry: str, idx: int) -> dict:
    acct = {}
    for field in entry.split(";"):
        field = field.strip()
        if not field or "=" not in field: continue
        k, v = field.split("=", 1)
        acct[k.strip()] = v.strip()
    if "url" in acct:
        for k, v in extract_params_from_url(acct["url"]).items():
            acct.setdefault(k, v)
    missing = [k for k in REQUIRED if not acct.get(k)]
    if missing:
        raise ValueError(f"账号{idx}缺少: {', '.join(missing)}")
    acct.setdefault("user", f"账号{idx}")
    return acct

def split_entries(raw: str | None) -> list:
    if not raw or not raw.strip():
        raise ValueError(
            "未配置 COOKIE_QUARK 环境变量\n"
            "  在 GitHub: Settings → Secrets → Actions 新增名为 COOKIE_QUARK 的 Secret\n"
            "  在本地: $env:COOKIE_QUARK = 'user=xxx; kps=xxx; sign=xxx; vcode=xxx'\n"
            "  格式: kps=XXX; sign=XXX; vcode=XXX  或  url=https://drive-m.quark.cn/...?... "
        )
    entries = [e.strip() for e in re.split(r"\r?\n|&&", raw) if e.strip()]
    if not entries:
        raise ValueError("COOKIE_QUARK 为空，至少需要配置一个账号")
    return [parse_account(e, i+1) for i, e in enumerate(entries)]


# ============================================================
#  Quark API 客户端（含重试）
# ============================================================
def fb(b) -> str:
    for u in ("B","KB","MB","GB","TB","PB"):
        if b < 1024: return f"{b:.2f} {u}"
        b /= 1024
    return f"{b:.2f} PB"

def call(method: str, url: str, params: dict, body: dict | None = None, retries: int = 3) -> dict:
    """返回 Quark API JSON；网络/超时失败时 code=-1 并标记 network_err=True"""
    qs = urllib.parse.urlencode(params)
    full = f"{url}?{qs}"
    data = json.dumps(body).encode("utf-8") if body else None
    headers = {"User-Agent": UA, "Content-Type": "application/json"}
    last_err = None
    for attempt in range(1, retries+1):
        try:
            req = urllib.request.Request(full, data=data, headers=headers, method=method)
            resp = urllib.request.urlopen(req, context=CTXP, timeout=20)
            return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            try: return json.loads(raw)
            except: last_err = f"HTTP {e.code}: {raw[:200]}"
        except Exception as e:
            last_err = str(e)
        if attempt < retries:
            time.sleep(2**(attempt-1) + random.uniform(0, 1))
    return {"code": -1, "message": last_err or "unknown error", "network_err": True}


# ============================================================
#  签到主流程
# ============================================================
def do_sign(acct: dict) -> dict:
    params = {"pr": "ucpro", "fr": "android", "kps": acct["kps"], "sign": acct["sign"], "vcode": acct["vcode"]}
    result = {"user": acct.get("user", "?"), "ok": False, "msg": "", "data": {}}

    # 1. 查状态
    info = call("GET", INFO_URL, params)
    if info.get("code") != 0:
        result["msg"] = f"查询失败 code={info.get('code')} msg={info.get('message')}"
        return result

    d = info.get("data", {})
    cs = d.get("cap_sign", {})
    result["data"] = {
        "total": d.get("total_capacity", 0),
        "progress": cs.get("sign_progress", 0),
        "target": cs.get("sign_target", 7),
        "already_signed": bool(cs.get("sign_daily")),
        "vip": bool(d.get("88VIP")),
        "accumulated": (d.get("cap_composition") or {}).get("sign_reward", 0),
    }

    if cs.get("sign_daily"):
        result["ok"] = True
        result["msg"] = f"今日已签到 +{fb(cs.get('sign_daily_reward',0))}，连签({cs.get('sign_progress')}/{cs.get('sign_target')})"
        return result

    # 2. 执行签到
    sign_res = call("POST", SIGN_URL, params, {"sign_cyclic": True}, retries=1)
    msg = sign_res.get("message", "")

    if sign_res.get("code") == 0:
        reward = sign_res.get("data", {}).get("sign_daily_reward", 0)
        # 二次确认（拿到最新进度）
        time.sleep(0.5)
        info2 = call("GET", INFO_URL, params)
        d2 = info2.get("data") or {}
        cs2 = d2.get("cap_sign", {})
        new_p = cs2.get("sign_progress", result["data"]["progress"] + 1)
        result["data"]["progress"] = new_p
        result["data"]["target"] = cs2.get("sign_target", result["data"]["target"])
        result["data"]["accumulated"] = (d2.get("cap_composition") or {}).get("sign_reward", result["data"]["accumulated"])
        if d2.get("total_capacity"):
            result["data"]["total"] = d2["total_capacity"]
        result["ok"] = True
        result["msg"] = f"签到成功 +{fb(reward)}，连签({new_p}/{result['data']['target']})"

    elif sign_res.get("network_err"):
        # POST 网络/超时失败 —— 复查 GET，防止"其实已经签上了"
        print("  [!] POST 网络异常，复查 GET 确认服务端状态 ...")
        time.sleep(1)
        info2 = call("GET", INFO_URL, params)
        cs2 = (info2.get("data") or {}).get("cap_sign", {})
        if cs2.get("sign_daily"):
            result["ok"] = True
            result["msg"] = f"POST 网络异常但复查确认已签到，连签({cs2.get('sign_progress')}/{cs2.get('sign_target')})"
        else:
            result["msg"] = f"POST 网络失败 + 复查未确认，等兜底定时补签 ({sign_res.get('message')})"

    elif "repeat" in msg or sign_res.get("code") in (400, 401):
        result["ok"] = True
        result["msg"] = f"服务端返回重复签到（今日已签）"

    else:
        result["msg"] = f"签到失败 code={sign_res.get('code')} msg={msg}"
    return result


# ============================================================
#  GitHub Actions Job Summary
# ============================================================
def write_summary(results: list, ok_count: int, fail_count: int) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return  # 不在 GitHub Actions 环境

    now = (datetime.now(timezone(timedelta(hours=8)))).strftime('%Y-%m-%d %H:%M:%S')
    lines = [
        f"# 夸克网盘签到报告",
        f"",
        f"**执行时间**: {now}  ",
        f"**结果**: ✅ 成功 {ok_count} / ❌ 失败 {fail_count} / 共 {len(results)} 个账号",
        f"",
        f"---",
        f"",
    ]

    for r in results:
        icon = "✅" if r["ok"] else "❌"
        d = r["data"]
        lines += [
            f"### {icon} {r['user']}",
            f"",
        ]
        if r["ok"] and d:
            lines += [
                f"- **状态**: {r['msg']}",
                f"- **总容量**: {fb(d['total'])}",
                f"- **累计签到容量**: {fb(d['accumulated'])}",
                f"- **连签进度**: {d['progress']}/{d['target']}",
                f"- **身份**: {'88VIP' if d['vip'] else '普通用户'}",
            ]
        else:
            lines += [f"- **错误**: {r['msg']}"]
        lines += [""]

    with open(summary_path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ============================================================
#  推送（可选）
# ============================================================
def push(msg: str) -> None:
    # Server酱（Turbo + SendKey）
    sckey = os.environ.get("SERVER_CHAN")
    if sckey:
        try:
            url = f"https://sctapi.ftqq.com/{sckey}.send"
            data = urllib.parse.urlencode({"title": "夸克签到", "desp": msg}, encoding="utf-8").encode("utf-8")
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
            urllib.request.urlopen(req, context=CTXP, timeout=10)
            print("[push] Server酱 发送成功")
        except Exception as e:
            print(f"[push] Server酱 失败: {e}")

    # PushPlus
    pp = os.environ.get("PUSHPLUS")
    if pp:
        try:
            url = "http://www.pushplus.plus/send"
            data = json.dumps({"token": pp, "title": "夸克签到", "content": msg}).encode()
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, context=CTXP, timeout=10)
            print("[push] PushPlus 发送成功")
        except Exception as e:
            print(f"[push] PushPlus 失败: {e}")


# ============================================================
#  控制台输出
# ============================================================
def print_console(results: list, ok: int, fail: int) -> str:
    now = (datetime.now(timezone(timedelta(hours=8)))).strftime('%Y-%m-%d %H:%M:%S')
    sep = "=" * 55
    parts = [f"\n{sep}", f" Quark Sign-In v2 - {now}", sep, f" 成功 {ok} / 失败 {fail} / 共 {len(results)} 个账号"]
    for r in results:
        icon = "+" if r["ok"] else "X"
        d = r["data"]
        parts += [f"", f" [{icon}] {r['user']}"]
        if r["ok"] and d:
            parts += [
                f"     {r['msg']}",
                f"     总容量: {fb(d['total'])}  连签: {d['progress']}/{d['target']}",
            ]
        else:
            parts += [f"     {r['msg']}"]
    parts += [sep, ""]
    text = "\n".join(parts)
    print(text)
    return text


# ============================================================
#  Main
# ============================================================
def main() -> int:
    # 解析账号（必须通过环境变量 COOKIE_QUARK 注入）
    raw = os.environ.get("COOKIE_QUARK")
    try:
        accounts = split_entries(raw)
    except ValueError as e:
        print(f"[FATAL] {e}")
        return 2

    print(f"[init] 检测到 {len(accounts)} 个账号")

    results = []
    for acct in accounts:
        try:
            results.append(do_sign(acct))
        except Exception as e:
            results.append({"user": acct.get("user","?"), "ok": False, "msg": f"异常: {type(e).__name__}: {e}", "data": {}})
        time.sleep(random.uniform(0.5, 1.5))  # 多账号随机间隔

    ok  = sum(1 for r in results if r["ok"])
    fail = len(results) - ok

    # 控制台
    text = print_console(results, ok, fail)

    # GitHub Summary
    write_summary(results, ok, fail)

    # 将夸克结果写入文件，供合并推送（由 WorkBuddy job 统一推送，避免重复推送）
    quark_summary = {
        "date": (datetime.now(timezone(timedelta(hours=8)))).strftime('%Y-%m-%d %H:%M:%S'),
        "ok_count": ok,
        "fail_count": fail,
        "total": len(results),
        "results": results,
    }
    with open("quark_result.json", "w", encoding="utf-8") as f:
        json.dump(quark_summary, f, ensure_ascii=False)

    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
