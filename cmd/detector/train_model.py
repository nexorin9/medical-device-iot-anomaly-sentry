"""
模型训练脚本

从历史流量数据训练 Isolation Forest 模型并保存

用法：
    python train_model.py --input data/sample_flows.json --output models/isolation_forest.pkl
    python train_model.py --input data/sample_flows.json --output models/isolation_forest.pkl --stats models/baseline_stats.json
"""

import argparse
import json
import pickle
import logging
import numpy as np
from pathlib import Path
from typing import List, Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_flow_features(input_path: str) -> List[dict]:
    """加载流量特征数据"""
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('features', data) if isinstance(data, dict) else data


def extract_feature_vector(feature: dict) -> np.ndarray:
    """从字典提取特征向量"""
    return np.array([
        feature.get('conn_count', 0),
        feature.get('byte_total', 0),
        feature.get('pkts_total', 0),
        feature.get('mean_conn_duration', 0.0),
        feature.get('dns_query_count', 0),
        feature.get('syn_count', 0),
        feature.get('error_rate', 0.0),
        feature.get('dst_port_entropy', 0.0),
        # 衍生特征
        feature.get('conn_count', 1) / max(feature.get('conn_count', 1), 1),  # bytes_per_conn approximation
        feature.get('pkts_total', 0) / max(feature.get('conn_count', 1), 1),  # pkts_per_conn approximation
        feature.get('syn_count', 0) / max(feature.get('conn_count', 1), 1),  # syn_ratio approximation
    ])


def train_isolation_forest(
    features: List[dict],
    n_estimators: int = 100,
    contamination: float = 0.1,
    max_samples: float = 256,
    random_state: int = 42,
):
    """
    训练 Isolation Forest 模型

    Args:
        features: 流量特征列表
        n_estimators: 基学习器数量
        contamination: 污染比例（异常比例估计）
        max_samples: 最大采样数
        random_state: 随机种子

    Returns:
        训练好的 IsolationForestDetector
    """
    from isolation_forest import IsolationForestDetector

    logger.info(f"Training IsolationForest with {len(features)} samples...")
    logger.info(f"  n_estimators={n_estimators}, contamination={contamination}, max_samples={max_samples}")

    # 提取特征矩阵
    X = np.array([extract_feature_vector(f) for f in features])
    logger.info(f"Feature matrix shape: {X.shape}")

    # 创建并训练检测器
    detector = IsolationForestDetector(
        n_estimators=n_estimators,
        contamination=contamination,
        max_samples=max_samples,
        random_state=random_state,
    )
    detector.fit(X)

    logger.info("Model training completed")
    return detector


def compute_baseline_stats(features: List[dict]):
    """
    计算基线统计数据（用于统计检测器）

    Args:
        features: 流量特征列表

    Returns:
        包含均值和标准差的字典
    """
    X = np.array([extract_feature_vector(f) for f in features])
    mean = np.mean(X, axis=0)
    std = np.std(X, axis=0)

    feature_names = [
        'conn_count', 'byte_total', 'pkts_total', 'mean_conn_duration',
        'dns_query_count', 'syn_count', 'error_rate', 'dst_port_entropy',
        'bytes_per_conn', 'pkts_per_conn', 'syn_ratio'
    ]

    stats = {
        'n_samples': len(features),
        'mean': {name: float(val) for name, val in zip(feature_names, mean)},
        'std': {name: float(val) for name, val in zip(feature_names, std)},
    }

    return stats


def save_model(detector, output_path: str):
    """保存模型到文件"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'wb') as f:
        pickle.dump(detector, f)

    logger.info(f"Model saved to {output_path}")


def save_baseline_stats(stats: dict, output_path: str):
    """保存基线统计数据到 JSON 文件"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)

    logger.info(f"Baseline stats saved to {output_path}")


def main():
    parser = argparse.ArgumentParser(description="训练 Isolation Forest 异常检测模型")
    parser.add_argument("--input", "-i", required=True, help="输入特征数据文件路径 (.json)")
    parser.add_argument("--output", "-o", required=True, help="输出模型文件路径 (.pkl)")
    parser.add_argument("--stats", help="输出基线统计文件路径 (.json, 可选)")
    parser.add_argument("--n-estimators", type=int, default=100, help="基学习器数量 (默认: 100)")
    parser.add_argument("--contamination", type=float, default=0.1, help="污染比例 (默认: 0.1)")
    parser.add_argument("--max-samples", type=float, default=256, help="最大采样数 (默认: 256)")
    parser.add_argument("--random-state", type=int, default=42, help="随机种子 (默认: 42)")
    args = parser.parse_args()

    # 加载数据
    logger.info(f"Loading features from {args.input}")
    features = load_flow_features(args.input)
    logger.info(f"Loaded {len(features)} feature records")

    if len(features) == 0:
        logger.error("No features loaded, aborting")
        return

    # 训练模型
    detector = train_isolation_forest(
        features,
        n_estimators=args.n_estimators,
        contamination=args.contamination,
        max_samples=args.max_samples,
        random_state=args.random_state,
    )

    # 保存模型
    save_model(detector, args.output)

    # 保存基线统计（可选）
    if args.stats:
        stats = compute_baseline_stats(features)
        save_baseline_stats(stats, args.stats)

    logger.info("Training complete")


if __name__ == "__main__":
    main()