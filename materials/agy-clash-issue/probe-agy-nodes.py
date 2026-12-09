# -*- coding: utf-8 -*-
"""逐节点验证 agy 是否被 Google 地区封锁。

用法：
  1. 确保 Clash 外部控制开启（默认 http://127.0.0.1:9097，Verge：设置 → 外部控制）
  2. python probe-agy-nodes.py
  3. 脚本会临时切换「🚀节点选择」，逐个节点跑一次真实 `agy -p`，
     结束后自动还原原来的选择，并把结果写入 probe-agy-nodes-result.json

输出字段：ok=agy 正常返回 / blocked=出现 400 地区封锁次数 / cn403=出现 CN 403 次数
判定：blocked 与 cn403 均为 0 才算「干净可用」。
"""
import glob
import json
import os
import subprocess
import time

import requests

API = "http://127.0.0.1:9097"
SEL = "\U0001F680\u8282\u70b9\u9009\u62e9"      # 🚀节点选择
GROUP = "\U0001F1FA\U0001F1F8\u7F8E\u56FD\u8282\u70b9"  # 🇺🇸美国节点（要展开探测的组）
HERE = os.path.dirname(os.path.abspath(__file__))
WD = os.path.join(HERE, "_agyprobe")
OUT = os.path.join(HERE, "probe-agy-nodes-result.json")
PROMPT = "reply with exactly: PONG"


def proxies():
    return requests.get(API + "/proxies", timeout=8).json()["proxies"]


def select(name):
    return requests.put(API + "/proxies/" + requests.utils.quote(SEL, safe=""),
                        json={"name": name}, timeout=8).status_code


def main():
    os.makedirs(WD, exist_ok=True)
    p = proxies()
    orig = p[SEL]["now"]
    cands = list(p[GROUP]["all"])
    print("nodes to probe:", len(cands), flush=True)

    results = {}
    try:
        for node in cands:
            logf = os.path.join(WD, "probe_node.log")
            for f in glob.glob(logf + "*"):
                os.remove(f)
            select(node)
            time.sleep(1.5)
            t0 = time.time()
            try:
                r = subprocess.run(["agy", "-p", PROMPT, "--log-file", logf],
                                   cwd=WD, capture_output=True, text=True, timeout=150,
                                   encoding="utf-8", errors="replace")
                out = (r.stdout or "").strip()
            except subprocess.TimeoutExpired:
                out = "<timeout>"
            txt = ""
            for f in [logf] + glob.glob(logf + "*"):
                if os.path.exists(f):
                    txt += open(f, encoding="utf-8", errors="replace").read()
            blocked = txt.count("User location is not supported")
            cn = txt.count("Detected location: CN")
            ok = "PONG" in out
            results[node] = {"ok": ok, "blocked": blocked, "cn403": cn,
                             "secs": round(time.time() - t0, 1), "out": out[:80]}
            print("%-46s ok=%-5s blocked=%-3d cn403=%-3d %.1fs"
                  % (node, ok, blocked, cn, time.time() - t0), flush=True)
    finally:
        select(orig)
        print("restored ->", proxies()[SEL]["now"])
        json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        clean = [k for k, v in results.items() if v["ok"] and not v["blocked"] and not v["cn403"]]
        print("\nclean (%d):" % len(clean))
        for k in clean:
            print("  " + k)


if __name__ == "__main__":
    main()
