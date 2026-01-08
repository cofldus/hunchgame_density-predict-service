"""
데이터베이스 초기화 스크립트
"""
from database import DatabaseManager

if __name__ == '__main__':
    print("Initializing database...")
    db_manager = DatabaseManager()
    db_manager.init_database()
    print("Database initialized successfully!")
