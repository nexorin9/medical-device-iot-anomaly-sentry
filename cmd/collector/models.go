package main

import (
	"encoding/json"
	"time"
)

// FlowRecord represents a network flow record from a medical device
type FlowRecord struct {
	SrcMAC    string `json:"src_mac"`
	DstMAC    string `json:"dst_mac"`
	SrcIP     string `json:"src_ip"`
	DstIP     string `json:"dst_ip"`
	Port      int    `json:"port"`
	Bytes     int    `json:"bytes"`
	Packets   int    `json:"packets"`
	Duration  int    `json:"duration_ms"` // milliseconds
	Timestamp int64  `json:"timestamp"`
}

// ToJSON serializes the FlowRecord to JSON
func (f *FlowRecord) ToJSON() ([]byte, error) {
	return json.Marshal(f)
}

// ToJSONString converts FlowRecord to a JSON string
func (f *FlowRecord) ToJSONString() string {
	data, _ := json.Marshal(f)
	return string(data)
}

// TimestampTime returns the timestamp as a time.Time
func (f *FlowRecord) TimestampTime() time.Time {
	return time.Unix(f.Timestamp, 0)
}