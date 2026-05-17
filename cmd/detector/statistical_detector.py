"""
统计阈值异常检测器

基于历史统计的异常检测：3-sigma阈值检测和EWMA基线漂移检测
在孤立森林训练数据不足时作为备用检测器
"""

import numpy as np
from typing import List, Optional, Tuple

from base import AbstractDetector
from models import FlowFeature


class StatisticalDetector(AbstractDetector):
    """
    统计阈值异常检测器

    使用 3-sigma 阈值和 EWMA 基线漂移检测异常行为
    适用于基线建立后的运行时检测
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
        sigma_threshold: float = 3.0,
        ewma_alpha: float = 0.3,
        drift_threshold: float = 0.2,
    ):
        """
        Args:
            sigma_threshold: 3-sigma 阈值倍数（超过 mean + n*std 视为异常）
            ewma_alpha: EWMA 平滑系数（越小对历史越敏感）
            drift_threshold: 基线漂移阈值（EWMA 与均值的偏差比例）
        """
        self.sigma_threshold = sigma_threshold
        self.ewma_alpha = ewma_alpha
        self.drift_threshold = drift_threshold

        # 历史统计
        self._mean: Optional[np.ndarray] = None
        self._std: Optional[np.ndarray] = None
        self._ewma: Optional[np.ndarray] = None
        self._ewma_stable: Optional[np.ndarray] = None
        self._is_fitted = False
        self._feature_count = len(self.FEATURE_NAMES)

    def _extract_feature_vector(self, feature: FlowFeature) -> np.ndarray:
        """从 FlowFeature 提取特征向量"""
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

    def _extract_batch(self, features: List[FlowFeature]) -> np.ndarray:
        """批量提取特征向量"""
        return np.array([self._extract_feature_vector(f) for f in features])

    def fit(self, X: np.ndarray) -> None:
        """
        从历史数据计算统计参数

        Args:
            X: 历史特征数据，形状 (n_samples, n_features)
        """
        X = np.array(X)
        if X.ndim == 1:
            X = X.reshape(1, -1)

        # 计算均值和标准差
        self._mean = np.mean(X, axis=0)
        self._std = np.std(X, axis=0)

        # 避免除零
        self._std[self._std == 0] = 1.0

        # 初始化 EWMA
        self._ewma = self._mean.copy()
        self._ewma_stable = self._mean.copy()

        self._is_fitted = True

    def fit_historical(self, features: List[FlowFeature]) -> None:
        """
        从 FlowFeature 列表拟合历史统计

        Args:
            features: 历史 FlowFeature 列表
        """
        if not features:
            raise ValueError("features list cannot be empty")

        X = self._extract_batch(features)
        self.fit(X)

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        基于 3-sigma 阈值预测异常

        Args:
            X: 待预测数据，形状 (n_samples, n_features)

        Returns:
            异常标签数组，1表示异常，0表示正常
        """
        if not self._is_fitted:
            raise RuntimeError("Detector must be fitted before prediction")

        X = np.array(X)
        if X.ndim == 1:
            X = X.reshape(1, -1)

        # 计算每个样本到均值的距离（以标准差为单位）
        z_scores = np.abs((X - self._mean) / self._std)

        # 任意特征超过阈值即为异常
        is_anomaly = np.any(z_scores > self.sigma_threshold, axis=1)

        return is_anomaly.astype(int)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """
        预测异常分数（基于最大 z-score）

        Args:
            X: 待预测数据

        Returns:
            异常分数数组，值越高越异常
        """
        if not self._is_fitted:
            raise RuntimeError("Detector must be fitted before prediction")

        X = np.array(X)
        if X.ndim == 1:
            X = X.reshape(1, -1)

        z_scores = np.abs((X - self._mean) / self._std)
        # 取最大 z-score 作为异常分数
        max_z_scores = np.max(z_scores, axis=1)

        # 归一化到 [0, 1]，假设 3-sigma 以上为高异常
        scores = max_z_scores / (self.sigma_threshold * 2)
        scores = np.clip(scores, 0, 1)

        return scores

    def detect_batch(self, features: List[FlowFeature]) -> List[Tuple[str, bool, float]]:
        """
        批量检测异常（高级接口）

        综合 3-sigma 阈值和 EWMA 漂移检测

        Args:
            features: FlowFeature 列表

        Returns:
            (device_mac, is_anomaly, score) 元组列表
        """
        if not features:
            return []

        if not self._is_fitted:
            raise RuntimeError("Detector must be fitted before detection")

        results = []
        for feature in features:
            vec = self._extract_feature_vector(feature).reshape(1, -1)

            # 3-sigma 检测
            sigma_anomaly = bool(self.predict(vec)[0])
            sigma_score = float(self.predict_proba(vec)[0])

            # EWMA 漂移检测
            drift_anomaly, drift_score = self._detect_drift(vec[0])

            # 综合分数（取较高者）
            if sigma_score >= drift_score:
                is_anomaly = sigma_anomaly
                score = sigma_score
            else:
                is_anomaly = drift_anomaly
                score = drift_score

            results.append((feature.device_mac, is_anomaly, score))

        return results

    def _detect_drift(self, x: np.ndarray) -> Tuple[bool, float]:
        """
        检测 EWMA 基线漂移

        Args:
            x: 单个特征向量

        Returns:
            (is_anomaly, drift_score)
        """
        if self._ewma is None:
            return False, 0.0

        # 更新 EWMA
        self._ewma = self.ewma_alpha * x + (1 - self.ewma_alpha) * self._ewma

        # 计算漂移量（相对于稳定基线）
        drift = np.abs(self._ewma - self._ewma_stable) / (self._ewma_stable + 1e-6)

        # 更新稳定基线（缓慢跟随）
        self._ewma_stable = 0.99 * self._ewma_stable + 0.01 * self._ewma

        # 最大漂移作为漂移分数
        max_drift = np.max(drift)
        drift_score = min(max_drift / self.drift_threshold, 1.0) if self.drift_threshold > 0 else 0.0

        is_anomaly = max_drift > self.drift_threshold

        return is_anomaly, float(drift_score)

    def detect_single(self, feature: FlowFeature) -> Tuple[bool, float]:
        """
        检测单个设备

        Args:
            feature: FlowFeature 实例

        Returns:
            (is_anomaly, score)
        """
        X = self._extract_feature_vector(feature).reshape(1, -1)
        label = bool(self.predict(X)[0])
        score = float(self.predict_proba(X)[0])
        return label, score

    @property
    def is_fitted(self) -> bool:
        """检测器是否已拟合"""
        return self._is_fitted

    def get_baseline_stats(self) -> dict:
        """
        获取当前基线统计

        Returns:
            包含 mean 和 std 的字典
        """
        if not self._is_fitted:
            return {"fitted": False}

        return {
            "fitted": True,
            "mean": self._mean.tolist() if self._mean is not None else None,
            "std": self._std.tolist() if self._std is not None else None,
            "ewma": self._ewma.tolist() if self._ewma is not None else None,
        }


def create_statistical_detector(
    sigma_threshold: float = 3.0,
    ewma_alpha: float = 0.3,
    drift_threshold: float = 0.2,
) -> StatisticalDetector:
    """
    创建统计检测器（工厂函数）

    Args:
        sigma_threshold: 3-sigma 阈值倍数
        ewma_alpha: EWMA 平滑系数
        drift_threshold: 漂移阈值

    Returns:
        配置好的检测器实例
    """
    return StatisticalDetector(
        sigma_threshold=sigma_threshold,
        ewma_alpha=ewma_alpha,
        drift_threshold=drift_threshold,
    )