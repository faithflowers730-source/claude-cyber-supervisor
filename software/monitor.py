"""
红绿灯赛博监工 — Python 监控脚本
===================================
功能：
  1. 监听本地 Claude Code（或任意指定进程）是否正在运行。
  2. 通过串口控制 Arduino 连接的物理红绿灯：
       - 进程 CPU 占用高 → 红灯（繁忙 / 不可打扰）
       - 进程存在但 CPU 较低 → 黄灯（待命中）
       - 进程不存在 → 绿灯（空闲 / 可接近）
  3. 支持多平台（Windows / macOS / Linux）。

使用方法：
  python monitor.py

依赖：
  pyserial  psutil

串口配置（请根据实际情况修改）：
  - Windows 通常是 COM3 / COM4 …
  - macOS 通常是 /dev/cu.usbmodem* 或 /dev/tty.usbmodem*
  - Linux   通常是 /dev/ttyACM0 或 /dev/ttyUSB0
"""

import os
import sys
import time
import logging
from typing import Optional

# ---------- 第三方依赖 ----------
try:
    import serial
    import psutil
except ImportError as e:
    sys.exit(
        f"缺少依赖包: {e}\n"
        f"请运行: pip install pyserial psutil"
    )

# ---------- 日志 ----------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("traffic_light")

# ============================================================
# 可配置参数 — 请根据你的环境修改
# ============================================================

# --- 串口设置 ---
# Windows 用户：改成 "COM3" / "COM4" 等你实际的端口号
# macOS 用户：改成 "/dev/cu.usbmodemXXXX"
# Linux  用户：改成 "/dev/ttyACM0" 或 "/dev/ttyUSB0"
SERIAL_PORT: str = os.environ.get("TRAFFIC_PORT", "COM3")   # ← 在这里改端口
SERIAL_BAUD: int = 9600
SERIAL_TIMEOUT: float = 1.0

# --- 监控设置 ---
# 要监控的进程名（不区分大小写匹配）:
#   - Claude Code 的进程名通常包含 "claude"
#   - 也可以改成任意进程名，比如 "python" / "node" 等
PROCESS_KEYWORDS: list[str] = ["claude"]

# CPU 阈值（%）：进程 CPU > 此值 → 红灯；否则黄灯
CPU_BUSY_THRESHOLD: float = 5.0

# 轮询间隔（秒）
POLL_INTERVAL: float = 2.0

# ============================================================
# 信号灯控制
# ============================================================

class TrafficLightController:
    """封装串口通信，向上层提供 set_red/yellow/green/off 接口。"""

    def __init__(self, port: str, baud: int, timeout: float) -> None:
        self.port = port
        self.baud = baud
        self.timeout = timeout
        self._ser: Optional[serial.Serial] = None

    def connect(self) -> bool:
        """打开串口连接，返回是否成功。"""
        try:
            self._ser = serial.Serial(
                port=self.port,
                baudrate=self.baud,
                timeout=self.timeout,
            )
            # 等待 Arduino 复位完成（通常 ~2 秒）
            log.info("等待 Arduino 复位 ...")
            time.sleep(2.5)
            # 清空缓冲区
            self._ser.reset_input_buffer()
            log.info("串口 %s 已连接 (波特率 %d)", self.port, self.baud)
            return True
        except serial.SerialException as e:
            log.error("无法打开串口 %s: %s", self.port, e)
            return False

    def disconnect(self) -> None:
        """关闭串口连接。"""
        if self._ser is not None and self._ser.is_open:
            self._ser.close()
            log.info("串口已断开")

    def _send(self, cmd: str) -> None:
        """发送单字符指令。"""
        if self._ser is None or not self._ser.is_open:
            log.warning("串口未打开，无法发送指令: %s", cmd)
            return
        try:
            self._ser.write(cmd.encode("ascii"))
            self._ser.flush()
        except serial.SerialException as e:
            log.error("串口写入失败: %s", e)

    def set_red(self) -> None:
        """红灯亮 — 表示忙碌/不可打扰。"""
        log.info("🔴 红灯 — 忙碌中")
        self._send("R")

    def set_yellow(self) -> None:
        """黄灯亮 — 表示待命/思考中。"""
        log.info("🟡 黄灯 — 待命中")
        self._send("Y")

    def set_green(self) -> None:
        """绿灯亮 — 表示空闲/可接近。"""
        log.info("🟢 绿灯 — 空闲")
        self._send("G")

    def set_off(self) -> None:
        """全灭。"""
        log.info("⚫ 全灭")
        self._send("O")


# ============================================================
# 进程监控
# ============================================================

def get_target_process(keywords: list[str]) -> Optional[psutil.Process]:
    """查找第一个名字包含关键词的进程，返回 psutil.Process 或 None。"""
    for proc in psutil.process_iter(["pid", "name", "cpu_percent"]):
        try:
            name: str = proc.info["name"] or ""
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

        if any(kw.lower() in name.lower() for kw in keywords):
            return proc
    return None


# ============================================================
# 主循环
# ============================================================

def main() -> None:
    log.info("=" * 50)
    log.info("红绿灯赛博监工 v1.0 启动")
    log.info("串口: %s | 关键词: %s", SERIAL_PORT, PROCESS_KEYWORDS)
    log.info("=" * 50)

    # 连接控制器
    controller = TrafficLightController(SERIAL_PORT, SERIAL_BAUD, SERIAL_TIMEOUT)

    if not controller.connect():
        log.warning("串口连接失败，将进入纯日志模式（不控制硬件）")
        # 降级为 "虚拟模式"：只打印日志，不操作串口
        controller = None  # type: ignore[assignment]

    previous_state: Optional[str] = None  # 用于减少重复指令

    try:
        while True:
            proc = get_target_process(PROCESS_KEYWORDS)

            if proc is None:
                state = "green"
            else:
                try:
                    cpu = proc.cpu_percent(interval=0.1)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    state = "green"
                else:
                    state = "red" if cpu > CPU_BUSY_THRESHOLD else "yellow"

            # 仅在状态变化时发送指令（避免重复刷串口）
            if state != previous_state:
                previous_state = state
                if controller is not None:
                    if state == "red":
                        controller.set_red()
                    elif state == "yellow":
                        controller.set_yellow()
                    else:
                        controller.set_green()
                else:
                    # 虚拟模式
                    emoji = {"red": "🔴", "yellow": "🟡", "green": "🟢"}
                    log.info("虚拟 %s  %s", emoji.get(state, "?"), state)

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        log.info("用户中断，正在退出 ...")
    finally:
        if controller is not None:
            controller.set_off()
            controller.disconnect()
        log.info("监控已停止。")


if __name__ == "__main__":
    main()
