"""
Pydantic 请求/响应模型
"""

from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class DeviceBase(BaseModel):
    """设备基础模型"""
    mac: str = Field(..., description="设备MAC地址")
    ip: Optional[str] = Field(None, description="IP地址")
    type: Optional[str] = Field(None, description="设备类型")
    vendor: Optional[str] = Field(None, description="厂商")


class DeviceCreate(DeviceBase):
    """创建设备"""
    pass


class DeviceResponse(DeviceBase):
    """设备响应模型"""
    risk_score: float = Field(0.0, description="风险评分 0-1")
    last_seen: Optional[float] = Field(None, description="最后活跃时间戳")
    alert_count: int = Field(0, description="告警数量")

    class Config:
        from_attributes = True


class DeviceDetailResponse(DeviceResponse):
    """设备详情响应"""
    alerts: List["AlertResponse"] = Field(default_factory=list, description="历史告警")

    class Config:
        from_attributes = True


class AlertBase(BaseModel):
    """告警基础模型"""
    device_mac: str = Field(..., description="设备MAC地址")
    type: str = Field(..., description="告警类型")
    severity: str = Field(..., description="严重程度: low/medium/high/critical")
    score: float = Field(..., description="风险评分 0-1")


class AlertCreate(AlertBase):
    """创建告警"""
    description: Optional[str] = Field(None, description="告警描述")
    recommendation: Optional[str] = Field(None, description="建议")


class AlertResponse(AlertBase):
    """告警响应模型"""
    id: int = Field(..., description="告警ID")
    description: Optional[str] = Field(None, description="告警描述")
    recommendation: Optional[str] = Field(None, description="建议")
    created_at: datetime = Field(..., description="创建时间")

    class Config:
        from_attributes = True


class AlertDetailResponse(AlertResponse):
    """告警详情响应"""
    device: Optional[DeviceResponse] = Field(None, description="关联设备")

    class Config:
        from_attributes = True


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态: healthy/unhealthy")
    timestamp: float = Field(..., description="检查时间戳")
    version: str = Field("1.0.0", description="API版本")

    class Config:
        from_attributes = True


class ErrorResponse(BaseModel):
    """错误响应"""
    detail: str = Field(..., description="错误信息")
    code: Optional[str] = Field(None, description="错误代码")


# 更新前向引用
AlertResponse.model_rebuild()
DeviceDetailResponse.model_rebuild()
AlertDetailResponse.model_rebuild()