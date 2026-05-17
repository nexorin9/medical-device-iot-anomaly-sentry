# 医疗设备物联网安全异常检测系统

面向信息科安全运维、设备科的医疗设备网络流量异常检测系统。通过采集医疗设备网络流量元数据，运用轻量级异常检测算法（孤立森林/统计阈值）标出失陷设备，输出设备级风险评分和安协办整改工单。

## 功能概述

- **流量采集层（Go）**：轻量级 UDPcollector，接收 NetFlow/IPFIX 格式流量数据
- **特征提取层（Python）**：滑动时间窗口特征聚合（连接数、流量字节数、包数、持续时间、DNS查询次数、SYN计数、错误率、目标端口熵）
- **异常检测引擎（Python）**：双引擎架构——孤立森林（Isolation Forest）用于有历史数据的主检测，统计阈值（3-sigma/EWMA）用于基线建立前的备用检测
- **告警生成器（Python）**：将检测结果转换为可粘贴进工单系统的说明文，生成信息科每日设备安全简报
- **CLI管理工具（Go）**：设备状态查询、告警列表、风险评分查看
- **Web态势大屏（TypeScript/Node.js）**：设备态势大屏、告警历史、实时告警数量badge

## 技术架构

```
Collector (Go UDP Server)
    ↓ JSON Flow Records
Detector (Python Batch Engine)
    ├── IsolationForest (主检测)
    ├── StatisticalDetector (备用检测)
    └── AlertGenerator
    ↓ Alert JSON
API Server (FastAPI)
    ↓ REST
Web Dashboard (React/TypeScript)
```

## 快速开始

### Docker Compose 启动（推荐）

```bash
docker-compose up --build
```

服务端口：
- Collector: `9995/UDP`
- API Server: `8080`
- Web Dashboard: `5173`

### 本地运行

#### 前置条件

- Go 1.21+
- Python 3.10+
- Node.js 18+

#### 步骤

1. 启动 Collector
```bash
cd cmd/collector && go build -o collector && ./collector
```

2. 启动 Detector
```bash
cd cmd/detector && pip install -r ../../requirements.txt && python main.py
```

3. 启动 API Server
```bash
cd cmd/api && pip install -r ../../requirements.txt && uvicorn main:app --reload
```

4. 启动 Web Dashboard
```bash
cd web-dashboard && npm install && npm run dev
```

## 配置说明

### 环境变量（.env）

```bash
FLOW_COLLECTOR_PORT=9995   # Collector UDP 监听端口
API_PORT=8080              # API 服务端口
DETECTOR_THRESHOLD=0.7     # 异常检测阈值
DATA_DIR=./data            # 数据目录
```

### 配置文件（config.yaml）

详细配置项参见 `config.yaml.sample`。

## 目录结构

```
medical-device-iot-anomaly-sentry/
├── cmd/
│   ├── collector/          # 流量采集器（Go）
│   ├── detector/           # 异常检测引擎（Python）
│   ├── api/                 # API 服务器（FastAPI）
│   └── cli/                 # CLI 管理工具（Go）
├── web-dashboard/          # Web 态势大屏（React/TypeScript）
├── internal/
│   └── models/              # 共享数据模型
├── scripts/                 # 示例数据生成脚本
├── data/                    # 示例数据
├── config.yaml.sample       # 配置文件模板
├── .gitignore
└── README.md
```

## 技术栈

| 组件 | 语言/框架 |
|------|-----------|
| 流量采集器 | Go 1.21 |
| 特征提取器 | Python 3.10+ |
| 异常检测引擎 | Python 3.10+ / scikit-learn |
| API 服务器 | FastAPI / uvicorn |
| CLI 管理工具 | Go / Cobra |
| Web 态势大屏 | React / TypeScript / Vite |

## 示例数据

项目附带合成示例数据，用于演示和测试：

- `data/sample_devices.csv` - 20个设备资产记录
- `data/sample_flows.json` - 1000条流量记录
- `data/sample_alerts.json` - 示例告警记录

运行示例数据生成脚本：
```bash
python scripts/generate_sample_data.py
python scripts/generate_sample_flows.py
```

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAUqvbWW92zabJdCmN3CSwpsVM6sd` |