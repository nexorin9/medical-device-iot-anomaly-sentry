"""
孤立森林异常检测器

基于 sklearn IsolationForest 的异常检测实现
"""

import numpy as np
from typing import Optional, Any

from base import AbstractDetector
from models import FlowFeature

try:
    from sklearn.iforest import IsolationForest
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
    IsolationForest = Any  # type: ignore


class IsolationForestDetector(AbstractDetector):
    """
    孤立森林异常检测器

    使用 sklearn IsolationForest 实现，适合高维特征空间下的异常检测
    """

    # 特征列名（与 FlowFeature 对应）
    FEATURE_NAMES = [
        "conn_count",
        "byte_total",
        "pkts_total",
        "mean_conn_duration",
        "dns_query_count",
        "syn_count",
        "error_rate",
        "dst_port_entropy",
        "bytes_per_conn",
        "pkts_per_conn",
        "syn_ratio",
    ]

    def __init__(
        self,
        n_estimators: int = 100,
        contamination: float = 0.1,
        max_samples: float = "auto",
        random_state: Optional[int] = None,
        threshold: float = 0.5,
    ):
        """
        Args:
            n_estimators: 基学习器数量
            contamination: 污染比例（异常比例估计）
            max_samples: 最大采样数
            random_state: 随机种子
            threshold: 异常判定阈值（0-1），分数大于此值判定为异常
        """
        self.n_estimators = n_estimators
        self.contamination = contamination
        self.max_samples = max_samples
        self.random_state = random_state
        self.threshold = threshold
        self._model: Optional[Any] = None
        self._is_fitted = False

    def _create_model(self) -> Any:
        """创建 IsolationForest 模型"""
        return IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            max_samples=self.max_samples,
            random_state=self.random_state,
            n_jobs=-1,
        )

    def _normalize_features(self, X: np.ndarray) -> np.ndarray:
        """
        归一化特征值，处理异常值和缺失

        Args:
            X: 原始特征矩阵

        Returns:
            归一化后的特征矩阵
        """
        # 处理 NaN 和 Inf
        X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)

        # 简单归一化：将大数值特征缩放到 [0, 1]
        # 使用特征最大值进行缩放
        max_vals = np.max(X, axis=0)
        max_vals[max_vals == 0] = 1  # 避免除零
        X = X / max_vals

        return X

    def _extract_feature_vector(self, feature: FlowFeature) -> np.ndarray:
        """
        从 FlowFeature 提取特征向量

        Args:
            feature: FlowFeature 实例

        Returns:
            特征向量 numpy 数组
        """
        return np.array([
            feature.conn_count,
            feature.byte_total,
            feature.pkts_total,
            feature.mean_conn_duration,
            feature.dns_query_count,
            feature.syn_count,
            feature.error_rate,
            feature.dst_port_entropy,
            feature.bytes_per_conn,
            feature.pkts_per_conn,
            feature.syn_ratio,
        ])

    def _extract_batch(self, features: list) -> np.ndarray:
        """批量提取特征向量"""
        return np.array([self._extract_feature_vector(f) for f in features])

    def fit(self, X: np.ndarray) -> None:
        """
        训练孤立森林模型

        Args:
            X: 训练数据，形状 (n_samples, n_features)
        """
        if not HAS_SKLEARN:
            raise RuntimeError("sklearn is required for IsolationForestDetector")

        X_normalized = self._normalize_features(X)
        self._model = self._create_model()
        self._model.fit(X_normalized)
        self._is_fitted = True

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测异常标签

        Args:
            X: 待预测数据，形状 (n_samples, n_features)

        Returns:
            异常标签数组，1表示异常，0表示正常
        """
        if not self._is_fitted:
            raise RuntimeError("Model must be fitted before prediction")

        X_normalized = self._normalize_features(X)
        # predict 返回 -1（异常）或 1（正常），转为 0/1
        raw_predictions = self._model.predict(X_normalized)
        return (raw_predictions == -1).astype(int)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """
        预测异常分数（决策函数取负）

        Args:
            X: 待预测数据

        Returns:
            异常分数数组，值越高越异常
        """
        if not self._is_fitted:
            raise RuntimeError("Model must be fitted before prediction")

        X_normalized = self._normalize_features(X)
        # decision_function 返回值越小越异常
        # 取负值并归一化到 [0, 1]
        scores = -self._model.decision_function(X_normalized)
        min_score = scores.min()
        max_score = scores.max()
        if max_score > min_score:
            scores = (scores - min_score) / (max_score - min_score)
        return scores

    def detect(self, features: list) -> list:
        """
        批量检测异常（高级接口）

        Args:
            features: FlowFeature 列表

        Returns:
            (device_mac, is_anomaly, score) 元组列表
        """
        if not features:
            return []

        X = self._extract_batch(features)
        labels = self.predict(X)
        scores = self.predict_proba(X)

        results = []
        for feature, label, score in zip(features, labels, scores):
            results.append((feature.device_mac, bool(label), float(score)))

        return results

    def detect_single(self, feature: FlowFeature) -> tuple:
        """
        检测单个设备

        Args:
            feature: FlowFeature 实例

        Returns:
            (is_anomaly, score)
        """
        X = self._extract_feature_vector(feature).reshape(1, -1)
        label = self.predict(X)[0]
        score = self.predict_proba(X)[0]
        return bool(label), float(score)

    @property
    def is_fitted(self) -> bool:
        """模型是否已训练"""
        return self._is_fitted


def create_detector(
    n_estimators: int = 100,
    contamination: float = 0.1,
    random_state: int = 42,
) -> IsolationForestDetector:
    """
    创建孤立森林检测器（工厂函数）

    Args:
        n_estimators: 基学习器数量
        contamination: 污染比例
        random_state: 随机种子

    Returns:
        配置好的检测器实例
    """
    return IsolationForestDetector(
        n_estimators=n_estimators,
        contamination=contamination,
        random_state=random_state,
    )