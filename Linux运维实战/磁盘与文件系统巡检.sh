#!/usr/bin/env bash
# 只读检查磁盘容量、inode 和挂载信息。
# 不会删除文件或修改文件系统。

set -u

WARN_THRESHOLD="${WARN_THRESHOLD:-80}"
CRIT_THRESHOLD="${CRIT_THRESHOLD:-90}"

usage() {
  echo "用法：WARN_THRESHOLD=80 CRIT_THRESHOLD=90 bash $0"
  echo "默认容量/inode 告警阈值：WARNING 80%，CRITICAL 90%。"
}

is_integer() {
  [[ "${1:-}" =~ ^[0-9]+$ ]]
}

if ! is_integer "$WARN_THRESHOLD" || ! is_integer "$CRIT_THRESHOLD"; then
  echo "ERROR：阈值必须是整数。" >&2
  usage >&2
  exit 2
fi

if (( WARN_THRESHOLD < 1 || WARN_THRESHOLD > 99 ||
      CRIT_THRESHOLD < 1 || CRIT_THRESHOLD > 100 ||
      WARN_THRESHOLD >= CRIT_THRESHOLD )); then
  echo "ERROR：阈值范围无效，要求 1 <= WARNING < CRITICAL <= 100。" >&2
  exit 2
fi

for cmd in df; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "ERROR：缺少命令：$cmd" >&2
    exit 2
  fi
done

overall=0

# 通过全局变量返回分类结果，避免命令替换在子 Shell 中丢失 overall 状态。
CLASSIFICATION="OK"
classify_usage() {
  local used="$1"
  if (( used >= CRIT_THRESHOLD )); then
    CLASSIFICATION="CRITICAL"
    overall=1
  elif (( used >= WARN_THRESHOLD )); then
    CLASSIFICATION="WARNING"
    overall=1
  else
    CLASSIFICATION="OK"
  fi
}

echo "=== 文件系统容量检查 ==="
# -P 保证输出使用较稳定的 POSIX 格式，便于脚本解析。
while IFS= read -r line; do
  [[ "$line" == Filesystem* ]] && continue
  read -r filesystem blocks used available percent mountpoint <<< "$line"
  [[ -z "${filesystem:-}" || -z "${percent:-}" ]] && continue
  value="${percent%%%}"
  if [[ "$value" =~ ^[0-9]+$ ]]; then
    classify_usage "$value"
    status="$CLASSIFICATION"
    printf '%-10s 容量=%-5s 已用=%-10s 可用=%-10s 挂载点=%s\n' \
      "$status" "$percent" "${used:-?}" "${available:-?}" "${mountpoint:-?}"
  fi
done < <(LC_ALL=C df -P -h 2>/dev/null)

echo
echo "=== inode 使用率检查 ==="
while IFS= read -r line; do
  [[ "$line" == Filesystem* ]] && continue
  read -r filesystem inodes iused ifree ipercent mountpoint <<< "$line"
  [[ -z "${filesystem:-}" || -z "${ipercent:-}" ]] && continue
  value="${ipercent%%%}"
  if [[ "$value" =~ ^[0-9]+$ ]]; then
    classify_usage "$value"
    status="$CLASSIFICATION"
    printf '%-10s inode=%-5s 已用=%-10s 可用=%-10s 挂载点=%s\n' \
      "$status" "$ipercent" "${iused:-?}" "${ifree:-?}" "${mountpoint:-?}"
  fi
done < <(LC_ALL=C df -P -i 2>/dev/null)

echo
echo "=== 挂载信息（可选） ==="
if command -v findmnt >/dev/null 2>&1; then
  findmnt -rn -o TARGET,SOURCE,FSTYPE 2>/dev/null || true
else
  echo "提示：未安装 findmnt，跳过详细挂载信息。"
fi

if (( overall == 0 )); then
  echo "检查结果：OK，未发现超过阈值的项目。"
else
  echo "检查结果：发现 WARNING/CRITICAL 项目，请结合业务情况排查。"
fi

exit "$overall"
