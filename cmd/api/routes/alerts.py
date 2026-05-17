"""告警路由"""
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query

from models import AlertResponse, AlertDetailResponse
from database import AlertRepository, DeviceRepository, init_db

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=List[AlertResponse])
async def list_alerts(
    device_mac: Optional[str] = Query(None, description="设备MAC过滤"),
    severity: Optional[str] = Query(None, description="严重程度过滤"),
    start_time: Optional[float] = Query(None, description="开始时间戳"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    """获取告警历史"""
    init_db()
    repo = AlertRepository()

    alerts = repo.list_alerts(
        device_mac=device_mac,
        severity=severity,
        start_time=start_time,
        limit=limit,
        offset=offset,
    )

    return [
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


@router.get("/{alert_id}", response_model=AlertDetailResponse)
async def get_alert_detail(alert_id: int):
    """获取告警详细信息"""
    init_db()
    alert_repo = AlertRepository()
    device_repo = DeviceRepository()

    alert = alert_repo.get_by_id(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")

    # 获取关联设备信息
    device = device_repo.get_by_mac(alert['device_mac'])
    device_response = None
    if device:
        from models import DeviceResponse
        device_response = DeviceResponse(
            mac=device['mac'],
            ip=device.get('ip'),
            type=device.get('type'),
            vendor=device.get('vendor'),
            risk_score=device.get('risk_score', 0.0),
            last_seen=device.get('last_seen'),
            alert_count=alert_repo.count_by_device(device['mac']),
        )

    return AlertDetailResponse(
        id=alert['id'],
        device_mac=alert['device_mac'],
        type=alert['type'],
        severity=alert['severity'],
        score=alert['score'],
        description=alert.get('description'),
        recommendation=alert.get('recommendation'),
        created_at=alert['created_at'] if isinstance(alert['created_at'], float) else alert['created_at'],
        device=device_response,
    )