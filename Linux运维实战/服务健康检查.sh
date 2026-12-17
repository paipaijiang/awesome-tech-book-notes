#!/usr/bin/env bash
# 检查 systemd 服务状态，只读取状态，不重启服务。

set -u

if (( $# < 1 )); then
  echo "用法：bash $0 <服务名> [服务名...]" >&2
  echo "示例：bash $0 sshd cron"
  exit 2
fi

if ! command -v systemctl >/dev/null 2>&1; then
  echo "ERROR：当前环境没有 systemctl，可能不是 systemd 系统。" >&2
  exit 2
fi

overall=0

for service in "$@"; do
  if [[ ! "$service" =~ ^[A-Za-z0-9_.@:-]+$ ]]; then
    printf 'ERROR      %-30s 服务名包含不支持的字符\n' "$service"
    overall=2
    continue
  fi

  if systemctl is-active --quiet "$service"; then
    printf 'OK         %-30s active\n' "$service"
  else
    state="$(systemctl is-active "$service" 2>/dev/null || true)"
    [[ -n "$state" ]] || state="unknown"
    printf 'WARNING    %-30s %s\n' "$service" "$state"
    if (( overall == 0 )); then
      overall=1
    fi
  fi
done

exit "$overall"
