package config

import (
	"fmt"
	"os"

	"gopkg.in/yaml.v3"
)

// Config 系统配置结构
type Config struct {
	Collector CollectorConfig `yaml:"collector"`
	Detector  DetectorConfig  `yaml:"detector"`
	Alert     AlertConfig     `yaml:"alert"`
	API       APIConfig       `yaml:"api"`
	Data      DataConfig      `yaml:"data"`
}

// CollectorConfig Collector 配置
type CollectorConfig struct {
	Port          int    `yaml:"port"`
	Interface     string `yaml:"interface"`
	BufferSize    int    `yaml:"buffer_size"`
	ParseTimeout  int    `yaml:"parse_timeout_ms"`
}

// DetectorConfig Detector 配置
type DetectorConfig struct {
	Threshold       float64           `yaml:"threshold"`
	IsolationForest IsolationForestCfg `yaml:"isolation_forest"`
	Statistical    StatisticalCfg    `yaml:"statistical"`
}

// IsolationForestCfg 孤立森林配置
type IsolationForestCfg struct {
	NumEstimators  int     `yaml:"n_estimators"`
	MaxSamples     int     `yaml:"max_samples"`
	Contamination  float64 `yaml:"contamination"`
}

// StatisticalCfg 统计检测配置
type StatisticalCfg struct {
	SigmaThreshold   float64 `yaml:"sigma_threshold"`
	EwmaAlpha        float64 `yaml:"ewma_alpha"`
	WindowSeconds    int     `yaml:"window_seconds"`
}

// AlertConfig 告警配置
type AlertConfig struct {
	WebhookURL     string `yaml:"webhook_url"`
	MinSeverity    string `yaml:"min_severity"`
	CooldownSeconds int    `yaml:"cooldown_seconds"`
}

// APIConfig API 配置
type APIConfig struct {
	Port       int      `yaml:"port"`
	CORSOrigins []string `yaml:"cors_origins"`
	DBPath     string   `yaml:"db_path"`
}

// DataConfig 数据配置
type DataConfig struct {
	Dir            string `yaml:"dir"`
	RetentionDays  int    `yaml:"retention_days"`
}

// LoadConfig 从文件加载配置
func LoadConfig(path string) (*Config, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("failed to read config file: %w", err)
	}

	var cfg Config
	if err := yaml.Unmarshal(data, &cfg); err != nil {
		return nil, fmt.Errorf("failed to parse config file: %w", err)
	}

	return &cfg, nil
}

// LoadConfigFromEnv 从环境变量加载默认配置
func LoadConfigFromEnv() *Config {
	port := 9995
	if p := os.Getenv("FLOW_COLLECTOR_PORT"); p != "" {
		fmt.Sscanf(p, "%d", &port)
	}

	return &Config{
		Collector: CollectorConfig{
			Port:       port,
			Interface:  "0.0.0.0",
			BufferSize: 65535,
		},
		Detector: DetectorConfig{
			Threshold: 0.7,
			IsolationForest: IsolationForestCfg{
				NumEstimators: 100,
				MaxSamples:    256,
				Contamination: 0.1,
			},
			Statistical: StatisticalCfg{
				SigmaThreshold: 3,
				EwmaAlpha:       0.3,
				WindowSeconds:  300,
			},
		},
		API: APIConfig{
			Port:   8080,
			DBPath: "./data/sentry.db",
		},
		Data: DataConfig{
			Dir:           "./data",
			RetentionDays: 30,
		},
	}
}