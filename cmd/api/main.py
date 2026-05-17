"""
FastAPI 入口 - 医疗设备IoT异常检测API服务
"""
import os
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes import devices, alerts, health
from database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    startup_time = time.time()
    print(f"[API] Starting up at {startup_time}")
    # 初始化数据库
    init_db()
    print("[API] Database initialized")
    yield
    # 清理资源
    print("[API] Shutting down...")


app = FastAPI(
    title="医疗设备IoT异常检测API",
    description="提供设备列表、告警查询、风险评分等接口",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(health.router)
app.include_router(devices.router)
app.include_router(alerts.router)


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "medical-device-iot-anomaly-sentry",
        "version": "1.0.0",
        "status": "running",
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("API_PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)