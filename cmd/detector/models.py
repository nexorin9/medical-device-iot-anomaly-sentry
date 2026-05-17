from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class FlowFeature(BaseModel):
    """设备流量特征向量"""
    device_mac: str = Field(..., description="设备MAC地址")
    timestamp: datetime = Field(default_factory=datetime.now, description="特征提取时间")

    # 连接统计特征
    conn_count: int = Field(default=0, description="时间窗口内连接数")
    byte_total: int = Field(default=0, description="总字节数")
    pkts_total: int = Field(default=0, description="总包数")
    mean_conn_duration: float = Field(default=0.0, description="平均连接时长(秒)")

    # 网络行为特征
    dns_query_count: int = Field(default=0, description="DNS查询次数")
    syn_count: int = Field(default=0, description="SYN包数量")
    error_rate: float = Field(default=0.0, description="错误率(0-1)")
    dst_port_entropy: float = Field(default=0.0, description="目标端口香农熵")

    # 衍生特征
    bytes_per_conn: float = Field(default=0.0, description="单连接平均字节数")
    pkts_per_conn: float = Field(default=0.0, description="单连接平均包数")
    syn_ratio: float = Field(default=0.0, description="SYN包占比")

    def to_dict(self) -> dict:
        """转换为字典用于JSON序列化"""
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: dict) -> "FlowFeature":
        """从字典创建"""
        return cls(**data)


class DeviceAsset(BaseModel):
    """设备资产信息"""
    mac: str = Field(..., description="MAC地址")
    ip: Optional[str] = Field(None, description="IP地址")
    device_type: Optional[str] = Field(None, description="设备类型")
    vendor: Optional[str] = Field(None, description="厂商")
    firmware: Optional[str] = Field(None, description="固件版本")
    location: Optional[str] = Field(None, description="安装位置")
    last_seen: datetime = Field(default_factory=datetime.now, description="最后活跃时间")


class AnomalyAlert(BaseModel):
    """异常告警"""
    device_mac: str = Field(..., description="设备MAC")
    alert_type: str = Field(..., description="告警类型: isolation_forest, statistical, baseline_drift")
    severity: str = Field(..., description="严重程度: low, medium, high, critical")
    score: float = Field(..., ge=0, le=1, description="异常分数(0-1)")
    description: str = Field(..., description="告警描述")
    timestamp: datetime = Field(default_factory=datetime.now, description="发生时间")
    recommendation: Optional[str] = Field(None, description="建议操作")
    features: Optional[FlowFeature] = Field(None, description="关联特征向量")

    def to_dict(self) -> dict:
        return self.model_dump()