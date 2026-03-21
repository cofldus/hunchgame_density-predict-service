"""
데이터베이스 관리 모듈
SQLite 데이터베이스 CRUD 작업
"""
import sqlite3
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional

class DatabaseManager:
    def __init__(self, db_path='../database/app.db'):
        """데이터베이스 관리자 초기화"""
        # 절대 경로로 변환
        if not os.path.isabs(db_path):
            db_path = os.path.join(os.path.dirname(__file__), db_path)
        
        self.db_path = db_path
        self.ensure_db_directory()
    
    def ensure_db_directory(self):
        """데이터베이스 디렉토리 생성"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
    
    def get_connection(self):
        """데이터베이스 연결 반환"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """데이터베이스 스키마 초기화"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 사용자 위치 로그 테이블 (FP-Growth 학습용)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS location_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                lat REAL NOT NULL,
                lng REAL NOT NULL,
                place_name TEXT,
                age TEXT,
                gender TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 인덱스 생성
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_user_timestamp 
            ON location_logs(user_id, timestamp)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_timestamp 
            ON location_logs(timestamp)
        ''')
        
        # 사용자 제보 테이블
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                lat REAL NOT NULL,
                lng REAL NOT NULL,
                congestion_level INTEGER NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_location_time 
            ON user_reports(lat, lng, timestamp)
        ''')
        
        # 혼잡도 캐시 테이블
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS congestion_cache (
                place_id TEXT PRIMARY KEY,
                lat REAL NOT NULL,
                lng REAL NOT NULL,
                congestion_level INTEGER NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_cache_timestamp 
            ON congestion_cache(timestamp)
        ''')
        
        # 사용자 설정 테이블
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                user_id TEXT PRIMARY KEY,
                weights_congestion REAL DEFAULT 0.4,
                weights_distance REAL DEFAULT 0.3,
                weights_similarity REAL DEFAULT 0.2,
                weights_time REAL DEFAULT 0.1,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # WAL 모드 활성화 (동시성 향상)
        cursor.execute('PRAGMA journal_mode=WAL')
        
        conn.commit()
        conn.close()
        print("Database initialized successfully")
    
    def save_location_log(self, user_id: str, lat: float, lng: float, 
                         place_name: Optional[str] = None, 
                         age: Optional[str] = None, 
                         gender: Optional[str] = None) -> int:
        """사용자 위치 로그 저장"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO location_logs (user_id, lat, lng, place_name, age, gender)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, lat, lng, place_name, age, gender))
        
        log_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return log_id
    
    def get_location_logs(self, user_id: Optional[str] = None, 
                         limit: int = 10000) -> List[Dict]:
        """위치 로그 조회"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if user_id:
            cursor.execute('''
                SELECT * FROM location_logs
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (user_id, limit))
        else:
            cursor.execute('''
                SELECT * FROM location_logs
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def save_user_report(self, user_id: str, lat: float, lng: float, 
                        congestion_level: int) -> int:
        """사용자 제보 저장"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 같은 장소 10분 내 중복 제보 방지 (SQLite CURRENT_TIMESTAMP는 UTC 기준)
        ten_min_ago = (datetime.utcnow() - timedelta(minutes=10)).strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
            SELECT id FROM user_reports
            WHERE user_id = ? AND lat = ? AND lng = ? AND timestamp > ?
        ''', (user_id, lat, lng, ten_min_ago))
        
        if cursor.fetchone():
            conn.close()
            raise ValueError("Already reported within 10 minutes")
        
        cursor.execute('''
            INSERT INTO user_reports (user_id, lat, lng, congestion_level)
            VALUES (?, ?, ?, ?)
        ''', (user_id, lat, lng, congestion_level))
        
        report_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return report_id
    
    def get_user_reports(self, lat: float, lng: float, 
                        minutes: int = 10, radius: float = 0.001) -> List[Dict]:
        """특정 위치 주변의 사용자 제보 조회"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        time_threshold = (datetime.utcnow() - timedelta(minutes=minutes)).strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute('''
            SELECT * FROM user_reports
            WHERE ABS(lat - ?) < ? AND ABS(lng - ?) < ? AND timestamp > ?
            ORDER BY timestamp DESC
        ''', (lat, radius, lng, radius, time_threshold))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def save_congestion_cache(self, place_id: str, lat: float, lng: float, 
                              congestion_level: int):
        """혼잡도 캐시 저장"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO congestion_cache 
            (place_id, lat, lng, congestion_level, timestamp)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (place_id, lat, lng, congestion_level))
        
        conn.commit()
        conn.close()
    
    def get_congestion_cache(self, place_id: str, max_age_minutes: int = 30) -> Optional[Dict]:
        """혼잡도 캐시 조회"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        time_threshold = (datetime.utcnow() - timedelta(minutes=max_age_minutes)).strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute('''
            SELECT * FROM congestion_cache
            WHERE place_id = ? AND timestamp > ?
        ''', (place_id, time_threshold))
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def cleanup_old_logs(self, days: int = 90):
        """오래된 로그 정리"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        time_threshold = (datetime.utcnow() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute('''
            DELETE FROM location_logs WHERE timestamp < ?
        ''', (time_threshold,))
        
        deleted_count = cursor.rowcount
        conn.commit()
        
        # VACUUM으로 디스크 공간 회수
        cursor.execute('VACUUM')
        
        conn.close()
        return deleted_count
