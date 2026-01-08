"""
샘플 데이터 생성 스크립트 (테스트용)
"""
from database import DatabaseManager
import random
from datetime import datetime, timedelta

def generate_sample_data():
    """샘플 위치 로그 데이터 생성"""
    db_manager = DatabaseManager()
    db_manager.init_database()
    
    # 주요 장소 좌표
    places = {
        '홍대': (37.5563, 126.9236),
        '강남': (37.4979, 127.0276),
        '이태원': (37.5345, 126.9947),
        '명동': (37.5636, 126.9826),
        '신촌': (37.5551, 126.9368),
        '연남동': (37.5640, 126.9230),
        '코엑스': (37.5125, 127.0588),
    }
    
    place_names = list(places.keys())
    ages = ['10s', '20s', '30s', '40s']
    genders = ['M', 'F']
    
    # 100명의 사용자 데이터 생성
    for user_id in range(1, 101):
        age = random.choice(ages)
        gender = random.choice(genders)
        
        # 각 사용자당 10-30개의 이동 로그 생성
        num_logs = random.randint(10, 30)
        base_time = datetime.now() - timedelta(days=random.randint(0, 30))
        
        for i in range(num_logs):
            place_name = random.choice(place_names)
            lat, lng = places[place_name]
            
            # 시간대별 이동 패턴 시뮬레이션
            hour = random.randint(6, 23)
            timestamp = base_time + timedelta(
                days=i // 5,
                hours=hour,
                minutes=random.randint(0, 59)
            )
            
            db_manager.save_location_log(
                user_id=f'user_{user_id}',
                lat=lat,
                lng=lng,
                place_name=place_name,
                age=age,
                gender=gender
            )
    
    print(f"Generated sample data for 100 users")
    print(f"Total logs: ~{100 * 20} entries")

if __name__ == '__main__':
    generate_sample_data()
