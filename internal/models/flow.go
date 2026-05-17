package models

import "time"

// FlowRecord 流量记录模型
type FlowRecord struct {
	SrcMAC    string    `json:"src_mac"`
	DstMAC    string    `json:"dst_mac"`
	SrcIP     string    `json:"src_ip"`
	DstIP     string    `json:"dst_ip"`
	Port      uint16    `json:"port"`
	Bytes     uint64    `json:"bytes"`
	Packets   uint64    `json:"packets"`
	Duration  float64   `json:"duration"`
	Timestamp time.Time `json:"timestamp"`
}