# Medical Device IoT Security Anomaly Detection System

A network traffic anomaly detection system for medical devices, targeting the Information Technology (IT) Security Operations and Equipment Management departments. By collecting network traffic metadata from medical devices and applying lightweight anomaly detection algorithms (Isolation Forest / Statistical Thresholds), the system identifies compromised devices and outputs device-level risk scores and remediation work orders for the security team.

## Features

- **Traffic Collection Layer (Go)**: Lightweight UDP collector receiving NetFlow/IPFIX format traffic data
- **Feature Extraction Layer (Python)**: Sliding time window feature aggregation (connection count, traffic bytes, packet count, duration, DNS query count, SYN count, error rate, destination port entropy)
- **Anomaly Detection Engine (Python)**: Dual-engine architecture — Isolation Forest for primary detection with historical data, Statistical Threshold (3-sigma/EWMA) for backup detection before baseline establishment
- **Alert Generator (Python)**: Converts detection results into paste-ready work order descriptions, generates daily device security briefs for the IT department
- **CLI Management Tool (Go)**: Device status queries, alert lists, risk score viewing
- **Web Dashboard (TypeScript/Node.js)**: Device situational awareness dashboard, alert history, real-time alert count badge

## Technical Architecture

```
Collector (Go UDP Server)
    ↓ JSON Flow Records
Detector (Python Batch Engine)
    ├── IsolationForest (Primary Detection)
    ├── StatisticalDetector (Backup Detection)
    └── AlertGenerator
    ↓ Alert JSON
API Server (FastAPI)
    ↓ REST
Web Dashboard (React/TypeScript)
```

## Quick Start

### Docker Compose (Recommended)

```bash
docker-compose up --build
```

Service Ports:
- Collector: `9995/UDP`
- API Server: `8080`
- Web Dashboard: `5173`

### Local Development

#### Prerequisites

- Go 1.21+
- Python 3.10+
- Node.js 18+

#### Steps

1. Start the Collector
```bash
cd cmd/collector && go build -o collector && ./collector
```

2. Start the Detector
```bash
cd cmd/detector && pip install -r ../../requirements.txt && python main.py
```

3. Start the API Server
```bash
cd cmd/api && pip install -r ../../requirements.txt && uvicorn main:app --reload
```

4. Start the Web Dashboard
```bash
cd web-dashboard && npm install && npm run dev
```

## Configuration

### Environment Variables (.env)

```bash
FLOW_COLLECTOR_PORT=9995   # Collector UDP listening port
API_PORT=8080              # API server port
DETECTOR_THRESHOLD=0.7     # Anomaly detection threshold
DATA_DIR=./data            # Data directory
```

### Configuration File (config.yaml)

See `config.yaml.sample` for detailed configuration options.

## Directory Structure

```
medical-device-iot-anomaly-sentry/
├── cmd/
│   ├── collector/          # Traffic collector (Go)
│   ├── detector/           # Anomaly detection engine (Python)
│   ├── api/               # API server (FastAPI)
│   └── cli/               # CLI management tool (Go)
├── web-dashboard/         # Web dashboard (React/TypeScript)
├── internal/
│   └── models/            # Shared data models
├── scripts/               # Sample data generation scripts
├── data/                  # Sample data
├── config.yaml.sample     # Configuration file template
├── .gitignore
└── README.md
```

## Tech Stack

| Component | Language/Framework |
|-----------|-------------------|
| Traffic Collector | Go 1.21 |
| Feature Extractor | Python 3.10+ |
| Anomaly Detection Engine | Python 3.10+ / scikit-learn |
| API Server | FastAPI / uvicorn |
| CLI Management Tool | Go / Cobra |
| Web Dashboard | React / TypeScript / Vite |

## Sample Data

The project includes synthetic sample data for demonstration and testing:

- `data/sample_devices.csv` - 20 device asset records
- `data/sample_flows.json` - 1000 flow records
- `data/sample_alerts.json` - Sample alert records

Run the sample data generation scripts:
```bash
python scripts/generate_sample_data.py
python scripts/generate_sample_flows.py
```

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
