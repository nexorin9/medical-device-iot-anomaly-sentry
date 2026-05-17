"""
告警生成器测试
"""

import pytest
from datetime import datetime
from unittest.mock import patch
from models import FlowFeature, AnomalyAlert
from alert_generator import AlertGenerator


@pytest.fixture
def sample_features():
    """示例流量特征"""
    return FlowFeature(
        device_mac="AA:BB:CC:DD:EE:FF",
        conn_count=150,
        byte_total=1024000,
        pkts_total=5000,
        mean_conn_duration=2.5,
        dns_query_count=30,
        syn_count=100,
        error_rate=0.05,
        dst_port_entropy=3.5,
    )


@pytest.fixture
def sample_alert(sample_features):
    """示例告警"""
    return AnomalyAlert(
        device_mac="AA:BB:CC:DD:EE:FF",
        alert_type="isolation_forest",
        severity="high",
        score=0.85,
        description="检测到设备存在异常连接行为，连接数远超正常基线",
        recommendation=None,
        features=sample_features,
    )


class TestAlertGenerator:
    """告警生成器测试"""

    def test_init_default_template_dir(self):
        """测试默认初始化"""
        generator = AlertGenerator()
        assert generator.template_dir == "templates"
        assert generator._template_cache == {}

    def test_init_custom_template_dir(self):
        """测试自定义模板目录"""
        generator = AlertGenerator(template_dir="/custom/templates")
        assert generator.template_dir == "/custom/templates"

    def test_get_default_template(self):
        """测试获取默认模板"""
        generator = AlertGenerator()
        template = generator._get_default_template("workorder")
        assert "【设备安全告警工单】" in template
        assert "{device_mac}" in template

    def test_get_default_template_summary(self):
        """测试获取默认摘要模板"""
        generator = AlertGenerator()
        template = generator._get_default_template("summary")
        assert "【每日设备安全简报】" in template

    def test_generate_alert(self, sample_alert):
        """测试生成告警数据结构"""
        generator = AlertGenerator()
        result = generator.generate_alert(sample_alert)

        assert result["device_mac"] == "AA:BB:CC:DD:EE:FF"
        assert result["alert_type"] == "isolation_forest"
        assert result["severity"] == "high"
        assert result["score"] == 0.85
        assert "检测到设备存在异常连接行为" in result["description"]
        assert "recommendation" in result
        assert "feature_summary" in result
        assert "impact_scope" in result

    def test_format_feature_summary(self, sample_alert):
        """测试特征摘要格式化"""
        generator = AlertGenerator()
        summary = generator._format_feature_summary(sample_alert.features)

        assert "连接数: 150" in summary
        assert "总字节数: 1,024,000" in summary
        assert "DNS查询次数: 30" in summary
        assert "SYN包数量: 100" in summary

    def test_format_feature_summary_none(self):
        """测试特征为空时的处理"""
        generator = AlertGenerator()
        summary = generator._format_feature_summary(None)
        assert summary == "（特征数据不可用）"

    def test_get_recommendation_isolation_forest(self, sample_alert):
        """测试孤立森林告警建议"""
        generator = AlertGenerator()
        recommendation = generator._get_recommendation(sample_alert)

        assert "检查该设备最近的网络通信记录" in recommendation
        assert "隔离" in recommendation

    def test_get_recommendation_statistical(self):
        """测试统计检测告警建议"""
        alert = AnomalyAlert(
            device_mac="AA:BB:CC:DD:EE:FF",
            alert_type="statistical",
            severity="medium",
            score=0.7,
            description="流量超出基线",
        )
        generator = AlertGenerator()
        recommendation = generator._get_recommendation(alert)

        assert "流量是否超出历史基线" in recommendation

    def test_get_recommendation_baseline_drift(self):
        """测试基线漂移告警建议"""
        alert = AnomalyAlert(
            device_mac="AA:BB:CC:DD:EE:FF",
            alert_type="baseline_drift",
            severity="low",
            score=0.5,
            description="行为模式偏离基线",
        )
        generator = AlertGenerator()
        recommendation = generator._get_recommendation(alert)

        assert "偏离历史基线" in recommendation

    def test_get_recommendation_unknown_type(self):
        """测试未知告警类型建议"""
        alert = AnomalyAlert(
            device_mac="AA:BB:CC:DD:EE:FF",
            alert_type="unknown_type",
            severity="low",
            score=0.3,
            description="未知异常",
        )
        generator = AlertGenerator()
        recommendation = generator._get_recommendation(alert)

        assert "收集现场网络抓包数据" in recommendation

    def test_get_recommendation_high_severity(self):
        """测试高严重程度时的额外建议"""
        alert = AnomalyAlert(
            device_mac="AA:BB:CC:DD:EE:FF",
            alert_type="isolation_forest",
            severity="high",
            score=0.9,
            description="严重异常",
        )
        generator = AlertGenerator()
        recommendation = generator._get_recommendation(alert)

        assert "【紧急】建议立即处理" in recommendation

    def test_get_impact_scope(self, sample_alert):
        """测试影响范围说明"""
        generator = AlertGenerator()
        scope = generator._get_impact_scope(sample_alert)

        assert "同网段" in scope or "网络" in scope

    def test_get_impact_scope_low(self):
        """测试低严重程度影响范围"""
        alert = AnomalyAlert(
            device_mac="AA:BB:CC:DD:EE:FF",
            alert_type="statistical",
            severity="low",
            score=0.3,
            description="轻微异常",
        )
        generator = AlertGenerator()
        scope = generator._get_impact_scope(alert)

        assert "有限" in scope

    def test_format_workorder(self, sample_alert):
        """测试工单格式化输出"""
        generator = AlertGenerator()
        workorder = generator.format_workorder(sample_alert)

        assert "【设备安全告警工单】" in workorder
        assert "AA:BB:CC:DD:EE:FF" in workorder
        assert "isolation_forest" in workorder
        assert "high" in workorder
        assert "85.00%" in workorder
        assert "风险描述" in workorder
        assert "异常特征摘要" in workorder
        assert "建议排查步骤" in workorder
        assert "影响范围" in workorder

    def test_format_workorder_with_custom_recommendation(self):
        """测试带自定义建议的工单"""
        alert = AnomalyAlert(
            device_mac="AA:BB:CC:DD:EE:FF",
            alert_type="statistical",
            severity="medium",
            score=0.6,
            description="测试告警",
            recommendation="这是自定义建议",
        )
        generator = AlertGenerator()
        workorder = generator.format_workorder(alert)

        assert "这是自定义建议" in workorder

    def test_generate_summary(self, sample_alert):
        """测试生成摘要"""
        generator = AlertGenerator()
        summary = generator.generate_summary([sample_alert])

        assert "【每日设备安全简报】" in summary
        assert "告警总数: 1" in summary
        assert "高危: 1" in summary
        assert "涉及设备数: 1" in summary

    def test_generate_summary_empty(self):
        """测试空告警列表"""
        generator = AlertGenerator()
        summary = generator.generate_summary([])

        assert "告警总数: 0" in summary
        assert "系统运行正常" in summary

    def test_generate_summary_multiple_alerts(self, sample_features):
        """测试多告警统计"""
        alerts = [
            AnomalyAlert(
                device_mac="AA:BB:CC:DD:EE:FF",
                alert_type="isolation_forest",
                severity="critical",
                score=0.95,
                description="严重异常1",
            ),
            AnomalyAlert(
                device_mac="11:22:33:44:55:66",
                alert_type="statistical",
                severity="high",
                score=0.8,
                description="高危异常2",
            ),
            AnomalyAlert(
                device_mac="AA:BB:CC:DD:EE:FF",
                alert_type="isolation_forest",
                severity="medium",
                score=0.6,
                description="中危异常3",
            ),
        ]
        generator = AlertGenerator()
        summary = generator.generate_summary(alerts)

        assert "告警总数: 3" in summary
        assert "高危: 2" in summary
        assert "中危: 1" in summary
        assert "涉及设备数: 2" in summary

    def test_export_to_json(self, sample_alert):
        """测试JSON导出"""
        generator = AlertGenerator()
        json_str = generator.export_to_json(sample_alert)

        assert '"device_mac": "AA:BB:CC:DD:EE:FF"' in json_str
        assert '"alert_type": "isolation_forest"' in json_str
        assert '"severity": "high"' in json_str

    def test_create_generator(self):
        """测试工厂函数"""
        generator = AlertGenerator()
        assert isinstance(generator, AlertGenerator)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])