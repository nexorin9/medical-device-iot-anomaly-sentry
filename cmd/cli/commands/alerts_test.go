package commands

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/spf13/cobra"
)

func TestAlertListCommand(t *testing.T) {
	mockAlerts := []Alert{
		{
			ID:        "alert-001",
			DeviceMAC: "AA:BB:CC:DD:EE:FF",
			Type:      "流量异常",
			Severity:  "high",
			Score:     0.85,
			Description: "检测到异常网络流量模式，可能存在横向移动",
			CreatedAt: "2026-05-17T09:00:00Z",
		},
		{
			ID:        "alert-002",
			DeviceMAC: "11:22:33:44:55:66",
			Type:      "连接异常",
			Severity:  "medium",
			Score:     0.60,
			Description: "检测到异常连接尝试",
			CreatedAt: "2026-05-17T08:30:00Z",
		},
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/alerts", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(mockAlerts)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL
	outputFormat = "table"

	cmd := alertListCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{})

	// Reset after test
	defer func() { outputFormat = "table" }()

	if err := cmd.Execute(); err != nil {
		t.Fatalf("execute failed: %v", err)
	}

	output := buf.String()
	if output == "" {
		t.Fatal("expected output, got empty")
	}

	if !bytes.Contains([]byte(output), []byte("alert-001")) {
		t.Error("expected alert ID in output")
	}
	if !bytes.Contains([]byte(output), []byte("AA:BB:CC:DD:EE:FF")) {
		t.Error("expected device MAC in output")
	}
	if !bytes.Contains([]byte(output), []byte("2")) {
		t.Error("expected alert count")
	}
}

func TestAlertListJSONFormat(t *testing.T) {
	mockAlerts := []Alert{
		{
			ID:        "alert-001",
			DeviceMAC: "AA:BB:CC:DD:EE:FF",
			Type:      "流量异常",
			Severity:  "high",
			Score:     0.85,
			Description: "检测到异常网络流量模式",
			CreatedAt: "2026-05-17T09:00:00Z",
		},
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/alerts", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(mockAlerts)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL
	outputFormat = "json"

	cmd := alertListCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{})

	defer func() { outputFormat = "table" }()

	if err := cmd.Execute(); err != nil {
		t.Fatalf("execute failed: %v", err)
	}

	var alerts []Alert
	if err := json.Unmarshal(buf.Bytes(), &alerts); err != nil {
		t.Fatalf("expected valid JSON: %v", err)
	}

	if len(alerts) != 1 {
		t.Errorf("expected 1 alert, got %d", len(alerts))
	}
	if alerts[0].ID != "alert-001" {
		t.Errorf("expected alert ID alert-001, got %s", alerts[0].ID)
	}
}

func TestAlertListWithSeverityFilter(t *testing.T) {
	mockAlerts := []Alert{
		{
			ID:        "alert-001",
			DeviceMAC: "AA:BB:CC:DD:EE:FF",
			Type:      "流量异常",
			Severity:  "high",
			Score:     0.85,
			Description: "检测到异常网络流量模式",
			CreatedAt: "2026-05-17T09:00:00Z",
		},
	}

	// Test with mock - severity filtering happens on server side
	mux := http.NewServeMux()
	mux.HandleFunc("/alerts", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Query().Get("severity") != "high" {
			t.Errorf("expected severity=high query param, got %s", r.URL.Query().Get("severity"))
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(mockAlerts)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL
	alertSeverity = "high"

	cmd := alertListCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{})

	defer func() {
		alertSeverity = ""
		outputFormat = "table"
	}()

	if err := cmd.Execute(); err != nil {
		t.Fatalf("execute failed: %v", err)
	}
}

func TestAlertListWithDeviceFilter(t *testing.T) {
	mockAlerts := []Alert{
		{
			ID:        "alert-001",
			DeviceMAC: "AA:BB:CC:DD:EE:FF",
			Type:      "流量异常",
			Severity:  "high",
			Score:     0.85,
			Description: "检测到异常网络流量模式",
			CreatedAt: "2026-05-17T09:00:00Z",
		},
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/alerts", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Query().Get("device_id") != "AA:BB:CC:DD:EE:FF" {
			t.Errorf("expected device_id=AA:BB:CC:DD:EE:FF query param, got %s", r.URL.Query().Get("device_id"))
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(mockAlerts)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL
	alertDeviceMAC = "AA:BB:CC:DD:EE:FF"

	cmd := alertListCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{})

	defer func() {
		alertDeviceMAC = ""
		outputFormat = "table"
	}()

	if err := cmd.Execute(); err != nil {
		t.Fatalf("execute failed: %v", err)
	}
}

func TestAlertExportCommand(t *testing.T) {
	mockAlerts := []Alert{
		{
			ID:        "alert-001",
			DeviceMAC: "AA:BB:CC:DD:EE:FF",
			Type:      "流量异常",
			Severity:  "high",
			Score:     0.85,
			Description: "检测到异常网络流量模式",
			CreatedAt: "2026-05-17T09:00:00Z",
		},
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/alerts", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(mockAlerts)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL

	// Create temp file for export
	tmpFile := "/tmp/test_alerts_export.csv"
	cmd := alertExportCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{tmpFile})

	if err := cmd.Execute(); err != nil {
		t.Fatalf("execute failed: %v", err)
	}

	output := buf.String()
	if !bytes.Contains([]byte(output), []byte("已导出")) {
		t.Error("expected export success message")
	}
	if !bytes.Contains([]byte(output), []byte(tmpFile)) {
		t.Error("expected filename in output")
	}
}

func TestOutputAlertsCSV(t *testing.T) {
	alerts := []Alert{
		{
			ID:        "alert-001",
			DeviceMAC: "AA:BB:CC:DD:EE:FF",
			Type:      "流量异常",
			Severity:  "high",
			Score:     0.85,
			Description: "检测到异常网络流量",
			CreatedAt: "2026-05-17T09:00:00Z",
		},
	}

	originalFormat := outputFormat
	outputFormat = "csv"
	defer func() { outputFormat = originalFormat }()

	buf := new(bytes.Buffer)
	err := outputAlerts(alerts)
	if err != nil {
		t.Fatalf("outputAlerts failed: %v", err)
	}

	output := buf.String()
	if !bytes.Contains([]byte(output), []byte("ID,设备MAC,类型,严重程度,评分,描述,创建时间")) {
		t.Error("expected CSV header")
	}
	if !bytes.Contains([]byte(output), []byte("alert-001")) {
		t.Error("expected alert data")
	}
}

func TestAlertCommandStructure(t *testing.T) {
	// Verify command hierarchy
	if alertCmd.Parent() != RootCmd {
		t.Error("alertCmd should be child of RootCmd")
	}
	if alertListCmd.Parent() != alertCmd {
		t.Error("alertListCmd should be child of alertCmd")
	}
	if alertExportCmd.Parent() != alertCmd {
		t.Error("alertExportCmd should be child of alertCmd")
	}

	// Verify use cases
	if alertCmd.Use != "alert" {
		t.Errorf("expected alert use, got %s", alertCmd.Use)
	}
	if alertListCmd.Use != "list" {
		t.Errorf("expected list use, got %s", alertListCmd.Use)
	}
	if alertExportCmd.Use != "export [file]" {
		t.Errorf("expected export [file] use, got %s", alertExportCmd.Use)
	}
}

func TestAlertListAPIError(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("/alerts", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusInternalServerError)
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL

	cmd := alertListCmd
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

func TestAlertListEmptyResponse(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("/alerts", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode([]Alert{})
	})
	server := httptest.NewServer(mux)
	defer server.Close()

	apiBaseURL = server.URL

	cmd := alertListCmd
	buf := new(bytes.Buffer)
	cmd.SetOut(buf)
	cmd.SetArgs([]string{})

	if err := cmd.Execute(); err != nil {
		t.Fatalf("execute failed: %v", err)
	}

	output := buf.String()
	if !bytes.Contains([]byte(output), []byte("0")) {
		t.Error("expected 0 count in output")
	}
}