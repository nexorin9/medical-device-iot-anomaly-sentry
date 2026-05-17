"""
特征构建器

将流量记录列表转换为 FlowFeature 特征向量
"""

import math
from typing import Dict, List, Optional
from collections import defaultdict

from models import FlowFeature
from aggregator import FlowRecord, SlidingWindowAggregator


def build_features(flows: List[FlowRecord], device_mac: str) -> FlowFeature:
    """
    从流量记录列表构建特征向量

    Args:
        flows: 流量记录列表
        device_mac: 设备MAC地址

    Returns:
        FlowFeature 特征向量
    """
    if not flows:
        return FlowFeature(device_mac=device_mac)

    # 基础统计
    conn_count = len(flows)
    byte_total = sum(f.bytes for f in flows)
    pkt_total = sum(f.packets for f in flows)

    # 连接时长统计
    durations = [f.duration for f in flows if f.duration > 0]
    mean_conn_duration = sum(durations) / len(durations) if durations else 0.0

    # SYN计数
    syn_count = sum(1 for f in flows if f.flags and "SYN" in f.flags.upper())

    # 错误率
    error_flags = ["RST", "FIN", "ERR", "REJ"]
    error_count = sum(1 for f in flows if f.flags and any(ef in f.flags.upper() for ef in error_flags))
    error_rate = error_count / conn_count if conn_count > 0 else 0.0

    # 目标端口熵
    dst_ports = [f.port for f in flows]
    dst_port_entropy = _compute_entropy(dst_ports)

    # DNS查询次数（预留，需要应用层解析）
    dns_query_count = 0

    # 衍生特征
    bytes_per_conn = byte_total / conn_count if conn_count > 0 else 0.0
    pkts_per_conn = pkt_total / conn_count if conn_count > 0 else 0.0
    syn_ratio = syn_count / conn_count if conn_count > 0 else 0.0

    return FlowFeature(
        device_mac=device_mac,
        conn_count=conn_count,
        byte_total=byte_total,
        pkts_total=pkt_total,
        mean_conn_duration=mean_conn_duration,
        dns_query_count=dns_query_count,
        syn_count=syn_count,
        error_rate=error_rate,
        dst_port_entropy=dst_port_entropy,
        bytes_per_conn=bytes_per_conn,
        pkts_per_conn=pkts_per_conn,
        syn_ratio=syn_ratio,
    )


def _compute_entropy(values: List[int]) -> float:
    """
    计算香农熵（归一化）

    Args:
        values: 值列表

    Returns:
        归一化熵值 [0, 1]
    """
    if not values:
        return 0.0

    # 统计频率
    freq: Dict[int, int] = defaultdict(int)
    for v in values:
        freq[v] += 1

    total = len(values)
    entropy = 0.0
    for count in freq.values():
        if count > 0:
            p = count / total
            entropy -= p * math.log2(p)

    # 归一化
    n = len(freq)
    if n > 1:
        max_entropy = math.log2(n)
        entropy = entropy / max_entropy

    return entropy


def aggregate_features(features: List[FlowFeature]) -> FlowFeature:
    """
    聚合多个时间窗口的特征（用于批量处理）

    Args:
        features: FlowFeature 列表

    Returns:
        聚合后的特征（取平均）
    """
    if not features:
        return FlowFeature(device_mac="")

    n = len(features)
    return FlowFeature(
        device_mac=features[0].device_mac,
        conn_count=sum(f.conn_count for f in features) // n,
        byte_total=sum(f.byte_total for f in features) // n,
        pkts_total=sum(f.pkts_total for f in features) // n,
        mean_conn_duration=sum(f.mean_conn_duration for f in features) / n,
        dns_query_count=sum(f.dns_query_count for f in features) // n,
        syn_count=sum(f.syn_count for f in features) // n,
        error_rate=sum(f.error_rate for f in features) / n,
        dst_port_entropy=sum(f.dst_port_entropy for f in features) / n,
        bytes_per_conn=sum(f.bytes_per_conn for f in features) / n,
        pkts_per_conn=sum(f.pkts_per_conn for f in features) / n,
        syn_ratio=sum(f.syn_ratio for f in features) / n,
    )


class FeatureBuilder:
    """
    特征构建器类（面向对象接口）

    支持增量构建和批量构建
    """

    def __init__(self, window_seconds: int = 300):
        self.window_seconds = window_seconds
        self._aggregator = SlidingWindowAggregator(window_seconds=window_seconds)

    def add_flow(self, flow: FlowRecord) -> None:
        """添加单条流量记录"""
        self._aggregator.add_flow(flow)

    def add_flow_from_dict(self, flow_dict: dict) -> None:
        """从字典添加流量记录"""
        self._aggregator.add_flow_from_dict(flow_dict)

    def get_features(self, device_mac: str) -> Optional[FlowFeature]:
        """获取设备当前特征"""
        return self._aggregator.get_features(device_mac)

    def get_all_features(self) -> Dict[str, FlowFeature]:
        """获取所有设备的当前特征"""
        result = {}
        for mac in self._aggregator.get_all_device_macs():
            feature = self._aggregator.get_features(mac)
            if feature:
                result[mac] = feature
        return result

    def build_from_flows(self, flows: List[FlowRecord], device_mac: str) -> FlowFeature:
        """从流量记录列表构建特征"""
        return build_features(flows, device_mac)

    def clear(self) -> None:
        """清除所有数据"""
        self._aggregator.clear_all()