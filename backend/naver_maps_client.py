"""
Naver Maps API 클라이언트
실시간 혼잡도 데이터 조회
"""
import os
import requests
from typing import Dict, Optional
from datetime import datetime

class NaverMapsClient:
    def __init__(self):
        # 환경 변수에서 API 키 로드
        self.client_id = os.getenv('NAVER_CLIENT_ID', 'your_client_id')
        self.client_secret = os.getenv('NAVER_CLIENT_SECRET', 'your_client_secret')
        self.base_url = 'https://openapi.naver.com/v1'
        
        # 캐시 (실제로는 Redis 사용 권장)
        self.cache = {}
    
    def get_congestion(self, lat: float, lng: float) -> Dict:
        """
        특정 위치의 혼잡도 조회
        실제 Naver Maps API는 혼잡도 직접 제공하지 않으므로
        시뮬레이션 데이터 반환
        """
        # 캐시 확인
        cache_key = f"{lat:.4f},{lng:.4f}"
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            # 5분 이내 캐시면 사용
            if (datetime.now() - cached_data['cached_at']).seconds < 300:
                return cached_data['data']
        
        # 실제 API 호출 (시뮬레이션)
        # Naver Maps API는 혼잡도 직접 제공하지 않으므로
        # 장소 검색 API를 사용하여 인기 장소 정보 활용
        
        try:
            # 장소 검색 API 호출
            headers = {
                'X-Naver-Client-Id': self.client_id,
                'X-Naver-Client-Secret': self.client_secret
            }
            
            # 좌표를 주소로 변환 (Geocoding)
            geocode_url = f"{self.base_url}/map/geocode"
            params = {
                'query': f"{lat},{lng}",
                'output': 'json'
            }
            
            # 실제 API 호출 대신 시뮬레이션
            # 실제 환경에서는 아래 주석 해제
            # response = requests.get(geocode_url, headers=headers, params=params)
            # data = response.json()
            
            # 시뮬레이션: 시간대별 가상 혼잡도
            current_hour = datetime.now().hour
            
            # 시간대별 기본 혼잡도
            if 18 <= current_hour < 22:  # 저녁
                base_congestion = 70
            elif 12 <= current_hour < 14:  # 점심
                base_congestion = 60
            elif 14 <= current_hour < 18:  # 오후
                base_congestion = 50
            else:  # 오전/심야
                base_congestion = 30
            
            # 위치별 보정 (홍대, 강남 등은 더 혼잡)
            if 37.55 <= lat <= 37.57 and 126.92 <= lng <= 126.94:  # 홍대 근처
                base_congestion += 15
            elif 37.49 <= lat <= 37.51 and 127.02 <= lng <= 127.04:  # 강남 근처
                base_congestion += 10
            
            # 랜덤 변동 (-10 ~ +10)
            import random
            congestion_level = max(0, min(100, base_congestion + random.randint(-10, 10)))
            
            result = {
                'level': congestion_level,
                'status': 'normal' if congestion_level < 60 else 'crowded' if congestion_level < 80 else 'very_crowded',
                'timestamp': datetime.now().isoformat(),
                'lat': lat,
                'lng': lng
            }
            
            # 캐시 저장
            self.cache[cache_key] = {
                'data': result,
                'cached_at': datetime.now()
            }
            
            return result
            
        except Exception as e:
            print(f"Error fetching congestion: {e}")
            # 기본값 반환
            return {
                'level': 50,
                'status': 'unknown',
                'timestamp': datetime.now().isoformat(),
                'lat': lat,
                'lng': lng
            }
    
    def search_places(self, query: str, limit: int = 5) -> list:
        """장소 검색"""
        try:
            headers = {
                'X-Naver-Client-Id': self.client_id,
                'X-Naver-Client-Secret': self.client_secret
            }
            
            url = f"{self.base_url}/search/local.json"
            params = {
                'query': query,
                'display': limit
            }
            
            # 실제 API 호출 대신 시뮬레이션
            # response = requests.get(url, headers=headers, params=params)
            # return response.json().get('items', [])
            
            # 시뮬레이션 데이터
            return []
            
        except Exception as e:
            print(f"Error searching places: {e}")
            return []
