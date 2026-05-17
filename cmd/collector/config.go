package main

import (
	"fmt"
	"os"

	"gopkg.in/yaml.v3"
)

// Config holds the collector configuration
type Config struct {
	Port      int    `yaml:"port"`
	Interface string `yaml:"interface"`
	Output    string `yaml:"output"` // "stdout" or "file"
	LogLevel  string `yaml:"log_level"`
}

// LoadConfig reads and parses the YAML config file
func LoadConfig(path string) (*Config, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("failed to read config file: %w", err)
	}

	var cfg Config
	if err := yaml.Unmarshal(data, &cfg); err != nil {
		return nil, fmt.Errorf("failed to parse config YAML: %w", err)
	}

	if cfg.Port == 0 {
		cfg.Port = 9995 // default
	}
	if cfg.Interface == "" {
		cfg.Interface = "0.0.0.0"
	}
	if cfg.Output == "" {
		cfg.Output = "stdout"
	}
	if cfg.LogLevel == "" {
		cfg.LogLevel = "info"
	}

	return &cfg, nil
}