"""
医疗设备物联网异常检测引擎入口

功能：
- 从 stdin 读取 JSON FlowFeature 数据
- 调用异常检测器（孤立森林/统计阈值）
- 输出告警 JSON 到 stdout

用法：
    cat flow_features.json | python main.py
    # 或指定模型路径和配置：
    python main.py --model ./models/isolation_forest.pkl --config ./config.yaml
"""

import sys
import json
import signal
import logging
import argparse
import pickle
from typing import Optional, List, Tuple

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_model(model_path: str):
    """加载预训练的 Isolation Forest 模型"""
    try:
        with open(model_path, 'rb') as f:
            model_data = pickle.load(f)
        logger.info(f"Model loaded from {model_path}")
        return model_data
    except FileNotFoundError:
        logger.warning(f"Model file not found: {model_path}, using untrained detector")
        return None
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        return None


class DetectorEngine:
    """异常检测引擎主类"""

    def __init__(self, config_path: Optional[str] = None, model_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.model_path = model_path or self.config.get("detector", {}).get("model_path", "./models/isolation_forest.pkl")
        self.isolation_forest = None
        self.statistical_detector = None
        self._initialized = False

    def _load_config(self, config_path: Optional[str]):
        """加载配置"""
        from config import load_config
        return load_config(config_path)

    def initialize(self):
        """初始化检测器模型"""
        logger.info("Initializing detector engine...")

        # 尝试加载预训练的 Isolation Forest 模型
        model_data = load_model(self.model_path)
        if model_data is not None:
            from isolation_forest import IsolationForestDetector
            self.isolation_forest = model_data if isinstance(model_data, IsolationForestDetector) else None

        # 如果没有预训练模型，创建新的检测器（需要先训练）
        if self.isolation_forest is None:
            from isolation_forest import IsolationForestDetector
            threshold = self.config.get("detector", {}).get("threshold", 0.7)
            self.isolation_forest = IsolationForestDetector(
                n_estimators=100,
                contamination=0.1,
                threshold=threshold
            )
            logger.info("Created new untrained IsolationForest detector (threshold=%.2f)" % threshold)

        # 初始化统计检测器（备用）
        from statistical_detector import StatisticalDetector
        stat_config = self.config.get("statistical", {})
        self.statistical_detector = StatisticalDetector(
            sigma_threshold=stat_config.get("sigma_threshold", 3.0),
            ewma_alpha=stat_config.get("ewma_alpha", 0.3),
        )

        self._initialized = True
        logger.info("Detector engine initialized (IF: %s, Stat: %s)" % (
            "loaded" if self.isolation_forest and self.isolation_forest.is_fitted else "untrained",
            "ready" if self.statistical_detector else "unavailable"
        ))

    def _parse_flow_feature(self, data: dict):
        """将字典转换为 FlowFeature 对象"""
        from models import FlowFeature
        return FlowFeature(
            device_mac=data.get("device_mac", "unknown"),
            timestamp=data.get("timestamp"),
            conn_count=data.get("conn_count", 0),
            byte_total=data.get("byte_total", 0),
            pkts_total=data.get("pkts_total", 0),
            mean_conn_duration=data.get("mean_conn_duration", 0.0),
            dns_query_count=data.get("dns_query_count", 0),
            syn_count=data.get("syn_count", 0),
            error_rate=data.get("error_rate", 0.0),
            dst_port_entropy=data.get("dst_port_entropy", 0.0),
        )

    def _detect(self, feature) -> Tuple[bool, float, str, str]:
        """
        对单个特征进行异常检测

        Returns:
            (is_anomaly, score, alert_type, severity)
        """
        # 优先使用孤立森林
        if self.isolation_forest and self.isolation_forest.is_fitted:
            try:
                is_anomaly, score = self.isolation_forest.detect_single(feature)
                if is_anomaly:
                    # 根据分数确定严重程度
                    severity = self._score_to_severity(score)
                    return True, score, "isolation_forest", severity
            except Exception as e:
                logger.warning(f"IsolationForest detection failed: {e}")

        # 使用统计检测器（如果有历史基线）
        if self.statistical_detector and self.statistical_detector.is_fitted:
            try:
                is_anomaly, score = self.statistical_detector.detect_single(feature)
                if is_anomaly:
                    severity = self._score_to_severity(score)
                    return True, score, "statistical", severity
            except Exception as e:
                logger.warning(f"Statistical detection failed: {e}")

        return False, 0.0, "none", "low"

    def _score_to_severity(self, score: float) -> str:
        """根据异常分数确定严重程度"""
        if score >= 0.8:
            return "critical"
        elif score >= 0.6:
            return "high"
        elif score >= 0.4:
            return "medium"
        else:
            return "low"

    def _get_description(self, feature, alert_type: str, score: float) -> str:
        """生成告警描述"""
        if alert_type == "isolation_forest":
            return f"设备 {feature.device_mac} 流量异常，IsolationForest 检测到异常行为（分数: {score:.2%}）"
        elif alert_type == "statistical":
            return f"设备 {feature.device_mac} 流量超出历史基线范围（分数: {score:.2%}）"
        elif alert_type == "baseline_drift":
            return f"设备 {feature.device_mac} 行为模式偏离历史基线（分数: {score:.2%}）"
        else:
            return f"设备 {feature.device_mac} 存在潜在异常（分数: {score:.2%}）"

    def process_flow_features(self, features) -> dict:
        """处理流量特征，输出告警"""
        # 支持单个或批量特征
        if isinstance(features, dict):
            features = [features]

        results = []
        for feat_data in features:
            feature = self._parse_flow_feature(feat_data)
            is_anomaly, score, alert_type, severity = self._detect(feature)

            result = {
                "device_mac": feature.device_mac,
                "anomaly": is_anomaly,
                "score": round(score, 4),
                "alert_type": alert_type,
                "severity": severity,
                "description": self._get_description(feature, alert_type, score) if is_anomaly else "",
                "timestamp": feat_data.get("timestamp"),
            }
            results.append(result)

        if len(results) == 1:
            return results[0]
        return results

    def process_single(self, feat_data: dict) -> dict:
        """处理单个特征（兼容旧接口）"""
        return self.process_flow_features(feat_data)

    def shutdown(self):
        """优雅关闭"""
        logger.info("Shutting down detector engine...")
        self._initialized = False


def main():
    """主入口：从 stdin 读取数据，处理后输出到 stdout"""
    parser = argparse.ArgumentParser(description="医疗设备物联网异常检测引擎")
    parser.add_argument("--model", "-m", help="预训练模型路径 (.pkl)")
    parser.add_argument("--config", "-c", help="配置文件路径 (.yaml)")
    args = parser.parse_args()

    engine = DetectorEngine(config_path=args.config, model_path=args.model)
    running = True

    def signal_handler(signum, frame):
        nonlocal running
        logger.info(f"Received signal {signum}, shutting down...")
        running = False
        engine.shutdown()

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    engine.initialize()

    # 批量处理模式：读取所有输入后统一输出
    input_lines = []
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            input_lines.append(line)
    except KeyboardInterrupt:
        pass

    # 处理所有数据
    all_features = []
    for line in input_lines:
        try:
            data = json.loads(line)
            all_features.append(data)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            continue

    if all_features:
        results = engine.process_flow_features(all_features)
        if not isinstance(results, list):
            results = [results]
        for r in results:
            print(json.dumps(r, ensure_ascii=False))
    else:
        # 实时模式：逐行处理
        pass

    engine.shutdown()
    logger.info("Detector engine stopped")


if __name__ == "__main__":
    main()