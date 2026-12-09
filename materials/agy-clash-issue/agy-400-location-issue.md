# agy 报 400 "User location is not supported" 记录

## 问题

使用 `agy`（Antigravity CLI）时经常中途失败，整个 turn 中断、已生成内容丢弃：

```
FAILED_PRECONDITION (code 400): User location is not supported for the API use.
```

## 原理

Google 按请求的**出口 IP 地理位置**做地区白名单校验，不支持的地区直接返回 400，且属非可恢复错误，agy 不重试，直接结束。代理开了「自动优选/负载均衡」时，节点会在多次请求之间切换，一旦切到被判定为不支持地区的节点（共享、中转 IP 常被误判），就会报错中断 —— 所以表现为时好时坏。

## 解决

- 为 agy 固定一个**单一、地区受支持、IP 干净**的节点（优先原生云 IP），不要走自动切换的分组。
- 把 agy 相关域名单独走该固定节点（分流规则），其它流量仍可自动优选。
- 不要同时再设 `HTTPS_PROXY` 之类的环境代理，避免与系统代理/TUN 冲突。
- 节点质量会变化：换节点后用 `agy` 实测一轮，确认无 400 再长期使用。

## 落地配置（Clash Verge Rev / mihomo）

死钉单个节点太脆（节点挂了要手动切）。最终做法：**自建一个只含已验证节点的 `fallback` 组**，把 agy 域名分流进去——节点失败会自动顺位换，但永远只在白名单内换。

- 组 + 规则：[`clash-merge-agy.yaml`](./clash-merge-agy.yaml)，整段贴进 Verge「订阅 → 全局扩展配置(Merge)」
- `type: fallback` 按顺序取第一个健康节点，它挂了才切下一个（顺序即优先级）；`lazy: false` + `interval: 60` 让故障能被尽快发现
- 白名单只留**美国节点**（其它地区不进组，避免风控与延迟抖动），共 9 个；顺序即优先级，美国07 打头（常用且稳），其余按实测延迟排
- 规则要点：agy 实际只调 `daily-cloudcode-pa.googleapis.com`，而 `DOMAIN-SUFFIX,cloudcode-pa.googleapis.com` **匹配不到**它（`-` 在 label 边界上），必须单独写一条
- 健康检查测不出「地区被封」（都只是 204 探活），白名单只能人工维护

生效验证——mihomo 日志出现这行即命中：

```
[TCP] --> daily-cloudcode-pa.googleapis.com:443 match DomainSuffix(daily-cloudcode-pa.googleapis.com)
      using 🛡AGY[🇺🇸美国07-0.1倍 | 电信联通移动推荐]
```

节点巡检脚本：[`probe-agy-nodes.py`](./probe-agy-nodes.py)，逐节点跑真实 `agy -p`，输出 `ok / blocked / cn403`，结束自动还原选择；三者中只有 `blocked` 与 `cn403` 均为 0 才算干净可用。

- 实测记录（29 个美国节点）：[`probe-agy-nodes-result.json`](./probe-agy-nodes-result.json) — 9 个干净、14 个地区封锁（400/CN 403）、6 个连不通
- 白名单表格版：[`agy-location-choose.txt`](./agy-location-choose.txt)

坑：Verge 点「使用」后有时只重写运行配置 `clash-verge.yaml`、不重载核心，导致代理页看不到新组。可手动强制重载：

```bash
curl -X PUT 'http://127.0.0.1:9097/configs?force=true' \
  -H 'Content-Type: application/json' \
  -d '{"path":"C:\\Users\\<你>\\AppData\\Roaming\\io.github.clash-verge-rev.clash-verge-rev\\clash-verge.yaml"}'
```

模板里 `profiles/Merge.yaml` 才是源，改完在 Verge 点一次「使用」会重新生成运行配置；回滚用 `Merge.yaml.bak.*`。
