import os
import yaml
from pathlib import Path
from typing import Optional


def load_config(config_path: Optional[str] = None) -> dict:
    """
    加载配置文件和环境变量

    优先级: 环境变量 > YAML配置 > 默认值

    Returns:
        dict: 配置字典
    """
    config = {
        # 检测器配置
        "detector": {
            "threshold": float(os.getenv("DETECTOR_THRESHOLD", "0.7")),
            "window_seconds": int(os.getenv("DETECTOR_WINDOW_SECONDS", "300")),
            "min_conn_count": int(os.getenv("DETECTOR_MIN_CONN_COUNT", "5")),
            "model_path": os.getenv("DETECTOR_MODEL_PATH", "./models/isolation_forest.pkl"),
        },
        # 统计检测器配置
        "statistical": {
            "sigma_threshold": float(os.getenv("STATISTICAL_SIGMA_THRESHOLD", "3.0")),
            "ewma_alpha": float(os.getenv("STATISTICAL_EWMA_ALPHA", "0.3")),
            "baseline_window": int(os.getenv("STATISTICAL_BASELINE_WINDOW", "1000")),
        },
        # 数据目录
        "data_dir": os.getenv("DATA_DIR", "./data"),
        # API配置
        "api": {
            "url": os.getenv("API_BASE_URL", "http://localhost:8080"),
            "timeout": int(os.getenv("API_TIMEOUT", "30")),
        },
        # 日志配置
        "logging": {
            "level": os.getenv("LOG_LEVEL", "INFO"),
            "format": os.getenv("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
        },
    }

    # 从YAML文件加载覆盖
    if config_path and Path(config_path).exists():
        with open(config_path, "r", encoding="utf-8") as f:
            yaml_config = yaml.safe_load(f)
            if yaml_config:
                # 深度合并
                for section, values in yaml_config.items():
                    if section in config and isinstance(values, dict):
                        config[section].update(values)
                    else:
                        config[section] = values

    return config


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """获取环境变量"""
    return os.getenv(key, default)


def get_data_dir() -> Path:
    """获取数据目录路径，不存在则创建"""
    data_dir = Path(config.get("data_dir", "./data", fallback="./data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


# 全局配置实例
_config: Optional[dict] = None


def get_config() -> dict:
    """获取全局配置实例（延迟加载）"""
    global _config
    if _config is None:
        _config = load_config()
    return _config


# 导入 Path 用于 get_data_dir
from pathlib import Path