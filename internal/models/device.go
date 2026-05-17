package models

// DeviceAsset 设备资产模型
type DeviceAsset struct {
	MAC       string `json:"mac"`
	IP        string `json:"ip"`
	Type      string `json:"type"`
	Vendor    string `json:"vendor"`
	Firmware  string `json:"firmware"`
	Location  string `json:"location"`
}