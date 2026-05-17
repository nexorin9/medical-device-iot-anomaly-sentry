package commands

import (
	"context"
	"encoding/csv"
	"encoding/json"
	"fmt"
	"net/http"
	"os"
	"time"

	"github.com/spf13/cobra"
)

func init() {
	RootCmd.AddCommand(alertCmd)
	alertCmd.AddCommand(alertListCmd)
	alertCmd.AddCommand(alertExportCmd)

	alertCmd.PersistentFlags().StringVar(&apiBaseURL, "api", "http://localhost:8080", "API server base URL")
	alertListCmd.Flags().StringVar(&outputFormat, "format", "table", "Output format: table, json, csv")
	alertListCmd.Flags().StringVar(&alertSeverity, "severity", "", "按严重程度筛选 (low, medium, high, critical)")
	alertListCmd.Flags().StringVar(&alertDeviceMAC, "device", "", "按设备MAC筛选")
	alertListCmd.Flags().StringVar(&alertStartTime, "start", "", "起始时间 (RFC3339格式)")
}

var alertSeverity string
var alertDeviceMAC string
var alertStartTime string

var alertCmd = &cobra.Command{
	Use:   "alert",
	Short: "告警管理",
	Long:  "查询告警列表和导出告警记录",
}

var alertListCmd = &cobra.Command{
	Use:   "list",
	Short: "列出告警",
	RunE: func(cmd *cobra.Command, args []string) error {
		ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()

		url := fmt.Sprintf("%s/alerts", apiBaseURL)
		q := alertListCmd.Flags()

		if alertSeverity != "" || alertDeviceMAC != "" || alertStartTime != "" {
			url += "?"
			sep := ""
			if alertSeverity != "" {
				url += "severity=" + alertSeverity
				sep = "&"
			}
			if alertDeviceMAC != "" {
				url += sep + "device_id=" + alertDeviceMAC
				sep = "&"
			}
			if alertStartTime != "" {
				url += sep + "start_time=" + alertStartTime
			}
		}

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

		var alerts []Alert
		if err := json.NewDecoder(resp.Body).Decode(&alerts); err != nil {
			return fmt.Errorf("解析响应失败: %w", err)
		}

		_ = q // silence unused warning
		return outputAlerts(alerts)
	},
}

var alertExportCmd = &cobra.Command{
	Use:   "export [file]",
	Short: "导出告警到CSV",
	Args:  cobra.ExactArgs(1),
	RunE: func(cmd *cobra.Command, args []string) error {
		ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
		defer cancel()

		url := fmt.Sprintf("%s/alerts", apiBaseURL)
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

		var alerts []Alert
		if err := json.NewDecoder(resp.Body).Decode(&alerts); err != nil {
			return fmt.Errorf("解析响应失败: %w", err)
		}

		file, err := os.Create(args[0])
		if err != nil {
			return fmt.Errorf("创建文件失败: %w", err)
		}
		defer file.Close()

		writer := csv.NewWriter(file)
		defer writer.Flush()

		// Header
		writer.Write([]string{"ID", "设备MAC", "类型", "严重程度", "评分", "描述", "创建时间"})

		for _, a := range alerts {
			writer.Write([]string{
				a.ID,
				a.DeviceMAC,
				a.Type,
				a.Severity,
				fmt.Sprintf("%.2f", a.Score),
				a.Description,
				a.CreatedAt,
			})
		}

		fmt.Printf("已导出 %d 条告警到 %s\n", len(alerts), args[0])
		return nil
	},
}

type Alert struct {
	ID          string  `json:"id"`
	DeviceMAC   string  `json:"device_mac"`
	Type        string  `json:"type"`
	Severity    string  `json:"severity"`
	Score       float64 `json:"score"`
	Description string  `json:"description"`
	CreatedAt   string  `json:"created_at"`
}

func outputAlerts(alerts []Alert) error {
	switch outputFormat {
	case "json":
		enc := json.NewEncoder(os.Stdout)
		enc.SetIndent("", "  ")
		return enc.Encode(alerts)
	case "csv":
		fmt.Println("ID,设备MAC,类型,严重程度,评分,描述,创建时间")
		for _, a := range alerts {
			fmt.Printf("%s,%s,%s,%s,%.2f,%s,%s\n", a.ID, a.DeviceMAC, a.Type, a.Severity, a.Score, a.Description, a.CreatedAt)
		}
		return nil
	default: // table
		fmt.Println("告警列表:")
		fmt.Println("────────────────────────────────────────────────────────────────────────────────────────")
		fmt.Printf("%-8s %-18s %-10s %-8s %-8s %-30s %-20s\n", "ID", "设备MAC", "类型", "严重度", "评分", "描述", "创建时间")
		fmt.Println("────────────────────────────────────────────────────────────────────────────────────────")
		for _, a := range alerts {
			desc := a.Description
			if len(desc) > 28 {
				desc = desc[:28] + ".."
			}
			fmt.Printf("%-8s %-18s %-10s %-8s %-8.2f %-30s %-20s\n", a.ID, a.DeviceMAC, a.Type, a.Severity, a.Score, desc, a.CreatedAt)
		}
		fmt.Printf("\n共 %d 条告警\n", len(alerts))
		return nil
	}
}