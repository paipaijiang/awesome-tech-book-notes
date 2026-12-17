#!/usr/bin/env bash
# Linux 主机性能基础快照。只读采集，不修改系统状态。

set -u

section() {
  printf '\n========== %s ==========\n' "$1"
}

run_if_available() {
  local cmd="$1"
  shift
  if command -v "$cmd" >/dev/null 2>&1; then
    "$cmd" "$@" 2>&1 || echo "[提示] $cmd 执行失败或权限不足。"
  else
    echo "[跳过] 未找到命令：$cmd"
  fi
}

section "采集时间与主机"
date '+%Y-%m-%d %H:%M:%S %z' 2>/dev/null || true
hostname 2>/dev/null || true
uname -a 2>/dev/null || true

section "系统运行时间与负载"
run_if_available uptime

section "CPU 信息"
if [[ -r /proc/loadavg ]]; then
  printf 'Load Average: '
  cat /proc/loadavg
fi
if [[ -r /proc/stat ]]; then
  echo "CPU 累计计数（需间隔采样才能计算利用率）："
  head -n 1 /proc/stat
fi
run_if_available vmstat 1 2

section "内存与 Swap"
run_if_available free -h

section "磁盘容量与 inode"
run_if_available df -hP
run_if_available df -iP

section "CPU 占用较高的进程（快照）"
run_if_available ps -eo pid,ppid,user,stat,pcpu,pmem,rss,comm --sort=-pcpu

section "内存占用较高的进程（快照）"
run_if_available ps -eo pid,ppid,user,stat,pcpu,pmem,rss,comm --sort=-pmem

section "磁盘 IO 工具"
if command -v iostat >/dev/null 2>&1; then
  iostat -xz 1 2 2>&1 || echo "[提示] iostat 执行失败。"
else
  echo "[提示] 未安装 iostat（通常由 sysstat 软件包提供），跳过详细磁盘 IO 统计。"
fi

section "采集结束"
echo "说明：这是单次现场快照，不应单独作为根因结论。请结合监控趋势、应用日志和变更记录分析。"
