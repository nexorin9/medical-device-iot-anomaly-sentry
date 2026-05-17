#!/usr/bin/env python3
"""生成合成设备资产数据"""
import json
import random

VENDORS = ["GE Healthcare", "Philips", "Siemens", "Mindray", "Drager", "Olympus"]
DEVICE_TYPES = ["监护仪", "输液泵", "呼吸机", "麻醉机", "除颤仪", "心电图机", "血透机", "生化仪"]
LOCATIONS = ["内科楼3层", "外科楼5层", "ICU", "急诊科", "手术室", "儿科病房", "心血管科", "神经内科"]
FIRMWARES = ["v1.2.3", "v2.0.1", "v3.1.0", "v2.5.8", "v1.8.5"]

def generate_devices(count=20):
    devices = []
    for i in range(count):
        mac = f"AA:BB:CC:DD:EE:{i+1:02X}"
        devices.append({
            "mac": mac,
            "ip": f"192.168.1.{100+i}",
            "type": random.choice(DEVICE_TYPES),
            "vendor": random.choice(VENDORS),
            "firmware": random.choice(FIRMWARES),
            "location": random.choice(LOCATIONS)
        })
    return devices

if __name__ == "__main__":
    devices = generate_devices(20)
    with open("data/sample_devices.csv", "w") as f:
        f.write("MAC,IP,Type,Vendor,Firmware,Location\n")
        for d in devices:
            f.write(f"{d['mac']},{d['ip']},{d['type']},{d['vendor']},{d['firmware']},{d['location']}\n")
    print(f"Generated {len(devices)} devices to data/sample_devices.csv")