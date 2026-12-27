# Linux CPU 频率、温度与降频排查

## 现象
负载不变但处理能力下降，可能与 CPU 频率策略、热限制、电源策略或虚拟化宿主机争用有关。

## 采集命令
```bash
lscpu
grep . /sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq 2>/dev/null
sensors
dmesg -T | grep -i -E 'thermal|thrott'
```
传感器和 cpufreq 接口是否存在取决于硬件、内核和权限。

## 分析思路
1. 对比 CPU 当前频率、策略上限和温度。
2. 查看 thermal throttling 或 power limit 事件。
3. 对照相同负载下的吞吐与延迟。
4. 虚拟机环境检查 steal time 和宿主机资源争用。
5. 确认 BIOS、电源策略和散热状态。

## 注意
不要为了追求频率直接关闭热保护或功耗限制。频率高不一定代表性能更好，温度和稳定性同样重要。

## 验收
在稳定温度与功耗范围内，业务吞吐和延迟恢复，系统无持续降频告警。