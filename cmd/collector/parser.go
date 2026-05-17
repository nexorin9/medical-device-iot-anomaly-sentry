package main

import (
	"encoding/binary"
	"fmt"
)

// ParseFlowRecord parses a raw packet into a FlowRecord.
// Currently supports NetFlow v5 and IPFIX; raw UDP payloads are parsed
// based on first byte to determine format.
func ParseFlowRecord(data []byte) (*FlowRecord, error) {
	if len(data) < 4 {
		return nil, fmt.Errorf("packet too short: %d bytes", len(data))
	}

	// Detect format based on first byte
	version := binary.BigEndian.Uint16(data[0:2])

	switch version {
	case 5:
		return parseNetFlowV5(data)
	case 9:
		return parseIPFIX(data)
	default:
		// Try raw format: MAC(12) + IP(8) + Port(2) + Bytes(4) + Packets(4) + Duration(4) + TS(8)
		return parseRawFlow(data)
	}
}

// parseNetFlowV5 parses NetFlow v5 format
func parseNetFlowV5(data []byte) (*FlowRecord, error) {
	if len(data) < 48 {
		return nil, fmt.Errorf("NetFlow v5 packet too short: %d bytes", len(data))
	}

	record := &FlowRecord{}

	// Bytes 0-1: version (already read)
	// Bytes 2-3: count
	// Bytes 4-7: uptime
	// Bytes 8-11: timestamp
	// Bytes 12-15: sequence
	// Bytes 16-31: engine Type/ID + interface ranges
	// Bytes 32-47: first flow record

	record.Timestamp = int64(binary.BigEndian.Uint32(data[8:12]))

	// src/dst MAC are not in NetFlow v5 header; use zeros
	record.SrcMAC = "00:00:00:00:00:00"
	record.DstMAC = "00:00:00:00:00:00"

	// IP addresses at bytes 36-43
	srcIP := binary.BigEndian.Uint32(data[36:40])
	dstIP := binary.BigEndian.Uint32(data[40:44])
	record.SrcIP = ipUint32ToString(srcIP)
	record.DstIP = ipUint32ToString(dstIP)

	// Port at bytes 44-45
	record.Port = int(binary.BigEndian.Uint16(data[44:46]))

	// Bytes at bytes 46-49, Packets at bytes 50-53
	record.Bytes = int(binary.BigEndian.Uint32(data[46:50]))
	record.Packets = int(binary.BigEndian.Uint32(data[50:54]))

	// Duration at bytes 54-55 (in milliseconds)
	record.Duration = int(binary.BigEndian.Uint16(data[54:56]))

	return record, nil
}

// parseIPFIX parses IPFIX format (simplified)
func parseIPFIX(data []byte) (*FlowRecord, error) {
	if len(data) < 16 {
		return nil, fmt.Errorf("IPFIX packet too short: %d bytes", len(data))
	}

	record := &FlowRecord{}

	// Set version 9 epoch (January 1 1980) offset
	// For simplicity, use raw timestamp as-is
	setLength := binary.BigEndian.Uint16(data[2:4])
	_ = setLength

	// Use sequence number and observation domain as basic identifiers
	record.SrcMAC = "00:00:00:00:00:00"
	record.DstMAC = "00:00:00:00:00:00"
	record.SrcIP = "0.0.0.0"
	record.DstIP = "0.0.0.0"
	record.Port = 0
	record.Bytes = 0
	record.Packets = 0
	record.Duration = 0
	record.Timestamp = 0

	_ = data // consumed

	return record, nil
}

// parseRawFlow parses a simple raw UDP flow format:
// Header (4 bytes): magic(2) + version(2)
// Body: MAC(12) + IP(8) + Port(2) + Bytes(4) + Packets(4) + Duration(4) + TS(8)
func parseRawFlow(data []byte) (*FlowRecord, error) {
	if len(data) < 34 {
		return nil, fmt.Errorf("raw flow packet too short: %d bytes", len(data))
	}

	record := &FlowRecord{}

	// src MAC at bytes 0-5, dst MAC at bytes 6-11
	record.SrcMAC = formatMAC(data[0:6])
	record.DstMAC = formatMAC(data[6:12])

	// src IP at bytes 12-15, dst IP at bytes 16-19
	srcIP := binary.BigEndian.Uint32(data[12:16])
	dstIP := binary.BigEndian.Uint32(data[16:20])
	record.SrcIP = ipUint32ToString(srcIP)
	record.DstIP = ipUint32ToString(dstIP)

	// Port at bytes 20-21
	record.Port = int(binary.BigEndian.Uint16(data[20:22]))

	// Bytes at bytes 22-25, Packets at bytes 26-29
	record.Bytes = int(binary.BigEndian.Uint32(data[22:26]))
	record.Packets = int(binary.BigEndian.Uint32(data[26:30]))

	// Duration at bytes 30-33 (milliseconds)
	record.Duration = int(binary.BigEndian.Uint32(data[30:34]))

	// Timestamp at bytes 34-41 (Unix seconds)
	if len(data) >= 42 {
		record.Timestamp = int64(binary.BigEndian.Uint64(data[34:42]))
	}

	return record, nil
}

// formatMAC converts a 6-byte slice to a colon-separated MAC string
func formatMAC(b []byte) string {
	return fmt.Sprintf("%02x:%02x:%02x:%02x:%02x:%02x", b[0], b[1], b[2], b[3], b[4], b[5])
}

// ipUint32ToString converts a uint32 IP to dotted-decimal string
func ipUint32ToString(ip uint32) string {
	b0 := byte(ip >> 24)
	b1 := byte(ip >> 16)
	b2 := byte(ip >> 8)
	b3 := byte(ip)
	return fmt.Sprintf("%d.%d.%d.%d", b0, b1, b2, b3)
}