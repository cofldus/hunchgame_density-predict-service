"""
추천 시스템 모듈
혼잡도·거리·유사도·시간대 가중치 기반 장소 추천
"""
import math
from typing import List, Dict, Optional
from datetime import datetime
from database import DatabaseManager
from naver_maps_client import NaverMapsClient

class RecommendationEngine:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.naver_client = NaverMapsClient()
        
        # 기본 가중치
        self.default_weights = {
            'congestion': 0.4,
            'distance': 0.3,
            'similarity': 0.2,
            'time': 0.1
        }
        
        # 서울시 주요 지역 좌표
        self.major_places = {
            '홍대': {'lat': 37.5563, 'lng': 126.9236},
            '강남': {'lat': 37.4979, 'lng': 127.0276},
            '이태원': {'lat': 37.5345, 'lng': 126.9947},
            '명동': {'lat': 37.5636, 'lng': 126.9826},
            '신촌': {'lat': 37.5551, 'lng': 126.9368},
            '연남동': {'lat': 37.5640, 'lng': 126.9230},
            '코엑스': {'lat': 37.5125, 'lng': 127.0588},
            '올림픽공원': {'lat': 37.5213, 'lng': 127.1223},
            '한강공원': {'lat': 37.5172, 'lng': 126.9434},
        }
    
    def get_distance(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """두 지점 간 거리 계산 (km)"""
        R = 6371  # 지구 반지름 (km)
        
        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)
        
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlng / 2) ** 2)
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance = R * c
        
        return distance
    
    def calculate_congestion_score(self, congestion_level: int) -> float:
        """혼잡도 점수 계산 (0-100, 낮을수록 높은 점수)"""
        return max(0, 100 - congestion_level)
    
    def calculate_distance_score(self, distance_km: float) -> float:
        """거리 점수 계산 (0-100, 가까울수록 높은 점수)"""
        # 지수 감쇠 함수 사용
        if distance_km <= 0:
            return 100
        score = 100 * math.exp(-distance_km / 2)
        return max(0, score)
    
    def calculate_similarity_score(self, place1: str, place2: str) -> float:
        """장소 유사도 점수 계산 (간단한 구현)"""
        # 실제로는 Word2Vec 또는 카테고리 기반 유사도 사용
        # 여기서는 간단히 같은 지역이면 높은 점수
        if place1 == place2:
            return 100
        
        # 지역명 매칭 (예: 홍대-연남동은 가까움)
        region_groups = [
            ['홍대', '연남동', '신촌'],
            ['강남', '코엑스'],
            ['이태원', '명동'],
            ['올림픽공원', '한강공원']
        ]
        
        for group in region_groups:
            if place1 in group and place2 in group:
                return 70
        
        return 30  # 기본 유사도
    
    def calculate_time_score(self, place_name: str, current_hour: int) -> float:
        """시간대 적합성 점수 계산"""
        # 시간대별 장소 선호도 (간단한 구현)
        time_preferences = {
            'morning': ['코엑스', '올림픽공원', '한강공원'],
            'lunch': ['강남', '명동', '신촌'],
            'afternoon': ['홍대', '연남동', '강남'],
            'evening': ['홍대', '이태원', '강남'],
            'night': ['홍대', '이태원']
        }
        
        if 6 <= current_hour < 12:
            period = 'morning'
        elif 12 <= current_hour < 14:
            period = 'lunch'
        elif 14 <= current_hour < 18:
            period = 'afternoon'
        elif 18 <= current_hour < 22:
            period = 'evening'
        else:
            period = 'night'
        
        preferred_places = time_preferences.get(period, [])
        
        if place_name in preferred_places:
            return 100
        else:
            return 50
    
    def adjust_weights_by_time(self, base_weights: Dict, current_hour: int) -> Dict:
        """시간대에 따른 가중치 조정"""
        weights = base_weights.copy()
        
        # 저녁 시간대: 혼잡도 가중치 상향
        if 18 <= current_hour < 22:
            weights['congestion'] *= 1.5
            weights['distance'] *= 0.8
        # 점심 시간대: 거리 가중치 상향
        elif 12 <= current_hour < 14:
            weights['distance'] *= 1.5
            weights['congestion'] *= 0.8
        
        # 정규화
        total = sum(weights.values())
        return {k: v / total for k, v in weights.items()}
    
    def get_recommendations(self, user_lat: float, user_lng: float,
                          user_id: Optional[str] = None,
                          age: Optional[str] = None,
                          gender: Optional[str] = None,
                          limit: int = 5) -> List[Dict]:
        """추천 장소 계산"""
        current_hour = datetime.now().hour
        
        # 사용자 가중치 조회 (없으면 기본값)
        weights = self.default_weights.copy()
        if user_id:
            # 실제로는 DB에서 조회
            pass
        
        # 시간대별 가중치 조정
        weights = self.adjust_weights_by_time(weights, current_hour)
        
        recommendations = []
        
        # 주요 장소들에 대해 점수 계산
        for place_name, place_coords in self.major_places.items():
            place_lat = place_coords['lat']
            place_lng = place_coords['lng']
            
            # 거리 계산
            distance = self.get_distance(user_lat, user_lng, place_lat, place_lng)
            
            # 혼잡도 조회
            congestion_data = self.naver_client.get_congestion(place_lat, place_lng)
            congestion_level = congestion_data.get('level', 50)
            
            # 사용자 제보 보정
            user_reports = self.db_manager.get_user_reports(place_lat, place_lng, minutes=10)
            if user_reports:
                report_levels = [r['congestion_level'] * 20 for r in user_reports]
                avg_report = sum(report_levels) / len(report_levels)
                congestion_level = int(congestion_level * 0.3 + avg_report * 0.7)
            
            # 위험 수준 필터링 (80% 이상 혼잡 시 제외)
            if congestion_level >= 80:
                continue
            
            # 각 점수 계산
            congestion_score = self.calculate_congestion_score(congestion_level)
            distance_score = self.calculate_distance_score(distance)
            similarity_score = self.calculate_similarity_score('현재위치', place_name)
            time_score = self.calculate_time_score(place_name, current_hour)
            
            # 최종 점수 계산
            total_score = (
                congestion_score * weights['congestion'] +
                distance_score * weights['distance'] +
                similarity_score * weights['similarity'] +
                time_score * weights['time']
            )
            
            recommendations.append({
                'name': place_name,
                'lat': place_lat,
                'lng': place_lng,
                'distance': round(distance, 2),
                'congestion': congestion_level,
                'score': round(total_score, 2),
                'scores': {
                    'congestion': round(congestion_score, 2),
                    'distance': round(distance_score, 2),
                    'similarity': round(similarity_score, 2),
                    'time': round(time_score, 2)
                }
            })
        
        # 점수 순 정렬
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return recommendations[:limit]
