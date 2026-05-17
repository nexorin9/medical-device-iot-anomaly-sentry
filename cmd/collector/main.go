package main

import (
	"flag"
	"fmt"
	"log"
	"os"
)

func main() {
	// Command line flags
	configPath := flag.String("config", "", "Path to config YAML file")
	port := flag.Int("port", 9995, "UDP port to listen on")
	logLevel := flag.String("log-level", "info", "Log level (debug, info, warn, error)")
	flag.Parse()

	var cfg *Config
	var err error

	if *configPath != "" {
		cfg, err = LoadConfig(*configPath)
		if err != nil {
			log.Fatalf("Failed to load config: %v", err)
		}
		log.Printf("[collector] Loaded config from %s", *configPath)
	} else {
		// Use defaults
		cfg = &Config{
			Port:     *port,
			Output:   "stdout",
			LogLevel: *logLevel,
		}
	}

	collector := NewUDPFlowCollector(cfg.Port, cfg.LogLevel)

	log.Printf("[collector] Starting UDP flow collector on port %d", cfg.Port)
	if err := collector.ListenAndServe(); err != nil {
		fmt.Fprintf(os.Stderr, "Collector error: %v\n", err)
		os.Exit(1)
	}
}