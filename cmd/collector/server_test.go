package main

import (
	"bytes"
	"encoding/binary"
	"testing"
)

// TestParseFlowRecordValidRawFlow tests parsing a valid raw flow packet
func TestParseFlowRecordValidRawFlow(t *testing.T) {
	// Build a valid raw flow packet
	// Header: magic(2) + version(2)
	// Body: MAC(12) + IP(8) + Port(2) + Bytes(4) + Packets(4) + Duration(4) + TS(8) = 34 bytes minimum
	buf := new(bytes.Buffer)

	// Magic: 0xF10W (our raw format marker)
	binary.Write(buf, binary.BigEndian, uint16(0xF10W))
	// Version: 1
	binary.Write(buf, binary.BigEndian, uint16(1))

	// Src MAC: 00:11:22:33:44:55
	macSrc := []byte{0x00, 0x11, 0x22, 0x33, 0x44, 0x55}
	buf.Write(macSrc)

	// Dst MAC: aa:bb:cc:dd:ee:ff
	macDst := []byte{0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff}
	buf.Write(macDst)

	// Src IP: 192.168.1.100
	srcIP := uint32(0xC0A80164)
	binary.Write(buf, binary.BigEndian, srcIP)

	// Dst IP: 10.0.0.1
	dstIP := uint32(0x0A000001)
	binary.Write(buf, binary.BigEndian, dstIP)

	// Port: 8080
	binary.Write(buf, binary.BigEndian, uint16(8080))

	// Bytes: 1234
	binary.Write(buf, binary.BigEndian, uint32(1234))

	// Packets: 5
	binary.Write(buf, binary.BigEndian, uint32(5))

	// Duration: 100ms
	binary.Write(buf, binary.BigEndian, uint32(100))

	// Timestamp: 1700000000
	binary.Write(buf, binary.BigEndian, uint64(1700000000))

	record, err := ParseFlowRecord(buf.Bytes())
	if err != nil {
		t.Fatalf("Unexpected parse error: %v", err)
	}

	if record.SrcMAC != "00:11:22:33:44:55" {
		t.Errorf("Expected SrcMAC 00:11:22:33:44:55, got %s", record.SrcMAC)
	}
	if record.DstMAC != "aa:bb:cc:dd:ee:ff" {
		t.Errorf("Expected DstMAC aa:bb:cc:dd:ee:ff, got %s", record.DstMAC)
	}
	if record.SrcIP != "192.168.1.100" {
		t.Errorf("Expected SrcIP 192.168.1.100, got %s", record.SrcIP)
	}
	if record.DstIP != "10.0.0.1" {
		t.Errorf("Expected DstIP 10.0.0.1, got %s", record.DstIP)
	}
	if record.Port != 8080 {
		t.Errorf("Expected Port 8080, got %d", record.Port)
	}
	if record.Bytes != 1234 {
		t.Errorf("Expected Bytes 1234, got %d", record.Bytes)
	}
	if record.Packets != 5 {
		t.Errorf("Expected Packets 5, got %d", record.Packets)
	}
	if record.Duration != 100 {
		t.Errorf("Expected Duration 100, got %d", record.Duration)
	}
	if record.Timestamp != 1700000000 {
		t.Errorf("Expected Timestamp 1700000000, got %d", record.Timestamp)
	}
}

// TestParseFlowRecordTooShort tests that too-short packets return an error
func TestParseFlowRecordTooShort(t *testing.T) {
	testCases := []struct {
		name string
		data []byte
	}{
		{"empty packet", []byte{}},
		{"1 byte", []byte{0x00}},
		{"3 bytes", []byte{0x00, 0x01, 0x02}},
		{"partial header only", []byte{0x00, 0x01}},
		{"just below raw flow minimum (33 bytes)", make([]byte, 33)},
	}

	for _, tc := range testCases {
		t.Run(tc.name, func(t *testing.T) {
			_, err := ParseFlowRecord(tc.data)
			if err == nil {
				t.Errorf("Expected error for %s, got nil", tc.name)
			}
		})
	}
}

// TestParseFlowRecordUnknownVersion tests handling of unknown flow versions
func TestParseFlowRecordUnknownVersion(t *testing.T) {
	// Version 7 is not supported; should fall through to raw parser
	// which still needs minimum 34 bytes
	buf := new(bytes.Buffer)
	binary.Write(buf, binary.BigEndian, uint16(7))  // version 7
	binary.Write(buf, binary.BigEndian, uint16(1))  // dummy
	buf.Write(make([]byte, 30)) // fill to minimum raw flow size

	record, err := ParseFlowRecord(buf.Bytes())
	// Raw parser should succeed (with zeros for IPs since format doesn't match)
	if err != nil {
		t.Fatalf("Unexpected error for unknown version: %v", err)
	}
	if record == nil {
		t.Fatal("Expected non-nil record")
	}
}

// TestParseFlowRecordNetFlowV5 tests NetFlow v5 format parsing
func TestParseFlowRecordNetFlowV5(t *testing.T) {
	// Build a minimal NetFlow v5 packet
	buf := new(bytes.Buffer)

	// Version 5
	binary.Write(buf, binary.BigEndian, uint16(5))
	// Count: 1 flow record
	binary.Write(buf, binary.BigEndian, uint16(1))
	// Uptime: 1000
	binary.Write(buf, binary.BigEndian, uint32(1000))
	// Timestamp: 1700000000
	binary.Write(buf, binary.BigEndian, uint32(1700000000))
	// Sequence number
	binary.Write(buf, binary.BigEndian, uint32(1))
	// Engine type/ID + interface
	buf.Write(make([]byte, 16))
	// First flow record starts at offset 32
	// Src IP
	binary.Write(buf, binary.BigEndian, uint32(0xC0A80164)) // 192.168.1.100
	// Dst IP
	binary.Write(buf, binary.BigEndian, uint32(0x0A000001)) // 10.0.0.1
	// Src interface (snmp index)
	binary.Write(buf, binary.BigEndian, uint16(1))
	// Dst interface
	binary.Write(buf, binary.BigEndian, uint16(2))
	// Packets (bytes 50-53 in spec)
	binary.Write(buf, binary.BigEndian, uint32(10))
	// Bytes (bytes 46-49 in spec)
	binary.Write(buf, binary.BigEndian, uint32(500))
	// Duration (bytes 54-55)
	binary.Write(buf, binary.BigEndian, uint16(200))
	// Rest of flow record (dst port, flags, etc.)
	buf.Write(make([]byte, 10))

	record, err := ParseFlowRecord(buf.Bytes())
	if err != nil {
		t.Fatalf("Unexpected parse error for NetFlow v5: %v", err)
	}

	if record.SrcIP != "192.168.1.100" {
		t.Errorf("Expected SrcIP 192.168.1.100, got %s", record.SrcIP)
	}
	if record.DstIP != "10.0.0.1" {
		t.Errorf("Expected DstIP 10.0.0.1, got %s", record.DstIP)
	}
	if record.Bytes != 500 {
		t.Errorf("Expected Bytes 500, got %d", record.Bytes)
	}
	if record.Packets != 10 {
		t.Errorf("Expected Packets 10, got %d", record.Packets)
	}
	if record.Duration != 200 {
		t.Errorf("Expected Duration 200, got %d", record.Duration)
	}
}

// TestParseFlowRecordNetFlowV5TooShort tests that incomplete NetFlow v5 packets are rejected
func TestParseFlowRecordNetFlowV5TooShort(t *testing.T) {
	// NetFlow v5 needs at least 48 bytes header + flow record
	shortData := make([]byte, 20)
	binary.BigEndian.PutUint16(shortData[0:2], 5) // version 5

	_, err := ParseFlowRecord(shortData)
	if err == nil {
		t.Error("Expected error for truncated NetFlow v5 packet")
	}
}

// TestParseFlowRecordIPFIX tests IPFIX format parsing (simplified)
func TestParseFlowRecordIPFIX(t *testing.T) {
	buf := new(bytes.Buffer)

	// Version 9 (IPFIX)
	binary.Write(buf, binary.BigEndian, uint16(9))
	// Length
	binary.Write(buf, binary.BigEndian, uint16(48))
	// Set length at bytes 4-5
	buf.Write(make([]byte, 12)) // rest of header

	record, err := ParseFlowRecord(buf.Bytes())
	if err != nil {
		t.Fatalf("Unexpected error for IPFIX: %v", err)
	}

	// IPFIX is simplified in this implementation - returns zeroed record
	if record == nil {
		t.Fatal("Expected non-nil record")
	}
}

// TestParseFlowRecordIPFIXTooShort tests that incomplete IPFIX packets are rejected
func TestParseFlowRecordIPFIXTooShort(t *testing.T) {
	shortData := make([]byte, 10)
	binary.BigEndian.PutUint16(shortData[0:2], 9) // version 9

	_, err := ParseFlowRecord(shortData)
	if err == nil {
		t.Error("Expected error for truncated IPFIX packet")
	}
}

// TestFlowRecordToJSON tests JSON serialization
func TestFlowRecordToJSON(t *testing.T) {
	record := &FlowRecord{
		SrcMAC:    "00:11:22:33:44:55",
		DstMAC:    "aa:bb:cc:dd:ee:ff",
		SrcIP:     "192.168.1.100",
		DstIP:     "10.0.0.1",
		Port:      8080,
		Bytes:     1234,
		Packets:   5,
		Duration:  100,
		Timestamp: 1700000000,
	}

	jsonBytes, err := record.ToJSON()
	if err != nil {
		t.Fatalf("ToJSON failed: %v", err)
	}

	jsonStr := string(jsonBytes)
	if jsonStr == "" {
		t.Error("JSON string should not be empty")
	}

	// Verify it contains expected fields
	expected := []string{
		`"src_mac":"00:11:22:33:44:55"`,
		`"dst_mac":"aa:bb:cc:dd:ee:ff"`,
		`"src_ip":"192.168.1.100"`,
		`"dst_ip":"10.0.0.1"`,
		`"port":8080`,
		`"bytes":1234`,
		`"packets":5`,
	}

	for _, exp := range expected {
		if !bytes.Contains(jsonBytes, []byte(exp)) {
			t.Errorf("Expected JSON to contain %s, got %s", exp, jsonStr)
		}
	}
}

// TestFlowRecordTimestampTime tests timestamp conversion
func TestFlowRecordTimestampTime(t *testing.T) {
	record := &FlowRecord{
		Timestamp: 1700000000,
	}

	time := record.TimestampTime()
	if time.Unix() != 1700000000 {
		t.Errorf("Expected Unix timestamp 1700000000, got %d", time.Unix())
	}
}

// TestFormatMAC tests MAC address formatting
func TestFormatMAC(t *testing.T) {
	testCases := []struct {
		input    []byte
		expected string
	}{
		{[]byte{0x00, 0x11, 0x22, 0x33, 0x44, 0x55}, "00:11:22:33:44:55"},
		{[]byte{0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff}, "aa:bb:cc:dd:ee:ff"},
		{[]byte{0x00, 0x00, 0x00, 0x00, 0x00, 0x00}, "00:00:00:00:00:00"},
		{[]byte{0xff, 0xff, 0xff, 0xff, 0xff, 0xff}, "ff:ff:ff:ff:ff:ff"},
	}

	for _, tc := range testCases {
		result := formatMAC(tc.input)
		if result != tc.expected {
			t.Errorf("formatMAC(%v) = %s, expected %s", tc.input, result, tc.expected)
		}
	}
}

// TestIpUint32ToString tests IP address conversion
func TestIpUint32ToString(t *testing.T) {
	testCases := []struct {
		input    uint32
		expected string
	}{
		{0xC0A80164, "192.168.1.100"},
		{0x0A000001, "10.0.0.1"},
		{0x7F000001, "127.0.0.1"},
		{0x00000000, "0.0.0.0"},
		{0xFFFFFFFF, "255.255.255.255"},
	}

	for _, tc := range testCases {
		result := ipUint32ToString(tc.input)
		if result != tc.expected {
			t.Errorf("ipUint32ToString(0x%08X) = %s, expected %s", tc.input, result, tc.expected)
		}
	}
}

