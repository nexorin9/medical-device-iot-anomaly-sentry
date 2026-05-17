"""
异常检测器基类

定义所有异常检测器的通用接口
"""

from abc import ABC, abstractmethod
from typing import List, Optional
import numpy as np


class AbstractDetector(ABC):
    """
    异常检测器抽象基类

    所有检测器必须实现 fit/predict 接口
    """

    @abstractmethod
    def fit(self, X: np.ndarray) -> None:
        """
        训练检测器

        Args:
            X: 训练数据，形状 (n_samples, n_features)
        """
        pass

    @abstractmethod
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        预测异常标签

        Args:
            X: 待预测数据，形状 (n_samples, n_features)

        Returns:
            异常标签数组，1表示异常，0表示正常
        """
        pass

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """
        预测异常概率（可选实现）

        Args:
            X: 待预测数据

        Returns:
            异常概率数组，形状 (n_samples,)
        """
        # 默认实现：通过阈值将预测转为概率
        predictions = self.predict(X)
        # 简单转换：异常=1.0，正常=0.0
        # 子类可重写以提供更有意义的概率
        return predictions.astype(float)

    def fit_predict(self, X: np.ndarray) -> np.ndarray:
        """
        训练并预测

        Args:
            X: 训练数据

        Returns:
            异常标签数组
        """
        self.fit(X)
        return self.predict(X)