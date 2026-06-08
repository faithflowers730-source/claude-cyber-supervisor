# 🚦 红绿灯赛博监工 · Cyber Traffic Light Supervisor

<p align="center">
  <img src="https://img.shields.io/badge/Arduino-Uno_R3-00979D?style=for-the-badge&logo=arduino&logoColor=white" alt="Arduino">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="License">
  <img src="https://img.shields.io/badge/Built_by-Claude_Code-8A2BE2?style=for-the-badge" alt="Claude Code">
</p>

<p align="center">
  <em>用物理红绿灯 🚦 实时显示 Claude Code / AI 助手的工作状态。<br>
  红灯亮 = 正在干活别打扰 | 黄灯亮 = 在思考 | 绿灯亮 = 随时可问</em>
</p>

---

## 💡 它能干什么

你是不是经常不知道 Claude Code 到底是在"正在拼命写代码"还是"在发呆等你下命令"？

**红绿灯赛博监工** 用一组真实的 Arduino 红黄绿 LED 随时告诉你：

| 灯光 | 含义 | 触发条件 |
|:---:|---|---|
| 🔴 **红灯** | **忙碌中 — 别打扰** | 目标进程 CPU 占用 > 阈值（默认 5%） |
| 🟡 **黄灯** | **待命中 — 在思考** | 进程存在但 CPU 较低 |
| 🟢 **绿灯** | **空闲 — 随便问** | 目标进程不存在 / 已退出 |

放在桌面上，你甚至不用切窗口，瞄一眼就知道 Claude 的状态 👀

---

## 📁 项目结构

```
.
├── firmware/
│   └── traffic_light.ino   ← Arduino 固件（烧录到 Arduino 板上）
├── software/
│   └── monitor.py          ← Python 监控脚本（在电脑上运行）
├── requirements.txt        ← Python 依赖清单
└── README.md               ← 你正在看的这个文件
```

---

## 🔧 硬件清单

| 元件 | 数量 | 说明 |
|---|---|---|
| Arduino Uno / Nano / Mega | 1 块 | 任何有 3 个数字 IO 的板子都行 |
| 红黄绿 LED 模块（或 3 颗独立 LED） | 1 组 | 共阴 / 共阳均可 |
| 220Ω 电阻（如果用独立 LED） | 3 个 | 限流保护 |
| 杜邦线 | 若干 | 公母各备 |
| USB 数据线 | 1 根 | 连接 Arduino 到电脑 |

### 接线图

```
Arduino           LED 模块
  D5   ──────────  Red   (红灯)
  D6   ──────────  Yellow(黄灯)
  D7   ──────────  Green (绿灯)
  GND  ──────────  GND   (共阴)  ← 如果是共阳模块，GND 改接 VCC
```

> ⚠️ **注意**：如果你的 LED 模块是**共阳极**（低电平点亮），需要把 `.ino` 文件里的 `HIGH` / `LOW` 反转，或者直接改模块接线。

---

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/你的用户名/traffic-light-supervisor.git
cd traffic-light-supervisor
```

### 2. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 3. 烧录 Arduino 固件

1. 用 **Arduino IDE** 打开 `firmware/traffic_light.ino`
2. 选择正确的开发板和端口
3. 点击 **上传**（→ 箭头）

上传完成后，板载 LED 会依次闪红→黄→绿→灭，表示自检通过 ✅

### 4. 改串口号（重要！）

打开 `software/monitor.py`，找到第 30 行附近：

```python
SERIAL_PORT: str = os.environ.get("TRAFFIC_PORT", "COM3")   # ← 改成你的实际端口
```

- **Windows**：`COM3` / `COM4` …（设备管理器 → 端口 查看）
- **macOS**：`/dev/cu.usbmodemXXXX`
- **Linux**：`/dev/ttyACM0` 或 `/dev/ttyUSB0`

或者不改代码，运行时用环境变量：

```bash
# Windows PowerShell
$env:TRAFFIC_PORT="COM4"; python software\monitor.py

# macOS / Linux
TRAFFIC_PORT=/dev/ttyACM0 python software/monitor.py
```

### 5. 启动！

```bash
python software\monitor.py     # Windows
python software/monitor.py     # macOS / Linux
```

你会看到类似输出：

```
23:30:01 [INFO] ==================================================
23:30:01 [INFO] 红绿灯赛博监工 v1.0 启动
23:30:01 [INFO] 串口: COM3 | 关键词: ['claude']
23:30:01 [INFO] ==================================================
23:30:04 [INFO] 🔴 红灯 — 忙碌中
23:30:12 [INFO] 🟡 黄灯 — 待命中
23:30:45 [INFO] 🟢 绿灯 — 空闲
```

---

## ⚙️ 可配置参数

所有参数都在 `software/monitor.py` 顶部集中管理：

| 参数 | 默认值 | 说明 |
|---|---|---|
| `SERIAL_PORT` | `"COM3"` 或环境变量 `TRAFFIC_PORT` | 串口号 |
| `SERIAL_BAUD` | `9600` | 波特率（需与 Arduino 一致） |
| `PROCESS_KEYWORDS` | `["claude"]` | 要监控的进程关键词 |
| `CPU_BUSY_THRESHOLD` | `5.0` (%) | CPU 高于此值→红灯 |
| `POLL_INTERVAL` | `2.0` (秒) | 轮询间隔 |

> 💡 你可以把 `PROCESS_KEYWORDS` 改成 `["python"]`、`["node"]`、`["cursor"]` 来监控其他程序。

---

## 🧠 工作原理

```mermaid
sequenceDiagram
    participant PC as 你的电脑
    participant PY as monitor.py
    participant AR as Arduino
    participant LED as 红绿灯 LED

    loop 每 2 秒
        PC->>PY: psutil 检测进程 CPU
        alt 进程 CPU > 5%
            PY->>AR: 串口发送 "R"
            AR->>LED: 点亮红灯 🔴
        else 进程存在但 CPU ≤ 5%
            PY->>AR: 串口发送 "Y"
            AR->>LED: 点亮黄灯 🟡
        else 进程不存在
            PY->>AR: 串口发送 "G"
            AR->>LED: 点亮绿灯 🟢
        end
    end
```

---

## 🖥️ 跨平台支持

| 操作系统 | 串口检测 | 进程监控 | 状态 |
|---|---|---|---|
| Windows 10/11 | ✅ | ✅ | 完全支持 |
| macOS (Intel / Apple Silicon) | ✅ | ✅ | 完全支持 |
| Linux (Ubuntu / Debian / Arch) | ✅ | ✅ | 完全支持 |

---

## 🐛 故障排查

| 问题 | 可能原因 | 解决办法 |
|---|---|---|
| `无法打开串口 COM3` | 端口号不对 | 在设备管理器中查看实际端口 |
| 红灯一直亮 | Claude 在后台持续工作 | 正常现象，或者调高 `CPU_BUSY_THRESHOLD` |
| 绿灯一直亮 | 进程关键词不匹配 | 检查 `PROCESS_KEYWORDS` 是否正确 |
| Arduino 灯不亮 | 接线错误 / 串口占用 | 检查接线；确保没有其他程序占用串口 |
| `ModuleNotFoundError` | 依赖未安装 | 重新运行 `pip install -r requirements.txt` |

---

## 📝 License

MIT © 2025 — 随便用，随便改，随便玩 🎉

---

## 👷 致谢

- 本项目 **全部代码** 由 **Claude Code**（Anthropic 的 AI 编程助手）在人类指令下写出
- 灵感来自 "我想知道 Claude 什么时候在干活" 这个朴素的问题
- Arduino 是 Arduino AG 的注册商标

---

<p align="center">
  <sub>⚡ 如果这个项目对你有帮助，请给个 ⭐ Star 鼓励一下！</sub>
</p>
