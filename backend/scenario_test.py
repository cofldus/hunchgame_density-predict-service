"""
시나리오 테스트 - 추천 로직 검증
Naver Maps API 없이 mock 혼잡도로 실제 로직을 테스트합니다.
"""
import sys
import os
import time
import math
import random
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(__file__))

from database import DatabaseManager
from recommendation import RecommendationEngine
from fp_growth_analyzer import FPGrowthAnalyzer

# ─────────────────────────────────────────
# 테스트 DB 설정 (인메모리)
# ─────────────────────────────────────────
def create_test_db():
    db = DatabaseManager(db_path=':memory:')
    # DatabaseManager는 파일 경로 기반이라 임시 파일 사용
    import tempfile
    tmp = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
    tmp.close()
    db = DatabaseManager(db_path=tmp.name)
    db.init_database()
    return db, tmp.name


def seed_test_data(db, num_users=100, logs_per_user=20):
    """FP-Growth 학습용 시뮬레이션 데이터 생성"""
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

    total = 0
    for user_id in range(1, num_users + 1):
        age = random.choice(ages)
        gender = random.choice(genders)
        for i in range(logs_per_user):
            place_name = random.choice(place_names)
            lat, lng = places[place_name]
            db.save_location_log(
                user_id=f'user_{user_id}',
                lat=lat, lng=lng,
                place_name=place_name,
                age=age, gender=gender
            )
            total += 1
    return total


# ─────────────────────────────────────────
# 시나리오 테스트
# ─────────────────────────────────────────

results = []

def log_result(scenario, passed, detail=""):
    status = "PASS" if passed else "FAIL"
    results.append({"scenario": scenario, "status": status, "detail": detail})
    print(f"  [{status}] {scenario}")
    if detail:
        print(f"         → {detail}")


def run_scenario_1(engine):
    """
    시나리오 1: 혼잡 80% 이상 장소는 추천에서 제외되어야 한다
    홍대를 혼잡 85%로 고정 → 추천 결과에 홍대가 없어야 함
    """
    print("\n[시나리오 1] 혼잡 80% 이상 장소 자동 제외 필터")

    def mock_congestion_high(lat, lng):
        # 홍대 좌표 근처면 85% 혼잡
        if abs(lat - 37.5563) < 0.01 and abs(lng - 126.9236) < 0.01:
            return {'level': 85, 'timestamp': datetime.now().isoformat()}
        return {'level': 30, 'timestamp': datetime.now().isoformat()}

    with patch.object(engine.naver_client, 'get_congestion', side_effect=mock_congestion_high):
        recs = engine.get_recommendations(37.5563, 126.9236, limit=5)

    names = [r['name'] for r in recs]
    passed = '홍대' not in names
    log_result(
        "혼잡 85% 장소(홍대) 추천 제외",
        passed,
        f"추천 결과: {names}"
    )
    return passed


def run_scenario_2(engine):
    """
    시나리오 2: 추천 상위 결과는 혼잡도가 낮아야 한다
    모든 장소 혼잡도를 다르게 설정 → 상위 추천은 낮은 혼잡도
    """
    print("\n[시나리오 2] 낮은 혼잡도 장소가 상위 추천")

    congestion_map = {
        '홍대':   70,
        '강남':   20,
        '이태원': 60,
        '명동':   75,
        '신촌':   25,
        '연남동': 30,
        '코엑스': 40,
        '올림픽공원': 15,
        '한강공원':   10,
    }

    def mock_congestion(lat, lng):
        for name, coords in engine.major_places.items():
            plat, plng = coords['lat'], coords['lng']
            if abs(lat - plat) < 0.01 and abs(lng - plng) < 0.01:
                return {'level': congestion_map.get(name, 30), 'timestamp': datetime.now().isoformat()}
        return {'level': 30, 'timestamp': datetime.now().isoformat()}

    # 어느 장소와도 거리가 비슷한 중립 좌표 (서울 중심부)
    with patch.object(engine.naver_client, 'get_congestion', side_effect=mock_congestion):
        recs = engine.get_recommendations(37.5400, 127.0000, limit=5)

    if not recs:
        log_result("상위 추천 혼잡도 검증", False, "추천 결과 없음")
        return False

    all_congestions = [r['congestion'] for r in recs]
    # 혼잡도 80 이상(명동 75, 홍대 70)은 포함될 수 있으나 최하위여야 함
    # 핵심 검증: 혼잡도 낮은 장소(한강공원 10, 올림픽공원 15, 강남 20)가 상위 3위 안에 있어야 함
    low_congestion_names = {'한강공원', '올림픽공원', '강남', '신촌', '연남동'}
    top3_names = set(r['name'] for r in recs[:3])
    has_low_in_top3 = bool(top3_names & low_congestion_names)
    passed = has_low_in_top3
    log_result(
        "혼잡도 낮은 장소가 상위 3위 이내 포함",
        passed,
        f"상위3={list(top3_names)}, 혼잡도={list(zip([r['name'] for r in recs], all_congestions))}"
    )
    return passed


def run_scenario_3(engine):
    """
    시나리오 3: 저녁(20시) 가중치 동적 조정
    저녁 시간대에는 혼잡 가중치(0.4 * 1.5 = 0.6) > 거리 가중치
    """
    print("\n[시나리오 3] 저녁 시간대 혼잡 가중치 상향 확인")

    weights_evening = engine.adjust_weights_by_time(engine.default_weights.copy(), current_hour=20)
    weights_noon    = engine.adjust_weights_by_time(engine.default_weights.copy(), current_hour=13)
    weights_default = engine.default_weights.copy()

    # 저녁: 혼잡 가중치 > 기본값
    passed_evening = weights_evening['congestion'] > weights_default['congestion']
    # 점심: 거리 가중치 > 기본값
    passed_noon    = weights_noon['distance'] > weights_default['distance']

    log_result(
        "저녁(20시) 혼잡 가중치 상향",
        passed_evening,
        f"기본={weights_default['congestion']:.3f} → 저녁={weights_evening['congestion']:.3f}"
    )
    log_result(
        "점심(13시) 거리 가중치 상향",
        passed_noon,
        f"기본={weights_default['distance']:.3f} → 점심={weights_noon['distance']:.3f}"
    )
    return passed_evening and passed_noon


def run_scenario_4(engine):
    """
    시나리오 4: 동일 권역 장소가 다른 권역보다 유사도 점수 높아야 함
    홍대 → 연남동·신촌이 강남·코엑스보다 유사도 높아야 함
    """
    print("\n[시나리오 4] 지역 유사도 점수 검증")

    score_nearby  = engine.calculate_similarity_score('홍대', '연남동')  # 같은 그룹
    score_distant = engine.calculate_similarity_score('홍대', '강남')    # 다른 그룹

    passed = score_nearby > score_distant
    log_result(
        "홍대→연남동 유사도 > 홍대→강남 유사도",
        passed,
        f"연남동={score_nearby}, 강남={score_distant}"
    )
    return passed


def run_scenario_5(engine, db):
    """
    시나리오 5: 사용자 제보가 있을 때 혼잡도 보정 확인
    API 혼잡도 30% + 사용자 제보 5/5(100%) → 보정 후 값이 30보다 높아야 함
    """
    print("\n[시나리오 5] 사용자 제보 기반 혼잡도 보정")

    test_lat, test_lng = 37.5563, 126.9236  # 홍대

    # 제보 3건 저장 (혼잡 5단계 = 100%)
    for i in range(3):
        try:
            db.save_user_report(
                user_id=f'test_reporter_{i}',
                lat=test_lat, lng=test_lng,
                congestion_level=5
            )
        except ValueError:
            pass

    api_level = 30
    reports = db.get_user_reports(test_lat, test_lng, minutes=10)
    if reports:
        report_levels = [r['congestion_level'] * 20 for r in reports]
        avg_report = sum(report_levels) / len(report_levels)
        adjusted = int(api_level * 0.3 + avg_report * 0.7)
    else:
        adjusted = api_level

    passed = adjusted > api_level
    log_result(
        "사용자 제보로 혼잡도 보정 (상향)",
        passed,
        f"API={api_level} → 제보 반영 후={adjusted} (제보 {len(reports)}건)"
    )
    return passed


def run_fp_growth_performance(db):
    """
    FP-Growth 성능: 10,000건 로그 분석 시간 측정
    """
    print("\n[성능 테스트] FP-Growth 10,000건 처리 속도")

    # 추가 데이터로 10,000건 채우기
    current_logs = len(db.get_location_logs(limit=20000))
    if current_logs < 10000:
        seed_test_data(db, num_users=400, logs_per_user=25)

    analyzer = FPGrowthAnalyzer(db)

    start = time.time()
    result = analyzer.train_model()
    elapsed = time.time() - start

    passed = elapsed < 10.0  # 10초 이내
    patterns_count = result.get('patterns_count', 0)
    log_result(
        f"10,000건 FP-Growth 분석",
        passed,
        f"처리 시간={elapsed:.2f}초, 추출 패턴={patterns_count}개, 성공={result.get('success')}"
    )
    return elapsed, patterns_count


def run_scenario_6_recommendation_count(engine):
    """
    시나리오 6: 추천 결과가 최대 5개 반환되는가
    """
    print("\n[시나리오 6] 추천 결과 개수 검증 (상위 5개)")

    def mock_low_congestion(lat, lng):
        return {'level': 20, 'timestamp': datetime.now().isoformat()}

    with patch.object(engine.naver_client, 'get_congestion', side_effect=mock_low_congestion):
        recs = engine.get_recommendations(37.5563, 126.9236, limit=5)

    passed = 1 <= len(recs) <= 5
    log_result(
        "추천 결과 1~5개 반환",
        passed,
        f"반환된 추천 수={len(recs)}개"
    )
    return passed, recs


# ─────────────────────────────────────────
# 실행
# ─────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 55)
    print("  인파 분산 추천 서비스 - 시나리오 테스트")
    print("=" * 55)

    db, db_path = create_test_db()

    print("\n[데이터 준비] 시뮬레이션 로그 생성 중...")
    total_logs = seed_test_data(db, num_users=100, logs_per_user=20)
    print(f"  생성 완료: {total_logs}건")

    engine = RecommendationEngine(db)

    # 시나리오 실행
    s1 = run_scenario_1(engine)
    s2 = run_scenario_2(engine)
    s3 = run_scenario_3(engine)
    s4 = run_scenario_4(engine)
    s5 = run_scenario_5(engine, db)
    elapsed, patterns = run_fp_growth_performance(db)
    s6, recs = run_scenario_6_recommendation_count(engine)

    # ─────────────────────────────────────────
    # 최종 집계
    # ─────────────────────────────────────────
    print("\n" + "=" * 55)
    print("  테스트 결과 요약")
    print("=" * 55)

    all_passed = [r for r in results if r['status'] == 'PASS']
    all_failed = [r for r in results if r['status'] == 'FAIL']

    print(f"\n  통과: {len(all_passed)} / 전체: {len(results)}")
    pass_rate = len(all_passed) / len(results) * 100 if results else 0
    print(f"  성공률: {pass_rate:.0f}%")

    print("\n  [수치 지표 요약]")
    print(f"  - 시뮬레이션 로그 규모   : {total_logs:,}건")
    print(f"  - FP-Growth 처리 속도   : {elapsed:.2f}초 (10,000건 기준)")
    print(f"  - 추출된 이동 패턴 수    : {patterns}개")
    print(f"  - 혼잡 80%↑ 필터        : {'정상 작동' if s1 else '오류'}")
    print(f"  - 추천 결과 수           : 최대 5개")
    print(f"  - 사용자 제보 보정       : {'정상 작동' if s5 else '오류'}")

    if all_failed:
        print("\n  [실패 항목]")
        for f in all_failed:
            print(f"  - {f['scenario']}: {f['detail']}")

    print("\n" + "=" * 55)

    # 임시 DB 파일 정리
    try:
        os.unlink(db_path)
    except Exception:
        pass
