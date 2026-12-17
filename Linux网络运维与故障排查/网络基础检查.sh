#!/usr/bin/env bash
# 只读采集 Linux 网络基础信息，不修改系统配置。
set -u

run_check() {
  local title="$1"
  shift
  printf '\n===== %s =====\n' "$title"
  if command -v "$1" >/dev/null 2>&1; then
    "$@" 2>&1 || echo "[提示] 命令执行失败，可能需要权限或当前环境不支持。"
  else
    echo "[提示] 未安装命令：$1"
  fi
}

echo "Linux 网络基础检查"
echo "主机：$(hostname 2>/dev/null || echo unknown)"
echo "时间：$(date '+%F %T %z' 2>/dev/null || echo unknown)"

run_check "网卡地址" ip -brief address
run_check "路由表" ip route
run_check "监听 TCP/UDP 端口" ss -lntup
run_check "TCP 连接状态统计" ss -s
run_check "DNS 配置" cat /etc/resolv.conf

if command -v getent >/dev/null 2>&1; then
  run_check "本机主机名解析" getent hosts "$(hostname)"
else
  echo "[提示] 未安装 getent，跳过主机名解析检查。"
fi

echo
echo "检查完成。以上输出可能包含内部 IP、主机名和端口信息，分享前请先脱敏。"
