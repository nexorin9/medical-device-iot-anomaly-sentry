package commands

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"os"
	"time"

	"github.com/spf13/cobra"
)

var apiBaseURL string
var outputFormat string

func init() {
	RootCmd.AddCommand(deviceCmd)
	deviceCmd.AddCommand(deviceListCmd)
	deviceCmd.AddCommand(deviceDetailCmd)

	deviceCmd.PersistentFlags().StringVar(&apiBaseURL, "api", "http://localhost:8080", "API server base URL")
	deviceListCmd.Flags().StringVar(&outputFormat, "format", "table", "Output format: table, json, csv")
}

var deviceCmd = &cobra.Command{
	Use:   "device",
	Short: "设备管理",
	Long:  "查询设备列表和详细信息",
}

var deviceListCmd = &cobra.Command{
	Use:   "list",
	Short: "列出所有设备",
	RunE: func(cmd *cobra.Command, args []string) error {
		ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()

		url := fmt.Sprintf("%s/devices", apiBaseURL)
		req, err := http.NewRequestWithContext(ctx, "GET", url, nil)
		if err != nil {
			return fmt.Errorf("创建请求失败: %w", err)
		}

		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			return fmt.Errorf("请求API失败: %w", err)
		}
		defer resp.Body.Close()

		if resp.StatusCode != http.StatusOK {
			return fmt.Errorf("API返回错误状态: %d", resp.StatusCode)
		}

		var devices []Device
		if err := json.NewDecoder(resp.Body).Decode(&devices); err != nil {
			return fmt.Errorf("解析响应失败: %w", err)
		}

		return outputDevices(devices)
	},
}

var deviceDetailCmd = &cobra.Command{
	Use:   "detail [mac]",
	Short: "查看设备详情",
	Args:  cobra.ExactArgs(1),
	RunE: func(cmd *cobra.Command, args []string) error {
		ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()

		mac := args[0]
		url := fmt.Sprintf("%s/devices/%s", apiBaseURL, mac)
		req, err := http.NewRequestWithContext(ctx, "GET", url, nil)
		if err != nil {
			return fmt.Errorf("创建请求失败: %w", err)
		}

		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			return fmt.Errorf("请求API失败: %w", err)
		}
		defer resp.Body.Close()

		if resp.StatusCode == http.StatusNotFound {
			return fmt.Errorf("设备未找到: %s", mac)
		}
		if resp.StatusCode != http.StatusOK {
			return fmt.Errorf("API返回错误状态: %d", resp.StatusCode)
		}

		var device Device
		if err := json.NewDecoder(resp.Body).Decode(&device); err != nil {
			return fmt.Errorf("解析响应失败: %w", err)
		}

		return outputDeviceDetail(device)
	},
}

type Device struct {
	MAC       string  `json:"mac"`
	IP        string  `json:"ip"`
	Type      string  `json:"type"`
	Vendor    string  `json:"vendor"`
	RiskScore float64 `json:"risk_score"`
	LastSeen  string  `json:"last_seen"`
	Location  string  `json:"location"`
	Alerts    []Alert `json:"alerts,omitempty"`
}

func outputDevices(devices []Device) error {
	switch outputFormat {
	case "json":
		enc := json.NewEncoder(os.Stdout)
		enc.SetIndent("", "  ")
		return enc.Encode(devices)
	case "csv":
		fmt.Println("MAC,IP,Type,Vendor,RiskScore,LastSeen,Location")
		for _, d := range devices {
			fmt.Printf("%s,%s,%s,%s,%.2f,%s,%s\n", d.MAC, d.IP, d.Type, d.Vendor, d.RiskScore, d.LastSeen, d.Location)
		}
		return nil
	default: // table
		fmt.Println("设备列表:")
		fmt.Println("────────────────────────────────────────────────────────────────────────────────────────")
		fmt.Printf("%-18s %-15s %-10s %-12s %-10s %-20s\n", "MAC", "IP", "类型", "厂商", "风险评分", "最后活动时间")
		fmt.Println("────────────────────────────────────────────────────────────────────────────────────────")
		for _, d := range devices {
			riskStr := fmt.Sprintf("%.2f", d.RiskScore)
			fmt.Printf("%-18s %-15s %-10s %-12s %-10s %-20s\n", d.MAC, d.IP, d.Type, d.Vendor, riskStr, d.LastSeen)
		}
		fmt.Printf("\n共 %d 台设备\n", len(devices))
		return nil
	}
}

func outputDeviceDetail(device Device) error {
	fmt.Println("设备详情:")
	fmt.Println("═══════════════════════════════════════════════════════════════")
	fmt.Printf("  MAC地址:      %s\n", device.MAC)
	fmt.Printf("  IP地址:       %s\n", device.IP)
	fmt.Printf("  设备类型:    %s\n", device.Type)
	fmt.Printf("  厂商:         %s\n", device.Vendor)
	fmt.Printf("  位置:         %s\n", device.Location)
	fmt.Printf("  风险评分:     %.2f\n", device.RiskScore)
	fmt.Printf("  最后活动:    %s\n", device.LastSeen)
	if len(device.Alerts) > 0 {
		fmt.Println("───────────────────────────────────────────────────────────────")
		fmt.Println("  历史告警:")
		for _, a := range device.Alerts {
			fmt.Printf("    [%s] %s (评分: %.2f)\n", a.Severity, a.Description, a.Score)
		}
	}
	return nil
}