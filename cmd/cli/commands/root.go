package commands

import (
	"fmt"
	"os"

	"github.com/spf13/cobra"
)

var cfgFile string

var RootCmd = &cobra.Command{
	Use:   "iot-sentry",
	Short: "医疗设备物联网异常检测系统 CLI 管理工具",
	Long: `iot-sentry CLI - 医疗设备物联网安全异常检测系统命令行管理工具
用于查询设备状态、告警列表、风险评分等

示例:
  iot-sentry device list
  iot-sentry device detail AA:BB:CC:DD:EE:FF
  iot-sentry alert list --severity high
  iot-sentry config show`,
}

func Execute() {
	if err := RootCmd.Execute(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func init() {
	RootCmd.PersistentFlags().StringVar(&cfgFile, "config", "", "config file (default is ./config.yaml)")
}