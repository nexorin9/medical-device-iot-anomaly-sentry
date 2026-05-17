"""设备路由"""
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query

from models import DeviceResponse, DeviceDetailResponse, AlertResponse
from database import DeviceRepository, AlertRepository, init_db

router = APIRouter(prefix="/devices", tags=["devices"])


def _get_device_response(dev: dict, alert_count: int = 0) -> DeviceResponse:
    """将数据库设备记录转换为响应模型"""
    return DeviceResponse(
        mac=dev['mac'],
        ip=dev.get('ip'),
        type=dev.get('type'),
        vendor=dev.get('vendor'),
        risk_score=dev.get('risk_score', 0.0),
        last_seen=dev.get('last_seen'),
        alert_count=alert_count,
    )


@router.get("", response_model=List[DeviceResponse])
async def list_devices(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    type: Optional[str] = Query(None, description="设备类型过滤"),
):
    """获取设备列表及风险评分"""
    # 确保数据库已初始化
    init_db()
    repo = DeviceRepository()
    devices = repo.list_all(limit=limit, offset=offset, type_filter=type)
    alert_repo = AlertRepository()

    result = []
    for dev in devices:
        alert_count = alert_repo.count_by_device(dev['mac'])
        result.append(_get_device_response(dev, alert_count))

    return result


@router.get("/{mac}", response_model=DeviceDetailResponse)
async def get_device_detail(mac: str):
    """获取设备详细信息及历史告警"""
    init_db()
    repo = DeviceRepository()
    alert_repo = AlertRepository()

    device = repo.get_by_mac(mac)
    if not device:
        raise HTTPException(status_code=404, detail=f"Device {mac} not found")

    alert_count = alert_repo.count_by_device(mac)
    device_response = _get_device_response(device, alert_count)

    # 获取设备的历史告警
    alerts = alert_repo.get_device_alerts(mac, limit=50)
    alert_responses = [
        AlertResponse(
            id=a['id'],
            device_mac=a['device_mac'],
            type=a['type'],
            severity=a['severity'],
            score=a['score'],
            description=a.get('description'),
            recommendation=a.get('recommendation'),
            created_at=a['created_at'] if isinstance(a['created_at'], float) else a['created_at'],
        )
        for a in alerts
    ]

    return DeviceDetailResponse(
        **device_response.model_dump(),
        alerts=alert_responses,
    )