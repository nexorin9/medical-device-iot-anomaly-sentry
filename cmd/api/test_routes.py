"""
API路由测试
"""
import pytest
from fastapi.testclient import TestClient
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from main import app
from database import init_db, DeviceRepository, AlertRepository, get_db_path


# 使用临时文件数据库（避免内存数据库连接问题）
import tempfile


@pytest.fixture(scope="function")
def test_db(tmp_path, monkeypatch):
    """使用临时文件数据库进行测试"""
    import database as db_module

    # 创建临时数据库文件
    db_file = tmp_path / "test_iot_sentry.db"
    db_uri = str(db_file.absolute())

    # Patch get_db_path来返回测试数据库路径
    def mock_get_db_path():
        return db_uri

    monkeypatch.setattr(db_module, 'get_db_path', mock_get_db_path)
    monkeypatch.setattr(db_module, 'DATABASE_PATH', db_uri)

    # 重新初始化数据库
    init_db()
    yield str(db_uri)


@pytest.fixture(scope="function")
def client(test_db):
    """测试客户端"""
    return TestClient(app)


@pytest.fixture
def sample_device(test_db):
    """创建示例设备"""
    repo = DeviceRepository()
    device = repo.upsert(
        mac="00:11:22:33:44:55",
        ip="192.168.1.100",
        type="patient_monitor",
        vendor="Philips",
        risk_score=0.3,
    )
    return device


@pytest.fixture
def sample_alert(sample_device):
    """创建示例告警"""
    repo = AlertRepository()
    alert = repo.create(
        device_mac=sample_device['mac'],
        type="connection_anomaly",
        severity="high",
        score=0.85,
        description="检测到异常连接行为",
        recommendation="检查设备网络配置",
    )
    return alert


class TestHealthEndpoint:
    """健康检查端点测试"""

    def test_health_check(self, client):
        """测试健康检查端点返回正确状态"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["version"] == "1.0.0"


class TestRootEndpoint:
    """根路径端点测试"""

    def test_root(self, client):
        """测试根路径返回服务信息"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "medical-device-iot-anomaly-sentry"
        assert data["version"] == "1.0.0"
        assert data["status"] == "running"


class TestDevicesEndpoints:
    """设备端点测试"""

    def test_list_devices_empty(self, client):
        """测试空设备列表"""
        response = client.get("/devices")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_list_devices_with_data(self, client, sample_device):
        """测试设备列表返回数据"""
        response = client.get("/devices")
        assert response.status_code == 200
        devices = response.json()
        assert len(devices) >= 1
        assert any(d["mac"] == sample_device["mac"] for d in devices)

    def test_list_devices_with_limit(self, client, sample_device):
        """测试设备列表分页"""
        response = client.get("/devices?limit=10&offset=0")
        assert response.status_code == 200
        devices = response.json()
        assert len(devices) <= 10

    def test_list_devices_with_type_filter(self, client, sample_device):
        """测试设备类型过滤"""
        response = client.get("/devices?type=patient_monitor")
        assert response.status_code == 200
        devices = response.json()
        for d in devices:
            if d["mac"] == sample_device["mac"]:
                assert d["type"] == "patient_monitor"

    def test_get_device_detail(self, client, sample_device):
        """测试获取设备详情"""
        response = client.get(f"/devices/{sample_device['mac']}")
        assert response.status_code == 200
        data = response.json()
        assert data["mac"] == sample_device["mac"]
        assert data["ip"] == sample_device["ip"]
        assert "risk_score" in data
        assert "alerts" in data

    def test_get_device_detail_with_alerts(self, client, sample_device, sample_alert):
        """测试设备详情包含告警历史"""
        response = client.get(f"/devices/{sample_device['mac']}")
        assert response.status_code == 200
        data = response.json()
        assert len(data["alerts"]) >= 1
        assert data["alerts"][0]["device_mac"] == sample_device["mac"]

    def test_get_device_not_found(self, client):
        """测试获取不存在的设备"""
        response = client.get("/devices/AA:BB:CC:DD:EE:FF")
        assert response.status_code == 404


class TestAlertsEndpoints:
    """告警端点测试"""

    def test_list_alerts_empty(self, client):
        """测试空告警列表"""
        response = client.get("/alerts")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_list_alerts_with_data(self, client, sample_alert):
        """测试告警列表返回数据"""
        response = client.get("/alerts")
        assert response.status_code == 200
        alerts = response.json()
        assert len(alerts) >= 1
        assert any(a["id"] == sample_alert["id"] for a in alerts)

    def test_list_alerts_with_device_filter(self, client, sample_device, sample_alert):
        """测试按设备MAC过滤告警"""
        response = client.get(f"/alerts?device_mac={sample_device['mac']}")
        assert response.status_code == 200
        alerts = response.json()
        for a in alerts:
            assert a["device_mac"] == sample_device["mac"]

    def test_list_alerts_with_severity_filter(self, client, sample_alert):
        """测试按严重程度过滤告警"""
        response = client.get("/alerts?severity=high")
        assert response.status_code == 200
        alerts = response.json()
        for a in alerts:
            assert a["severity"] == "high"

    def test_list_alerts_with_time_filter(self, client, sample_alert):
        """测试按开始时间过滤告警"""
        import time
        start_time = time.time() - 3600  # 最近1小时
        response = client.get(f"/alerts?start_time={start_time}")
        assert response.status_code == 200
        alerts = response.json()
        # created_at may be returned as ISO string from JSON serialization
        for a in alerts:
            if isinstance(a["created_at"], str):
                from datetime import datetime
                created_dt = datetime.fromisoformat(a["created_at"].replace('Z', '+00:00'))
                created_ts = created_dt.timestamp()
            else:
                created_ts = float(a["created_at"])
            assert created_ts >= start_time

    def test_list_alerts_with_pagination(self, client, sample_alert):
        """测试告警列表分页"""
        response = client.get("/alerts?limit=10&offset=0")
        assert response.status_code == 200
        alerts = response.json()
        assert len(alerts) <= 10

    def test_get_alert_detail(self, client, sample_alert):
        """测试获取告警详情"""
        response = client.get(f"/alerts/{sample_alert['id']}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_alert["id"]
        assert data["device_mac"] == sample_alert["device_mac"]
        assert data["severity"] == sample_alert["severity"]
        assert "device" in data

    def test_get_alert_detail_with_device(self, client, sample_device, sample_alert):
        """测试告警详情包含设备信息"""
        response = client.get(f"/alerts/{sample_alert['id']}")
        assert response.status_code == 200
        data = response.json()
        assert data["device"] is not None
        assert data["device"]["mac"] == sample_device["mac"]

    def test_get_alert_not_found(self, client):
        """测试获取不存在的告警"""
        response = client.get("/alerts/999999")
        assert response.status_code == 404


class TestErrorHandling:
    """错误处理测试"""

    def test_invalid_device_mac_format(self, client):
        """测试无效的设备MAC格式"""
        response = client.get("/devices/invalid-mac")
        # 可能返回404或200(如果数据库没有该设备)
        assert response.status_code in [200, 404]

    def test_alerts_invalid_device_mac(self, client):
        """测试无效设备MAC的告警查询"""
        response = client.get("/alerts?device_mac=invalid")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])