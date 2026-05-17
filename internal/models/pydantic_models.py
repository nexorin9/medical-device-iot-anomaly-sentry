"""Python 端数据模型"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class DeviceAsset(BaseModel):
    """设备资产模型"""
    mac: str = Field(description="MAC地址")
    ip: str = Field(description="IP地址")
    type: str = Field(description="设备类型")
    vendor: Optional[str] = Field(default="", description="厂商")
    firmware: Optional[str] = Field(default="", description="固件版本")
    location: Optional[str] = Field(default="", description="安装位置")


class FlowFeature(BaseModel):
    """流量特征模型"""
    device_mac: str = Field(description="设备MAC地址")
    timestamp: datetime = Field(description="特征提取时间")
    conn_count: int = Field(default=0, description="连接数")
    byte_total: int = Field(default=0, description="总字节数")
    pkts_total: int = Field(default=0, description="总数据包数")
    mean_conn_duration: float = Field(default=0.0, description="平均连接时长")
    dns_query_count: int = Field(default=0, description="DNS查询次数")
    syn_count: int = Field(default=0, description="SYN包数量")
    error_rate: float = Field(default=0.0, description="错误率")
    dst_port_entropy: float = Field(default=0.0, description="目标端口熵")


class AnomalyAlert(BaseModel):
    """异常告警模型"""
    device_id: str = Field(description="设备标识")
    alert_type: str = Field(description="告警类型")
    severity: str = Field(description="严重程度: low/medium/high/critical")
    score: float = Field(description="风险评分 0-1")
    description: str = Field(description="告警描述")
    timestamp: datetime = Field(description="告警时间")
    recommendation: str = Field(description="建议排查步骤")