"""
滑动窗口聚合器测试
"""

import time
import pytest
from aggregator import FlowRecord, SlidingWindowAggregator


class TestSlidingWindowAggregator:
    """测试滑动窗口聚合器"""

    def test_add_flow_single_device(self):
        """测试单设备添加流量"""
        agg = SlidingWindowAggregator(window_seconds=300)
        flow = FlowRecord(
            src_mac="AA:BB:CC:DD:EE:01",
            dst_mac="FF:FF:FF:FF:FF:FF",
            src_ip="192.168.1.100",
            dst_ip="192.168.1.1",
            port=80,
            bytes=1024,
            packets=10,
            duration=1.5,
            timestamp=time.time(),
            protocol="TCP",
            flags="SYN",
        )
        agg.add_flow(flow)
        assert agg.get_flow_count("AA:BB:CC:DD:EE:01") == 1

    def test_add_flow_multiple_devices(self):
        """测试多设备流量"""
        agg = SlidingWindowAggregator(window_seconds=300)
        for i in range(3):
            flow = FlowRecord(
                src_mac=f"AA:BB:CC:DD:EE:0{i}",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip=f"192.168.1.{100+i}",
                dst_ip="192.168.1.1",
                port=80,
                bytes=1024,
                packets=10,
                duration=1.5,
                timestamp=time.time(),
                protocol="TCP",
                flags="SYN",
            )
            agg.add_flow(flow)

        assert len(agg.get_all_device_macs()) == 3

    def test_get_features_returns_none_for_unknown_device(self):
        """测试未知设备返回None"""
        agg = SlidingWindowAggregator(window_seconds=300)
        result = agg.get_features("UNKNOWN:00:00:00:00:00:00")
        assert result is None

    def test_get_features_with_single_flow(self):
        """测试单条流量记录的特征提取"""
        agg = SlidingWindowAggregator(window_seconds=300)
        current_time = time.time()
        flow = FlowRecord(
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
        agg.add_flow(flow)
        result = agg.get_features("AA:BB:CC:DD:EE:01")

        assert result is not None
        assert result.device_mac == "AA:BB:CC:DD:EE:01"
        assert result.conn_count == 1
        assert result.byte_total == 1024
        assert result.pkts_total == 10
        assert result.mean_conn_duration == 2.0

    def test_get_features_with_multiple_flows(self):
        """测试多条流量记录的特征聚合"""
        agg = SlidingWindowAggregator(window_seconds=300)
        current_time = time.time()

        for i in range(5):
            flow = FlowRecord(
                src_mac="AA:BB:CC:DD:EE:01",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip="192.168.1.100",
                dst_ip=f"192.168.1.{i+1}",
                port=80 + i,
                bytes=1024 * (i + 1),
                packets=10 * (i + 1),
                duration=1.0 + i * 0.5,
                timestamp=current_time - i,
                protocol="TCP",
                flags="SYN,ACK",
            )
            agg.add_flow(flow)

        result = agg.get_features("AA:BB:CC:DD:EE:01")
        assert result is not None
        assert result.conn_count == 5
        assert result.byte_total == 1024 * (1 + 2 + 3 + 4 + 5)
        assert result.pkts_total == 10 * (1 + 2 + 3 + 4 + 5)

    def test_window_expiration(self):
        """测试时间窗口过期"""
        agg = SlidingWindowAggregator(window_seconds=5)  # 5秒窗口
        current_time = time.time()

        # 添加旧流量
        old_flow = FlowRecord(
            src_mac="AA:BB:CC:DD:EE:01",
            dst_mac="FF:FF:FF:FF:FF:FF",
            src_ip="192.168.1.100",
            dst_ip="192.168.1.1",
            port=80,
            bytes=1024,
            packets=10,
            duration=1.0,
            timestamp=current_time - 10,  # 10秒前（已过期）
            protocol="TCP",
            flags="SYN",
        )
        agg.add_flow(old_flow)

        # 添加新流量
        new_flow = FlowRecord(
            src_mac="AA:BB:CC:DD:EE:01",
            dst_mac="FF:FF:FF:FF:FF:FF",
            src_ip="192.168.1.100",
            dst_ip="192.168.1.2",
            port=80,
            bytes=2048,
            packets=20,
            duration=2.0,
            timestamp=current_time,
            protocol="TCP",
            flags="SYN,ACK",
        )
        agg.add_flow(new_flow)

        # 清理过期数据
        agg._cleanup_expired("AA:BB:CC:DD:EE:01", current_time)

        # 只应保留新流量
        result = agg.get_features("AA:BB:CC:DD:EE:01")
        assert result is not None
        assert result.conn_count == 1
        assert result.byte_total == 2048

    def test_syn_count_calculation(self):
        """测试SYN计数"""
        agg = SlidingWindowAggregator(window_seconds=300)
        current_time = time.time()

        flows = [
            FlowRecord(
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
                flags="SYN" if i % 2 == 0 else "ACK",
            )
            for i in range(6)
        ]

        for flow in flows:
            agg.add_flow(flow)

        result = agg.get_features("AA:BB:CC:DD:EE:01")
        assert result is not None
        assert result.syn_count == 3  # 偶数索引的为SYN

    def test_error_rate_calculation(self):
        """测试错误率计算"""
        agg = SlidingWindowAggregator(window_seconds=300)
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
                flags="RST" if i == 2 else "ACK",  # 1个RST
            )
            for i in range(4)
        ]

        for flow in flows:
            agg.add_flow(flow)

        result = agg.get_features("AA:BB:CC:DD:EE:01")
        assert result is not None
        assert result.error_rate == 0.25  # 1/4

    def test_add_flow_from_dict(self):
        """测试从字典添加流量"""
        agg = SlidingWindowAggregator(window_seconds=300)
        flow_dict = {
            "src_mac": "AA:BB:CC:DD:EE:01",
            "dst_mac": "FF:FF:FF:FF:FF:FF",
            "src_ip": "192.168.1.100",
            "dst_ip": "192.168.1.1",
            "port": 80,
            "bytes": 1024,
            "packets": 10,
            "duration": 1.5,
            "timestamp": time.time(),
            "protocol": "TCP",
            "flags": "SYN",
        }
        agg.add_flow_from_dict(flow_dict)

        assert agg.get_flow_count("AA:BB:CC:DD:EE:01") == 1

    def test_clear_device(self):
        """测试清除设备数据"""
        agg = SlidingWindowAggregator(window_seconds=300)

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
        agg.add_flow(flow)
        agg.clear_device("AA:BB:CC:DD:EE:01")

        assert agg.get_flow_count("AA:BB:CC:DD:EE:01") == 0

    def test_clear_all(self):
        """测试清除所有数据"""
        agg = SlidingWindowAggregator(window_seconds=300)

        for i in range(3):
            flow = FlowRecord(
                src_mac=f"AA:BB:CC:DD:EE:0{i}",
                dst_mac="FF:FF:FF:FF:FF:FF",
                src_ip=f"192.168.1.{100+i}",
                dst_ip="192.168.1.1",
                port=80,
                bytes=1024,
                packets=10,
                duration=1.0,
                timestamp=time.time(),
                protocol="TCP",
                flags="SYN",
            )
            agg.add_flow(flow)

        agg.clear_all()
        assert len(agg.get_all_device_macs()) == 0


class TestShannonEntropy:
    """测试香农熵计算"""

    def test_entropy_single_value(self):
        """测试单一值熵为0"""
        agg = SlidingWindowAggregator(window_seconds=300)
        entropy = agg._shannon_entropy([80, 80, 80, 80])
        assert entropy == 0.0

    def test_entropy_uniform_distribution(self):
        """测试均匀分布熵"""
        agg = SlidingWindowAggregator(window_seconds=300)
        values = [80, 443, 8080, 3306]  # 4个不同端口
        entropy = agg._shannon_entropy(values)
        assert entropy == 1.0  # 归一化后应为1.0

    def test_entropy_mixed_distribution(self):
        """测试混合分布熵"""
        agg = SlidingWindowAggregator(window_seconds=300)
        values = [80, 80, 443, 8080]  # 80出现2次，其他各1次
        entropy = agg._shannon_entropy(values)
        assert 0.0 < entropy < 1.0

    def test_entropy_empty_list(self):
        """测试空列表"""
        agg = SlidingWindowAggregator(window_seconds=300)
        entropy = agg._shannon_entropy([])
        assert entropy == 0.0

    def test_entropy_dst_port_entropy_in_features(self):
        """测试特征中的端口熵计算"""
        agg = SlidingWindowAggregator(window_seconds=300)
        current_time = time.time()

        # 添加多个目标端口的流量
        for port in [80, 443, 8080, 3306, 80, 443]:
            flow = FlowRecord(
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
            agg.add_flow(flow)

        result = agg.get_features("AA:BB:CC:DD:EE:01")
        assert result is not None
        assert result.dst_port_entropy > 0.0
        assert result.dst_port_entropy <= 1.0