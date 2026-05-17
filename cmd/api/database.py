"""
SQLite 数据库管理 - 医疗设备IoT异常检测系统
"""
import sqlite3
import os
from contextlib import contextmanager
from typing import Optional
from datetime import datetime

DATABASE_PATH = os.getenv("DATABASE_PATH", "./data/iot_sentry.db")


def get_db_path() -> str:
    """获取数据库路径"""
    db_dir = os.path.dirname(DATABASE_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
    return DATABASE_PATH


@contextmanager
def get_connection():
    """获取数据库连接的上下文管理器"""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """初始化数据库表结构"""
    with get_connection() as conn:
        cursor = conn.cursor()

        # 创建设备表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                mac TEXT PRIMARY KEY,
                ip TEXT,
                type TEXT,
                vendor TEXT,
                risk_score REAL DEFAULT 0.0,
                last_seen REAL,
                created_at REAL DEFAULT (strftime('%s', 'now'))
            )
        """)

        # 创建告警表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_mac TEXT NOT NULL,
                type TEXT NOT NULL,
                severity TEXT NOT NULL,
                score REAL NOT NULL,
                description TEXT,
                recommendation TEXT,
                created_at REAL DEFAULT (strftime('%s', 'now')),
                FOREIGN KEY (device_mac) REFERENCES devices(mac)
            )
        """)

        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_alerts_device_mac
            ON alerts(device_mac)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_alerts_severity
            ON alerts(severity)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_alerts_created_at
            ON alerts(created_at)
        """)

        conn.commit()


class DeviceRepository:
    """设备数据仓储"""

    def __init__(self):
        self.db_path = get_db_path()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def create(self, mac: str, ip: str = None, type: str = None,
               vendor: str = None, risk_score: float = 0.0,
               last_seen: float = None) -> dict:
        """创建设备记录"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            now = datetime.now().timestamp()
            cursor.execute(
                """
                INSERT INTO devices (mac, ip, type, vendor, risk_score, last_seen, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (mac, ip, type, vendor, risk_score, last_seen or now, now)
            )
            conn.commit()
            return self.get_by_mac(mac)
        finally:
            conn.close()

    def get_by_mac(self, mac: str) -> Optional[dict]:
        """根据MAC地址获取设备"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM devices WHERE mac = ?", (mac,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_all(self, limit: int = 100, offset: int = 0,
                 type_filter: str = None) -> list:
        """获取所有设备列表"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            if type_filter:
                cursor.execute(
                    "SELECT * FROM devices WHERE type = ? ORDER BY last_seen DESC LIMIT ? OFFSET ?",
                    (type_filter, limit, offset)
                )
            else:
                cursor.execute(
                    "SELECT * FROM devices ORDER BY last_seen DESC LIMIT ? OFFSET ?",
                    (limit, offset)
                )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def update(self, mac: str, **kwargs) -> Optional[dict]:
        """更新设备信息"""
        if not kwargs:
            return self.get_by_mac(mac)

        allowed_fields = {'ip', 'type', 'vendor', 'risk_score', 'last_seen'}
        update_fields = {k: v for k, v in kwargs.items() if k in allowed_fields}

        if not update_fields:
            return self.get_by_mac(mac)

        set_clause = ", ".join([f"{k} = ?" for k in update_fields.keys()])
        values = list(update_fields.values()) + [mac]

        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                f"UPDATE devices SET {set_clause} WHERE mac = ?",
                values
            )
            conn.commit()
            return self.get_by_mac(mac)
        finally:
            conn.close()

    def upsert(self, mac: str, ip: str = None, type: str = None,
               vendor: str = None, risk_score: float = 0.0,
               last_seen: float = None) -> dict:
        """插入或更新设备"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            now = datetime.now().timestamp()
            cursor.execute(
                """
                INSERT INTO devices (mac, ip, type, vendor, risk_score, last_seen, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(mac) DO UPDATE SET
                    ip = COALESCE(excluded.ip, ip),
                    type = COALESCE(excluded.type, type),
                    vendor = COALESCE(excluded.vendor, vendor),
                    risk_score = COALESCE(excluded.risk_score, risk_score),
                    last_seen = COALESCE(excluded.last_seen, last_seen)
                """,
                (mac, ip, type, vendor, risk_score, last_seen or now, now)
            )
            conn.commit()
            return self.get_by_mac(mac)
        finally:
            conn.close()

    def delete(self, mac: str) -> bool:
        """删除设备"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM devices WHERE mac = ?", (mac,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()


class AlertRepository:
    """告警数据仓储"""

    def __init__(self):
        self.db_path = get_db_path()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def create(self, device_mac: str, type: str, severity: str,
               score: float, description: str = None,
               recommendation: str = None, created_at: float = None) -> dict:
        """创建告警记录"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            now = created_at or datetime.now().timestamp()
            cursor.execute(
                """
                INSERT INTO alerts (device_mac, type, severity, score, description, recommendation, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (device_mac, type, severity, score, description, recommendation, now)
            )
            conn.commit()
            return self.get_by_id(cursor.lastrowid)
        finally:
            conn.close()

    def get_by_id(self, alert_id: int) -> Optional[dict]:
        """根据ID获取告警"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_alerts(self, device_mac: str = None, severity: str = None,
                    start_time: float = None, limit: int = 100,
                    offset: int = 0) -> list:
        """获取告警列表"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM alerts WHERE 1=1"
            params = []

            if device_mac:
                query += " AND device_mac = ?"
                params.append(device_mac)
            if severity:
                query += " AND severity = ?"
                params.append(severity)
            if start_time:
                query += " AND created_at >= ?"
                params.append(start_time)

            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def count_by_device(self, device_mac: str) -> int:
        """统计设备告警数量"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) as count FROM alerts WHERE device_mac = ?",
                (device_mac,)
            )
            row = cursor.fetchone()
            return row['count'] if row else 0
        finally:
            conn.close()

    def get_device_alerts(self, device_mac: str, limit: int = 50) -> list:
        """获取设备的所有告警"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM alerts WHERE device_mac = ? ORDER BY created_at DESC LIMIT ?",
                (device_mac, limit)
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def delete(self, alert_id: int) -> bool:
        """删除告警"""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM alerts WHERE id = ?", (alert_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()