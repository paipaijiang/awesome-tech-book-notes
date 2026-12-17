#!/usr/bin/env bash
# 只读查看监听端口和 TCP 连接状态，不修改网络配置。

set -u

if ! command -v ss >/dev/null 2>&1; then
  echo "ERROR：未找到 ss 命令。请确认已安装 iproute2 工具包。" >&2
  exit 2
fi

echo "========== 采集时间 =========="
date '+%Y-%m-%d %H:%M:%S %z' 2>/dev/null || true

echo
echo "========== TCP 监听端口 =========="
ss -lnt 2>&1 || true

echo
echo "========== TCP 状态统计 =========="
# ss -H 输出不含表头；第一列通常是连接状态。
if ss -H -tan 2>/dev/null | awk '
  NF > 0 { count[$1]++ }
  END {
    if (length(count) == 0) {
      print "当前没有读取到 TCP 连接。"
    } else {
      for (state in count) print state, count[state]
    }
  }
'; then
  :
else
  echo "[提示] TCP 状态统计失败，可能是系统工具版本或权限问题。"
fi

echo
echo "========== TCP 连接明细（前 50 行） =========="
ss -tan 2>&1 | head -n 51

echo
echo "说明：连接数量和状态需要结合业务流量、监听端口及时间趋势判断，不要仅凭单次快照认定故障。"
