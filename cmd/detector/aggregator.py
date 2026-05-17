"""
滑动时间窗口特征聚合器

将 FlowRecord 流数据聚合为设备级别特征向量
"""

import time
import math
from collections import defaultdict, deque
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from models import FlowFeature


@dataclass
class FlowRecord:
    """流量记录（来自采集器）"""
    src_mac: str
    dst_mac: str
    src_ip: str
    dst_ip: str
    port: int
    bytes: int
    packets: int
    duration: float  # 秒
    timestamp: float  # Unix时间戳
    protocol: str = "TCP"
    flags: Optional[str] = None  # TCP标志


class SlidingWindowAggregator:
    """
    滑动时间窗口聚合器

    维护每个设备的流量记录窗口，按时间窗口聚合计算特征
    """

    def __init__(self, window_seconds: int = 300):
        """
        Args:
            window_seconds: 时间窗口大小（秒），默认5分钟
        """
        self.window_seconds = window_seconds
        # device_mac -> deque of FlowRecord
        self._device_flows: Dict[str, deque] = defaultdict(lambda: deque(maxlen=10000))
        # device_mac -> last cleanup timestamp
        self._last_cleanup: Dict[str, float] = defaultdict(lambda: 0.0)

    def add_flow(self, flow: FlowRecord) -> None:
        """
        添加一条流量记录

        Args:
            flow: 流量记录
        """
        device_mac = flow.src_mac
        self._device_flows[device_mac].append(flow)

        # 每1000条记录或每60秒清理一次过期数据
        current_time = time.time()
        if len(self._device_flows[device_mac]) > 1000 or \
           current_time - self._last_cleanup[device_mac] > 60:
            self._cleanup_expired(device_mac, current_time)
            self._last_cleanup[device_mac] = current_time

    def add_flow_from_dict(self, flow_dict: dict) -> None:
        """从字典添加流量记录（兼容JSON输入）"""
        flow = FlowRecord(
            src_mac=flow_dict["src_mac"],
            dst_mac=flow_dict.get("dst_mac", ""),
            src_ip=flow_dict.get("src_ip", ""),
            dst_ip=flow_dict.get("dst_ip", ""),
            port=flow_dict.get("port", 0),
            bytes=flow_dict.get("bytes", 0),
            packets=flow_dict.get("packets", 0),
            duration=flow_dict.get("duration", 0.0),
            timestamp=flow_dict.get("timestamp", time.time()),
            protocol=flow_dict.get("protocol", "TCP"),
            flags=flow_dict.get("flags"),
        )
        self.add_flow(flow)

    def _cleanup_expired(self, device_mac: str, current_time: float) -> None:
        """清理过期记录"""
        cutoff_time = current_time - self.window_seconds
        flows = self._device_flows[device_mac]

        # 移除早于cutoff_time的记录
        while flows and flows[0].timestamp < cutoff_time:
            flows.popleft()

    def get_features(self, device_mac: str, window_seconds: Optional[int] = None) -> Optional[FlowFeature]:
        """
        获取设备的聚合特征

        Args:
            device_mac: 设备MAC地址
            window_seconds: 可选，覆盖默认窗口大小

        Returns:
            FlowFeature 或 None（若无数据）
        """
        window = window_seconds or self.window_seconds
        cutoff_time = time.time() - window

        flows = self._device_flows.get(device_mac, deque())
        # 过滤时间窗口内的记录
        window_flows = [f for f in flows if f.timestamp >= cutoff_time]

        if not window_flows:
            return None

        return self._compute_stats(device_mac, window_flows)

    def _compute_stats(self, device_mac: str, flows: List[FlowRecord]) -> FlowFeature:
        """
        计算统计特征

        Args:
            device_mac: 设备MAC
            flows: 流量记录列表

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

        # SYN计数（反映连接尝试）
        syn_count = sum(1 for f in flows if f.flags and "SYN" in f.flags.upper())

        # 错误率（通过flags检测）
        error_flags = ["RST", "FIN", "ERR", "REJ"]
        error_count = sum(1 for f in flows if f.flags and any(ef in f.flags.upper() for ef in error_flags))
        error_rate = error_count / conn_count if conn_count > 0 else 0.0

        # 目标端口熵（香农熵）
        dst_ports = [f.port for f in flows]
        dst_port_entropy = self._shannon_entropy(dst_ports)

        # 衍生特征
        bytes_per_conn = byte_total / conn_count if conn_count > 0 else 0.0
        pkts_per_conn = pkt_total / conn_count if conn_count > 0 else 0.0
        syn_ratio = syn_count / conn_count if conn_count > 0 else 0.0

        return FlowFeature(
            device_mac=device_mac,
            timestamp=datetime.now(),
            conn_count=conn_count,
            byte_total=byte_total,
            pkts_total=pkt_total,
            mean_conn_duration=mean_conn_duration,
            dns_query_count=0,  # DNS检测需要应用层解析，这里预留
            syn_count=syn_count,
            error_rate=error_rate,
            dst_port_entropy=dst_port_entropy,
            bytes_per_conn=bytes_per_conn,
            pkts_per_conn=pkts_per_conn,
            syn_ratio=syn_ratio,
        )

    def _shannon_entropy(self, values: List[int]) -> float:
        """
        计算香农熵

        Args:
            values: 值列表

        Returns:
            熵值（0表示所有值相同，越高表示越分散）
        """
        if not values:
            return 0.0

        # 统计每个值的频率
        freq: Dict[int, int] = defaultdict(int)
        for v in values:
            freq[v] += 1

        # 计算熵
        total = len(values)
        entropy = 0.0
        for count in freq.values():
            if count > 0:
                p = count / total
                entropy -= p * math.log2(p)

        # 归一化到 [0, 1]（最大熵为log2(n)，当每个值都不同）
        n = len(freq)
        if n > 1:
            max_entropy = math.log2(n)
            entropy = entropy / max_entropy

        return entropy

    def get_all_device_macs(self) -> List[str]:
        """获取所有已有数据的设备MAC"""
        return list(self._device_flows.keys())

    def get_flow_count(self, device_mac: str) -> int:
        """获取设备的流量记录数"""
        return len(self._device_flows.get(device_mac, deque()))

    def clear_device(self, device_mac: str) -> None:
        """清除设备的流量数据"""
        if device_mac in self._device_flows:
            self._device_flows[device_mac].clear()

    def clear_all(self) -> None:
        """清除所有数据"""
        self._device_flows.clear()
        self._last_cleanup.clear()