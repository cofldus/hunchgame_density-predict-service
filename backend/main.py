"""
메인 API 서버
Flask 기반 REST API 서버
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime, timedelta
from recommendation import RecommendationEngine
from fp_growth_analyzer import FPGrowthAnalyzer
from naver_maps_client import NaverMapsClient
from database import DatabaseManager

app = Flask(__name__)
CORS(app)

# 전역 변수
db_manager = DatabaseManager()
recommendation_engine = RecommendationEngine(db_manager)
fp_analyzer = FPGrowthAnalyzer(db_manager)
naver_client = NaverMapsClient()

@app.route('/api/health', methods=['GET'])
def health_check():
    """서버 상태 확인"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/congestion', methods=['GET'])
def get_congestion():
    """특정 위치의 혼잡도 조회"""
    lat = request.args.get('lat', type=float)
    lng = request.args.get('lng', type=float)
    
    if not lat or not lng:
        return jsonify({'error': 'lat and lng required'}), 400
    
    # Naver Maps API에서 혼잡도 조회
    congestion_data = naver_client.get_congestion(lat, lng)
    
    # 사용자 제보 데이터 보정
    user_reports = db_manager.get_user_reports(lat, lng, minutes=10)
    if user_reports:
        congestion_data = adjust_with_user_reports(congestion_data, user_reports)
    
    return jsonify(congestion_data)

@app.route('/api/congestion/batch', methods=['POST'])
def get_congestion_batch():
    """여러 위치의 혼잡도 일괄 조회"""
    data = request.json
    locations = data.get('locations', [])
    
    results = []
    for loc in locations:
        lat, lng = loc.get('lat'), loc.get('lng')
        if lat and lng:
            congestion = naver_client.get_congestion(lat, lng)
            user_reports = db_manager.get_user_reports(lat, lng, minutes=10)
            if user_reports:
                congestion = adjust_with_user_reports(congestion, user_reports)
            results.append({
                'lat': lat,
                'lng': lng,
                'congestion': congestion.get('level', 0),
                'timestamp': congestion.get('timestamp')
            })
    
    return jsonify({'results': results})

@app.route('/api/recommendations', methods=['POST'])
def get_recommendations():
    """사용자 위치 기반 추천 장소 조회"""
    data = request.json
    user_lat = data.get('lat')
    user_lng = data.get('lng')
    user_id = data.get('user_id')
    age = data.get('age')
    gender = data.get('gender')
    
    if not user_lat or not user_lng:
        return jsonify({'error': 'lat and lng required'}), 400
    
    # 추천 엔진 실행
    recommendations = recommendation_engine.get_recommendations(
        user_lat=user_lat,
        user_lng=user_lng,
        user_id=user_id,
        age=age,
        gender=gender,
        limit=5
    )
    
    return jsonify({
        'recommendations': recommendations,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/user/report', methods=['POST'])
def submit_user_report():
    """사용자 혼잡도 제보"""
    data = request.json
    user_id = data.get('user_id')
    lat = data.get('lat')
    lng = data.get('lng')
    congestion_level = data.get('congestion_level')  # 1-5
    
    if not all([user_id, lat, lng, congestion_level]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    # 제보 저장
    report_id = db_manager.save_user_report(
        user_id=user_id,
        lat=lat,
        lng=lng,
        congestion_level=congestion_level
    )
    
    return jsonify({
        'success': True,
        'report_id': report_id
    })

@app.route('/api/user/location', methods=['POST'])
def save_user_location():
    """사용자 위치 로그 저장 (FP-Growth 학습용)"""
    data = request.json
    user_id = data.get('user_id')
    lat = data.get('lat')
    lng = data.get('lng')
    place_name = data.get('place_name')
    age = data.get('age')
    gender = data.get('gender')
    
    if not all([user_id, lat, lng]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    # 위치 로그 저장
    log_id = db_manager.save_location_log(
        user_id=user_id,
        lat=lat,
        lng=lng,
        place_name=place_name,
        age=age,
        gender=gender
    )
    
    return jsonify({
        'success': True,
        'log_id': log_id
    })

@app.route('/api/patterns', methods=['GET'])
def get_patterns():
    """FP-Growth 기반 이동 패턴 조회"""
    age = request.args.get('age')
    gender = request.args.get('gender')
    time_period = request.args.get('time_period', 'all')  # morning, lunch, afternoon, evening, night, all
    
    patterns = fp_analyzer.get_patterns(
        age=age,
        gender=gender,
        time_period=time_period
    )
    
    return jsonify({
        'patterns': patterns,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/patterns/train', methods=['POST'])
def train_patterns():
    """FP-Growth 모델 재학습"""
    result = fp_analyzer.train_model()
    return jsonify(result)

def adjust_with_user_reports(api_data, user_reports):
    """API 데이터와 사용자 제보를 가중 평균으로 보정"""
    api_level = api_data.get('level', 0)
    
    if not user_reports:
        return api_data
    
    # 제보를 0-100 스케일로 변환 (1-5 -> 0-100)
    report_levels = [r['congestion_level'] * 20 for r in user_reports]
    avg_report = sum(report_levels) / len(report_levels)
    
    # 가중 평균: API 30%, 제보 70%
    adjusted_level = int(api_level * 0.3 + avg_report * 0.7)
    
    api_data['level'] = adjusted_level
    api_data['user_reports_count'] = len(user_reports)
    api_data['confidence'] = 'high' if len(user_reports) >= 3 else 'medium'
    
    return api_data

if __name__ == '__main__':
    # 데이터베이스 초기화
    db_manager.init_database()
    
    # 개발 서버 실행
    app.run(host='0.0.0.0', port=5000, debug=True)
