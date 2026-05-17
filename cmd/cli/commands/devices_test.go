package commands

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/spf13/cobra"
)

func TestDeviceListCommand(t *testing.T) {
	// Mock API server
	mockDevices := []Device{
		{
			MAC:       "AA:BB:CC:DD:EE:FF",
			IP:        "192.168.1.100",
			Type:      "监护仪",
			Vendor:    "飞利浦",
			RiskScore: 0.75,
			LastSeen:  "2026-05-17T10:00:00Z",
			Location:  "ICU-101",
		},
		{
			MAC:       "11:22:33:44:55:66",
			IP:        "192.168.1.101",
			Type:      "输液泵",
			Vendor:    "贝朗",
			RiskScore: 0.30,
			LastSeen:  "2026-05-17T09:55:00Z",
			Location:  "住院部-202",
		},
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/devices", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(mockDevices)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL

	cmd := deviceListCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{})

	if err := cmd.Execute(); err != nil {
		t.Fatalf("execute failed: %v", err)
	}

	output := buf.String()
	if output == "" {
		t.Fatal("expected output, got empty")
	}

	// Check table format contains expected data
	if !bytes.Contains([]byte(output), []byte("AA:BB:CC:DD:EE:FF")) {
		t.Error("expected device MAC in output")
	}
	if !bytes.Contains([]byte(output), []byte("监护仪")) {
		t.Error("expected device type in output")
	}
	if !bytes.Contains([]byte(output), []byte("2")) {
		t.Error("expected device count in output")
	}
}

func TestDeviceListJSONFormat(t *testing.T) {
	mockDevices := []Device{
		{
			MAC:       "AA:BB:CC:DD:EE:FF",
			IP:        "192.168.1.100",
			Type:      "监护仪",
			Vendor:    "飞利浦",
			RiskScore: 0.75,
			LastSeen:  "2026-05-17T10:00:00Z",
			Location:  "ICU-101",
		},
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/devices", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(mockDevices)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL
	outputFormat = "json"

	cmd := deviceListCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{})

	// Reset after test
	defer func() { outputFormat = "table" }()

	if err := cmd.Execute(); err != nil {
		t.Fatalf("execute failed: %v", err)
	}

	var devices []Device
	if err := json.Unmarshal(buf.Bytes(), &devices); err != nil {
		t.Fatalf("expected valid JSON: %v", err)
	}

	if len(devices) != 1 {
		t.Errorf("expected 1 device, got %d", len(devices))
	}
	if devices[0].MAC != "AA:BB:CC:DD:EE:FF" {
		t.Errorf("expected MAC AA:BB:CC:DD:EE:FF, got %s", devices[0].MAC)
	}
}

func TestDeviceDetailCommand(t *testing.T) {
	mockDevice := Device{
		MAC:       "AA:BB:CC:DD:EE:FF",
		IP:        "192.168.1.100",
		Type:      "监护仪",
		Vendor:    "飞利浦",
		RiskScore: 0.75,
		LastSeen:  "2026-05-17T10:00:00Z",
		Location:  "ICU-101",
		Alerts: []Alert{
			{
				ID:          "alert-001",
				DeviceMAC:   "AA:BB:CC:DD:EE:FF",
				Type:        "流量异常",
				Severity:    "high",
				Score:       0.85,
				Description: "检测到异常网络流量模式",
				CreatedAt:   "2026-05-17T09:00:00Z",
			},
		},
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/devices/AA:BB:CC:DD:EE:FF", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(mockDevice)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL

	cmd := deviceDetailCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{"AA:BB:CC:DD:EE:FF"})

	if err := cmd.Execute(); err != nil {
		t.Fatalf("execute failed: %v", err)
	}

	output := buf.String()
	if !bytes.Contains([]byte(output), []byte("AA:BB:CC:DD:EE:FF")) {
		t.Error("expected device MAC in output")
	}
	if !bytes.Contains([]byte(output), []byte("ICU-101")) {
		t.Error("expected device location in output")
	}
	if !bytes.Contains([]byte(output), []byte("历史告警")) {
		t.Error("expected alerts section in output")
	}
}

func TestDeviceDetailNotFound(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("/devices/NOTFOUND", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusNotFound)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL

	cmd := deviceDetailCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{"NOTFOUND"})

	err := cmd.Execute()
	if err == nil {
		t.Fatal("expected error for not found device")
	}
	if !bytes.Contains([]byte(err.Error()), []byte("设备未找到")) {
		t.Error("expected '设备未找到' error message")
	}
}

func TestOutputDevicesCSV(t *testing.T) {
	devices := []Device{
		{
			MAC:       "AA:BB:CC:DD:EE:FF",
			IP:        "192.168.1.100",
			Type:      "监护仪",
			Vendor:    "飞利浦",
			RiskScore: 0.75,
			LastSeen:  "2026-05-17T10:00:00Z",
			Location:  "ICU-101",
		},
	}

	originalFormat := outputFormat
	outputFormat = "csv"
	defer func() { outputFormat = originalFormat }()

	buf := new(bytes.Buffer)
	err := outputDevices(devices)
	if err != nil {
		t.Fatalf("outputDevices failed: %v", err)
	}

	output := buf.String()
	if !bytes.Contains([]byte(output), []byte("MAC,IP,Type,Vendor,RiskScore,LastSeen,Location")) {
		t.Error("expected CSV header")
	}
	if !bytes.Contains([]byte(output), []byte("AA:BB:CC:DD:EE:FF")) {
		t.Error("expected device data")
	}
}

func TestDeviceCommandStructure(t *testing.T) {
	// Verify command hierarchy
	if deviceCmd.Parent() != RootCmd {
		t.Error("deviceCmd should be child of RootCmd")
	}
	if deviceListCmd.Parent() != deviceCmd {
		t.Error("deviceListCmd should be child of deviceCmd")
	}
	if deviceDetailCmd.Parent() != deviceCmd {
		t.Error("deviceDetailCmd should be child of deviceCmd")
	}

	// Verify use cases
	if deviceCmd.Use != "device" {
		t.Errorf("expected device use, got %s", deviceCmd.Use)
	}
	if deviceListCmd.Use != "list" {
		t.Errorf("expected list use, got %s", deviceListCmd.Use)
	}
	if deviceDetailCmd.Use != "detail [mac]" {
		t.Errorf("expected detail [mac] use, got %s", deviceDetailCmd.Use)
	}
}

func TestDeviceListAPIError(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("/devices", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusInternalServerError)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL

	cmd := deviceListCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{})

	err := cmd.Execute()
	if err == nil {
		t.Fatal("expected error for API failure")
	}
	if !bytes.Contains([]byte(err.Error()), []byte("API返回错误状态")) {
		t.Error("expected API error message")
	}
}