"""
特征构建器测试
"""

import time
import pytest
from aggregator import FlowRecord
from feature_builder import build_features, _compute_entropy, aggregate_features, FeatureBuilder


class TestBuildFeatures:
    """测试特征构建"""

    def test_build_features_empty_flows(self):
        """测试空流量列表"""
        result = build_features([], "AA:BB:CC:DD:EE:01")
        assert result.device_mac == "AA:BB:CC:DD:EE:01"
        assert result.conn_count == 0

    def test_build_features_single_flow(self):
        """测试单条流量"""
        current_time = time.time()
        flows = [
            FlowRecord(
                src_mac="AA:BB:CC:DD:EE:01",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip="192.168.1.100",
                dst_ip="192.168.1.1",
                port=80,
                bytes=1024,
                packets=10,
                duration=2.0,
                timestamp=current_time,
                protocol="TCP",
                flags="SYN,ACK",
            )
        ]
        result = build_features(flows, "AA:BB:CC:DD:EE:01")

        assert result.device_mac == "AA:BB:CC:DD:EE:01"
        assert result.conn_count == 1
        assert result.byte_total == 1024
        assert result.pkts_total == 10
        assert result.mean_conn_duration == 2.0

    def test_build_features_multiple_flows(self):
        """测试多条流量聚合"""
        current_time = time.time()
        flows = [
            FlowRecord(
                src_mac="AA:BB:CC:DD:EE:01",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip="192.168.1.100",
                dst_ip=f"192.168.1.{i+1}",
                port=80,
                bytes=1024 * (i + 1),
                packets=10 * (i + 1),
                duration=1.0 + i * 0.5,
                timestamp=current_time - i,
                protocol="TCP",
                flags="ACK",
            )
            for i in range(3)
        ]
        result = build_features(flows, "AA:BB:CC:DD:EE:01")

        assert result.conn_count == 3
        assert result.byte_total == 1024 * (1 + 2 + 3)
        assert result.pkts_total == 10 * (1 + 2 + 3)
        assert result.mean_conn_duration == (1.0 + 1.5 + 2.0) / 3

    def test_build_features_syn_count(self):
        """测试SYN计数"""
        current_time = time.time()
        flows = [
            FlowRecord(
                src_mac="AA:BB:CC:DD:EE:01",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip="192.168.1.100",
                dst_ip="192.168.1.1",
                port=80,
                bytes=1024,
                packets=10,
                duration=1.0,
                timestamp=current_time - i,
                protocol="TCP",
                flags="SYN" if i % 2 == 0 else "ACK",
            )
            for i in range(4)
        ]
        result = build_features(flows, "AA:BB:CC:DD:EE:01")

        assert result.syn_count == 2
        assert result.syn_ratio == 0.5

    def test_build_features_error_rate(self):
        """测试错误率计算"""
        current_time = time.time()
        flows = [
            FlowRecord(
                src_mac="AA:BB:CC:DD:EE:01",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip="192.168.1.100",
                dst_ip="192.168.1.1",
                port=80,
                bytes=1024,
                packets=10,
                duration=1.0,
                timestamp=current_time - i,
                protocol="TCP",
                flags="RST" if i == 1 else "ACK",
            )
            for i in range(4)
        ]
        result = build_features(flows, "AA:BB:CC:DD:EE:01")

        assert result.error_rate == 0.25

    def test_build_features_bytes_per_conn(self):
        """测试每连接字节数"""
        current_time = time.time()
        flows = [
            FlowRecord(
                src_mac="AA:BB:CC:DD:EE:01",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip="192.168.1.100",
                dst_ip="192.168.1.1",
                port=80,
                bytes=2048,
                packets=20,
                duration=1.0,
                timestamp=current_time,
                protocol="TCP",
                flags="ACK",
            )
        ]
        result = build_features(flows, "AA:BB:CC:DD:EE:01")

        assert result.bytes_per_conn == 2048.0
        assert result.pkts_per_conn == 20.0

    def test_build_features_dst_port_entropy(self):
        """测试目标端口熵"""
        current_time = time.time()
        flows = [
            FlowRecord(
                src_mac="AA:BB:CC:DD:EE:01",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip="192.168.1.100",
                dst_ip="192.168.1.1",
                port=port,
                bytes=1024,
                packets=10,
                duration=1.0,
                timestamp=current_time,
                protocol="TCP",
                flags="ACK",
            )
            for port in [80, 443, 8080, 3306]  # 4个不同端口
        ]
        result = build_features(flows, "AA:BB:CC:DD:EE:01")

        assert result.dst_port_entropy == 1.0  # 均匀分布


class TestComputeEntropy:
    """测试熵计算函数"""

    def test_entropy_single_value(self):
        """测试单一值熵为0"""
        assert _compute_entropy([80, 80, 80]) == 0.0

    def test_entropy_uniform(self):
        """测试均匀分布"""
        entropy = _compute_entropy([80, 443, 8080, 3306])
        assert entropy == 1.0

    def test_entropy_mixed(self):
        """测试混合分布"""
        entropy = _compute_entropy([80, 80, 443])
        assert 0.0 < entropy < 1.0

    def test_entropy_empty(self):
        """测试空列表"""
        assert _compute_entropy([]) == 0.0


class TestAggregateFeatures:
    """测试特征聚合"""

    def test_aggregate_features_empty(self):
        """测试空列表"""
        result = aggregate_features([])
        assert result.device_mac == ""

    def test_aggregate_features_single(self):
        """测试单特征"""
        from models import FlowFeature
        from datetime import datetime

        features = [
            FlowFeature(
                device_mac="AA:BB:CC:DD:EE:01",
                timestamp=datetime.now(),
                conn_count=10,
                byte_total=10240,
                pkts_total=100,
                mean_conn_duration=2.0,
                dns_query_count=5,
                syn_count=3,
                error_rate=0.1,
                dst_port_entropy=0.8,
                bytes_per_conn=1024.0,
                pkts_per_conn=10.0,
                syn_ratio=0.3,
            )
        ]
        result = aggregate_features(features)
        assert result.device_mac == "AA:BB:CC:DD:EE:01"
        assert result.conn_count == 10

    def test_aggregate_features_multiple(self):
        """测试多特征平均"""
        from models import FlowFeature
        from datetime import datetime

        features = [
            FlowFeature(
                device_mac="AA:BB:CC:DD:EE:01",
                timestamp=datetime.now(),
                conn_count=10,
                byte_total=1000,
                pkts_total=100,
                mean_conn_duration=1.0,
                dns_query_count=2,
                syn_count=1,
                error_rate=0.0,
                dst_port_entropy=0.5,
                bytes_per_conn=100.0,
                pkts_per_conn=10.0,
                syn_ratio=0.1,
            ),
            FlowFeature(
                device_mac="AA:BB:CC:DD:EE:01",
                timestamp=datetime.now(),
                conn_count=20,
                byte_total=2000,
                pkts_total=200,
                mean_conn_duration=2.0,
                dns_query_count=4,
                syn_count=2,
                error_rate=0.2,
                dst_port_entropy=1.0,
                bytes_per_conn=100.0,
                pkts_per_conn=10.0,
                syn_ratio=0.1,
            ),
        ]
        result = aggregate_features(features)

        assert result.conn_count == 15  # 整数除法 (10+20)//2
        assert result.byte_total == 1500  # (1000+2000)//2
        assert result.mean_conn_duration == 1.5  # (1.0+2.0)/2
        assert result.dst_port_entropy == 0.75  # (0.5+1.0)/2


class TestFeatureBuilder:
    """测试FeatureBuilder类"""

    def test_feature_builder_init(self):
        """测试初始化"""
        fb = FeatureBuilder(window_seconds=300)
        assert fb.window_seconds == 300

    def test_feature_builder_add_flow(self):
        """测试添加流量"""
        fb = FeatureBuilder(window_seconds=300)
        flow = FlowRecord(
            src_mac="AA:BB:CC:DD:EE:01",
            dst_mac="FF:FF:FF:FF:FF:FF",
            src_ip="192.168.1.100",
            dst_ip="192.168.1.1",
            port=80,
            bytes=1024,
            packets=10,
            duration=1.0,
            timestamp=time.time(),
            protocol="TCP",
            flags="SYN",
        )
        fb.add_flow(flow)
        assert fb._aggregator.get_flow_count("AA:BB:CC:DD:EE:01") == 1

    def test_feature_builder_get_features(self):
        """测试获取特征"""
        fb = FeatureBuilder(window_seconds=300)
        current_time = time.time()

        for i in range(3):
            flow = FlowRecord(
                src_mac="AA:BB:CC:DD:EE:01",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip="192.168.1.100",
                dst_ip=f"192.168.1.{i+1}",
                port=80,
                bytes=1024,
                packets=10,
                duration=1.0,
                timestamp=current_time - i,
                protocol="TCP",
                flags="ACK",
            )
            fb.add_flow(flow)

        result = fb.get_features("AA:BB:CC:DD:EE:01")
        assert result is not None
        assert result.conn_count == 3

    def test_feature_builder_get_all_features(self):
        """测试获取所有设备特征"""
        fb = FeatureBuilder(window_seconds=300)
        current_time = time.time()

        for i in range(2):
            flow = FlowRecord(
                src_mac=f"AA:BB:CC:DD:EE:0{i}",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip=f"192.168.1.{100+i}",
                dst_ip="192.168.1.1",
                port=80,
                bytes=1024,
                packets=10,
                duration=1.0,
                timestamp=current_time,
                protocol="TCP",
                flags="ACK",
            )
            fb.add_flow(flow)

        result = fb.get_all_features()
        assert len(result) == 2

    def test_feature_builder_clear(self):
        """测试清除数据"""
        fb = FeatureBuilder(window_seconds=300)
        flow = FlowRecord(
            src_mac="AA:BB:CC:DD:EE:01",
            dst_mac="FF:FF:FF:FF:FF:FF",
            src_ip="192.168.1.100",
            dst_ip="192.168.1.1",
            port=80,
            bytes=1024,
            packets=10,
            duration=1.0,
            timestamp=time.time(),
            protocol="TCP",
            flags="SYN",
        )
        fb.add_flow(flow)
        fb.clear()

        assert fb._aggregator.get_flow_count("AA:BB:CC:DD:EE:01") == 0

    def test_feature_builder_build_from_flows(self):
        """测试从流量列表构建"""
        fb = FeatureBuilder(window_seconds=300)
        current_time = time.time()
        flows = [
            FlowRecord(
                src_mac="AA:BB:CC:DD:EE:01",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip="192.168.1.100",
                dst_ip="192.168.1.1",
                port=80,
                bytes=1024,
                packets=10,
                duration=2.0,
                timestamp=current_time,
                protocol="TCP",
                flags="ACK",
            )
        ]
        result = fb.build_from_flows(flows, "AA:BB:CC:DD:EE:01")

        assert result.conn_count == 1
        assert result.byte_total == 1024