"""
告警生成器

将异常检测结果转换为可粘贴进工单系统的说明文
"""

import json
from datetime import datetime
from typing import Optional
from models import AnomalyAlert, FlowFeature


class AlertGenerator:
    """
    告警生成器

    将检测结果转换为工单格式输出，供信息科/设备科使用
    """

    def __init__(self, template_dir: str = "templates"):
        """
        Args:
            template_dir: 工单模板目录
        """
        self.template_dir = template_dir
        self._template_cache: dict = {}

    def load_template(self, template_name: str) -> str:
        """
        加载工单模板

        Args:
            template_name: 模板名称

        Returns:
            模板内容
        """
        if template_name in self._template_cache:
            return self._template_cache[template_name]

        template_path = f"{self.template_dir}/{template_name}.txt"
        try:
            with open(template_path, "r", encoding="utf-8") as f:
                content = f.read()
                self._template_cache[template_name] = content
                return content
        except FileNotFoundError:
            # 如果模板文件不存在，返回内置默认模板
            return self._get_default_template(template_name)

    def _get_default_template(self, template_name: str) -> str:
        """获取默认模板"""
        if template_name == "workorder":
            return """【设备安全告警工单】

设备标识: {device_mac}
告警类型: {alert_type}
严重程度: {severity}
风险评分: {score:.2%}
发生时间: {timestamp}

--- 风险描述 ---
{description}

--- 异常特征摘要 ---
{feature_summary}

--- 建议排查步骤 ---
{recommendation}

--- 影响范围 ---
{impact_scope}
"""
        elif template_name == "summary":
            return """【每日设备安全简报】

生成时间: {report_time}
统计周期: {period_start} ~ {period_end}

告警汇总:
- 告警总数: {total_alerts}
- 高危: {high_count} | 中危: {medium_count} | 低危: {low_count}
- 涉及设备数: {affected_devices}

重点关注:
{key_alerts}

系统运行状态: {system_status}
"""
        return ""

    def _format_feature_summary(self, features: Optional[FlowFeature]) -> str:
        """
        格式化特征摘要

        Args:
            features: 流量特征

        Returns:
            特征摘要文本
        """
        if features is None:
            return "（特征数据不可用）"

        summary_parts = []
        summary_parts.append(f"  - 连接数: {features.conn_count}")
        summary_parts.append(f"  - 总字节数: {features.byte_total:,}")
        summary_parts.append(f"  - 总包数: {features.pkts_total:,}")
        summary_parts.append(f"  - 平均连接时长: {features.mean_conn_duration:.2f}秒")
        summary_parts.append(f"  - DNS查询次数: {features.dns_query_count}")
        summary_parts.append(f"  - SYN包数量: {features.syn_count}")
        summary_parts.append(f"  - 错误率: {features.error_rate:.2%}")
        summary_parts.append(f"  - 目标端口熵: {features.dst_port_entropy:.4f}")

        return "\n".join(summary_parts)

    def _get_recommendation(self, alert: AnomalyAlert) -> str:
        """
        根据告警类型生成建议

        Args:
            alert: 告警对象

        Returns:
            建议文本
        """
        alert_type = alert.alert_type.lower()
        severity = alert.severity.lower()

        base_recommendations = []

        if alert_type == "isolation_forest":
            base_recommendations.append("1. 检查该设备最近的网络通信记录")
            base_recommendations.append("2. 确认设备是否在执行计划内的扫描或探测任务")
            base_recommendations.append("3. 如非授权行为，建议立即隔离该设备")
            base_recommendations.append("4. 检查同网段其他设备是否存在类似异常")

        elif alert_type == "statistical":
            base_recommendations.append("1. 检查该设备流量是否超出历史基线")
            base_recommendations.append("2. 确认是否有业务变更导致流量模式变化")
            base_recommendations.append("3. 如流量异常激增，建议限制该设备带宽")

        elif alert_type == "baseline_drift":
            base_recommendations.append("1. 该设备行为模式已偏离历史基线")
            base_recommendations.append("2. 建议持续监控48小时")
            base_recommendations.append("3. 如持续偏离，考虑更新异常检测基线")

        else:
            base_recommendations.append("1. 收集现场网络抓包数据")
            base_recommendations.append("2. 联系设备厂商确认是否存在已知问题")
            base_recommendations.append("3. 如问题持续，提交工单至信息科处理")

        # 根据严重程度添加额外建议
        if severity in ["high", "critical"]:
            base_recommendations.append("")
            base_recommendations.append("【紧急】建议立即处理，必要时可强制下线该设备")

        return "\n".join(base_recommendations)

    def _get_impact_scope(self, alert: AnomalyAlert) -> str:
        """
        生成影响范围说明

        Args:
            alert: 告警对象

        Returns:
            影响范围文本
        """
        severity = alert.severity.lower()

        impact_texts = {
            "low": "影响范围有限，仅该设备可能出现通信延迟或丢包",
            "medium": "可能影响同网段部分设备的网络通信质量",
            "high": "可能严重影响网络稳定，建议优先处理",
            "critical": "已危及网络安全，必须立即处理，避免数据泄露或横向渗透"
        }

        return impact_texts.get(severity, "影响范围待评估")

    def generate_alert(self, alert: AnomalyAlert) -> dict:
        """
        生成告警数据（结构化）

        Args:
            alert: 告警对象

        Returns:
            包含告警详情的字典
        """
        return {
            "device_mac": alert.device_mac,
            "alert_type": alert.alert_type,
            "severity": alert.severity,
            "score": alert.score,
            "description": alert.description,
            "timestamp": alert.timestamp.isoformat() if isinstance(alert.timestamp, datetime) else str(alert.timestamp),
            "recommendation": alert.recommendation or self._get_recommendation(alert),
            "feature_summary": self._format_feature_summary(alert.features),
            "impact_scope": self._get_impact_scope(alert),
        }

    def format_workorder(self, alert: AnomalyAlert) -> str:
        """
        格式化工单文本

        Args:
            alert: 告警对象

        Returns:
            工单文本，可直接粘贴到工单系统
        """
        template = self.load_template("workorder")
        alert_data = self.generate_alert(alert)

        # 处理空值
        for key, value in alert_data.items():
            if value is None or value == "":
                alert_data[key] = "（未提供）"

        return template.format(**alert_data)

    def generate_summary(
        self,
        alerts: list,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None,
    ) -> str:
        """
        生成每日设备安全简报

        Args:
            alerts: 告警列表
            period_start: 统计周期开始时间
            period_end: 统计周期结束时间

        Returns:
            简报文本
        """
        template = self.load_template("summary")

        # 统计
        total = len(alerts)
        high_count = sum(1 for a in alerts if a.severity.lower() in ["high", "critical"])
        medium_count = sum(1 for a in alerts if a.severity.lower() == "medium")
        low_count = sum(1 for a in alerts if a.severity.lower() == "low")

        # 涉及设备去重
        affected_devices = len(set(a.device_mac for a in alerts))

        # 格式化告警列表
        key_alerts_lines = []
        critical_alerts = [a for a in alerts if a.severity.lower() == "critical"]
        high_alerts = [a for a in alerts if a.severity.lower() == "high"]

        if critical_alerts:
            key_alerts_lines.append("【高危告警】")
            for a in critical_alerts[:5]:  # 最多显示5条
                key_alerts_lines.append(f"  - {a.device_mac}: {a.description[:50]}...")
            if len(critical_alerts) > 5:
                key_alerts_lines.append(f"  ... 还有 {len(critical_alerts) - 5} 条高危告警")

        if high_alerts:
            key_alerts_lines.append("【中危告警】")
            for a in high_alerts[:5]:
                key_alerts_lines.append(f"  - {a.device_mac}: {a.description[:50]}...")
            if len(high_alerts) > 5:
                key_alerts_lines.append(f"  ... 还有 {len(high_alerts) - 5} 条中危告警")

        if not key_alerts_lines:
            key_alerts_lines.append("  （无高危/中危告警，系统运行正常）")

        now = datetime.now()
        return template.format(
            report_time=now.strftime("%Y-%m-%d %H:%M:%S"),
            period_start=(period_start or now).strftime("%Y-%m-%d %H:%M:%S"),
            period_end=(period_end or now).strftime("%Y-%m-%d %H:%M:%S"),
            total_alerts=total,
            high_count=high_count,
            medium_count=medium_count,
            low_count=low_count,
            affected_devices=affected_devices,
            key_alerts="\n".join(key_alerts_lines),
            system_status="正常" if total == 0 else "需关注",
        )

    def export_to_json(self, alert: AnomalyAlert) -> str:
        """
        导出告警为JSON格式

        Args:
            alert: 告警对象

        Returns:
            JSON字符串
        """
        return json.dumps(self.generate_alert(alert), ensure_ascii=False, indent=2)


def create_generator(template_dir: str = "templates") -> AlertGenerator:
    """
    创建告警生成器（工厂函数）

    Args:
        template_dir: 模板目录

    Returns:
        配置好的告警生成器
    """
    return AlertGenerator(template_dir=template_dir)


if __name__ == "__main__":
    # 演示用法
    from models import FlowFeature

    # 创建示例告警
    sample_features = FlowFeature(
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

    sample_alert = AnomalyAlert(
        device_mac="AA:BB:CC:DD:EE:FF",
        alert_type="isolation_forest",
        severity="high",
        score=0.85,
        description="检测到设备存在异常连接行为，连接数远超正常基线",
        recommendation=None,  # 使用默认推荐
        features=sample_features,
    )

    generator = create_generator()

    print("=== 工单格式 ===")
    print(generator.format_workorder(sample_alert))

    print("\n=== JSON格式 ===")
    print(generator.export_to_json(sample_alert))

    print("\n=== 告警汇总 ===")
    print(generator.generate_summary([sample_alert]))