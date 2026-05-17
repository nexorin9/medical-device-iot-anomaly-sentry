package commands

import (
	"fmt"
	"os"

	"github.com/spf13/cobra"
	"github.com/spf13/viper"
)

var configCmd = &cobra.Command{
	Use:   "config",
	Short: "配置管理",
	Long:  "显示当前配置",
}

var configShowCmd = &cobra.Command{
	Use:   "show",
	Short: "显示配置",
	RunE: func(cmd *cobra.Command, args []string) error {
		cfgFile := viper.ConfigFileUsed()
		if cfgFile == "" {
			cfgFile = "config.yaml (默认)"
		}

		fmt.Println("配置信息:")
		fmt.Println("═══════════════════════════════════════════════════")
		fmt.Printf("  配置文件:    %s\n", cfgFile)
		fmt.Printf("  API地址:     %s\n", apiBaseURL)
		fmt.Println("───────────────────────────────────────────────────")
		fmt.Println("  可用环境变量:")
		fmt.Println("    FLOW_COLLECTOR_PORT   - 流量采集器端口 (默认: 9995)")
		fmt.Println("    API_PORT             - API服务器端口 (默认: 8080)")
		fmt.Println("    DETECTOR_THRESHOLD   - 异常检测阈值 (默认: 0.7)")
		fmt.Println("    DATA_DIR             - 数据目录 (默认: ./data)")
		fmt.Println("───────────────────────────────────────────────────")
		fmt.Println("  提示: 使用 --api 参数指定API服务器地址")
		fmt.Println("        例如: iot-sentry device list --api http://localhost:8080")

		if _, err := os.Stat(".env"); err == nil {
			fmt.Println("───────────────────────────────────────────────────")
			fmt.Println("  警告: 检测到 .env 文件，请确保其中不包含敏感信息")
		}

		return nil
	},
}

func init() {
	RootCmd.AddCommand(configCmd)
	configCmd.AddCommand(configShowCmd)

	configCmd.PersistentFlags().StringVar(&apiBaseURL, "api", "http://localhost:8080", "API server base URL")
}