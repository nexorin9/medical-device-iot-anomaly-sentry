package models

import "time"

// Alert 告警模型
type Alert struct {
	DeviceID      string    `json:"device_id"`
	AlertType     string    `json:"alert_type"`
	Severity      string    `json:"severity"`
	Score         float64   `json:"score"`
	Description   string    `json:"description"`
	Timestamp     time.Time `json:"timestamp"`
	Recommendation string   `json:"recommendation"`
}