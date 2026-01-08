# HunchGame Density Predict Service

## 📍 프로젝트 소개

도심 내 군중 밀집도 데이터를 기반으로 실시간 장소 추천 및 위험 지역 알림 기능을 제공하는 위치 기반 서비스입니다.

**성신여자대학교 소프트웨어 경진대회 장려상 수상**

### 핵심 목표

- AI 기반 인구 밀집도 예측 및 개인화된 대안 장소 추천 시스템 개발
- 혼잡 지역을 사전에 예측하고 대체 공간 추천해 압사 사고 예방
- 도심 내 혼잡한 지역을 피하고자 하는 사용자 지원

## 🛠 기술 스택

### 백엔드
- **Python 3.8+**
- **Flask** - REST API 서버
- **Pandas, NumPy** - 데이터 처리
- **Scikit-learn** - 머신러닝
- **MLxtend** - FP-Growth 알고리즘
- **SQLite** - 로컬 데이터베이스

### 프론트엔드
- **React Native** - 크로스 플랫폼 모바일 앱
- **React Native Maps** - 지도 시각화
- **SQLite Storage** - 로컬 데이터 저장

### 외부 API
- **Naver Maps API** - 실시간 혼잡도 데이터

## 🏗 프로젝트 구조

```
hunchgame_density-predict-service/
├── backend/                 # Python 백엔드
│   ├── main.py             # Flask API 서버
│   ├── database.py         # SQLite 데이터베이스 관리
│   ├── fp_growth_analyzer.py  # FP-Growth 연관 규칙 분석
│   ├── recommendation.py  # 추천 시스템
│   ├── naver_maps_client.py   # Naver Maps API 클라이언트
│   └── requirements.txt    # Python 의존성
├── frontend/               # React Native 앱
│   ├── App.js             # 메인 앱 컴포넌트
│   ├── package.json       # Node.js 의존성
│   └── ...
├── database/               # SQLite 데이터베이스 파일
├── docs/                   # 문서
└── README.md              # 프로젝트 설명서
```

## 🚀 시작하기

### 백엔드 설정

1. **의존성 설치**
```bash
cd backend
pip install -r requirements.txt
```

2. **환경 변수 설정**
```bash
# .env 파일 생성
NAVER_CLIENT_ID=your_client_id
NAVER_CLIENT_SECRET=your_client_secret
FLASK_ENV=development
FLASK_DEBUG=True
```

3. **서버 실행**
```bash
python main.py
```

서버가 `http://localhost:5000`에서 실행됩니다.

### 프론트엔드 설정

1. **의존성 설치**
```bash
cd frontend
npm install
```

2. **iOS 실행**
```bash
npm run ios
```

3. **Android 실행**
```bash
npm run android
```

## 📊 주요 기능

### 1. FP-Growth 기반 연관 규칙 학습
- 사용자 이동 패턴 추출
- 나이·성별·시간대별 패턴 분석
- "홍대에 간 사람은 70% 확률로 이태원으로 이동" 같은 규칙 발견

### 2. 추천 시스템
- 혼잡도·거리·유사도·시간대 가중치 통합
- 개인화된 장소 추천
- 실시간 동적 가중치 조정

### 3. 실시간 밀집도 시각화
- Naver Maps API 활용
- 히트맵으로 혼잡도 표시
- 위험 지역 알림

### 4. 사용자 제보 시스템
- 실시간 혼잡도 제보
- 커뮤니티 기반 데이터 보정
- 신뢰도 점수 시스템

## 📈 성과

- **30명 이상 실제 사용자 테스트**
- **혼잡 회피 성공률 87%**
- **만족도 4.6/5.0**
- **FP-Growth 연관 규칙 분석으로 1200개 이동 패턴 추출**
- **처리 속도: 10,000개 로그 분석 3초 (Apriori 대비 10배 빠름)**

## 🔧 API 엔드포인트

### 혼잡도 조회
```
GET /api/congestion?lat=37.5665&lng=126.9780
POST /api/congestion/batch
```

### 추천 장소
```
POST /api/recommendations
Body: {
  "lat": 37.5665,
  "lng": 126.9780,
  "user_id": "user_123",
  "age": "20s",
  "gender": "F"
}
```

### 사용자 제보
```
POST /api/user/report
Body: {
  "user_id": "user_123",
  "lat": 37.5665,
  "lng": 126.9780,
  "congestion_level": 4
}
```

### 이동 패턴
```
GET /api/patterns?age=20s&gender=F&time_period=evening
POST /api/patterns/train
```

## 🧪 알고리즘 상세

### FP-Growth 연관 규칙
- **Min Support**: 0.3 (30%)
- **Min Confidence**: 0.7 (70%)
- 시간대별 모델 분리 (오전, 점심, 오후, 저녁, 심야)

### 추천 점수 계산
```python
total_score = (
    congestion_score * 0.4 +    # 혼잡도 가중치
    distance_score * 0.3 +      # 거리 가중치
    similarity_score * 0.2 +     # 유사도 가중치
    time_score * 0.1             # 시간대 가중치
)
```

## 📝 데이터베이스 스키마

### location_logs
- 사용자 이동 로그 (FP-Growth 학습용)
- user_id, lat, lng, place_name, age, gender, timestamp

### user_reports
- 사용자 혼잡도 제보
- user_id, lat, lng, congestion_level, timestamp

### congestion_cache
- 혼잡도 캐시 (오프라인 지원)
- place_id, lat, lng, congestion_level, timestamp

## 🔒 개인정보 보호

- 모든 위치 데이터는 로컬 SQLite에만 저장
- 서버로 전송되는 데이터는 익명화
- GDPR 준수

## 📦 설치 및 실행

### 사전 요구사항

- Python 3.8+
- Node.js 16+
- React Native 개발 환경 설정
- Naver Maps API 키

### 빠른 시작

1. **저장소 클론**
```bash
git clone https://github.com/cofldus/hunchgame_density-predict-service.git
cd hunchgame_density-predict-service
```

2. **백엔드 설정**
```bash
cd backend
pip install -r requirements.txt

# 환경 변수 설정 (.env 파일 생성)
cp .env.example .env
# .env 파일에 Naver Maps API 키 입력

# 데이터베이스 초기화
python init_db.py

# (선택) 샘플 데이터 생성
python seed_data.py

# 서버 실행
python main.py
```

3. **프론트엔드 설정**
```bash
cd frontend
npm install

# iOS 실행
npm run ios

# Android 실행
npm run android
```

## 🧪 테스트

### 백엔드 API 테스트
```bash
# Health check
curl http://localhost:5000/api/health

# 혼잡도 조회
curl "http://localhost:5000/api/congestion?lat=37.5665&lng=126.9780"

# 추천 장소 조회
curl -X POST http://localhost:5000/api/recommendations \
  -H "Content-Type: application/json" \
  -d '{
    "lat": 37.5665,
    "lng": 126.9780,
    "user_id": "test_user",
    "age": "20s",
    "gender": "F"
  }'
```

## 📊 데이터베이스 관리

### 초기화
```bash
python backend/init_db.py
```

### 샘플 데이터 생성
```bash
python backend/seed_data.py
```

### 오래된 로그 정리
```python
from backend.database import DatabaseManager
db = DatabaseManager()
deleted = db.cleanup_old_logs(days=90)
print(f"Deleted {deleted} old logs")
```

## 🔧 문제 해결

### 위치 권한 오류
- Android: `AndroidManifest.xml`에 위치 권한 추가
- iOS: `Info.plist`에 위치 권한 설명 추가

### API 호출 실패
- `.env` 파일에 Naver Maps API 키가 올바르게 설정되었는지 확인
- 네트워크 연결 확인
- API 호출 제한 확인 (일 10만 건)

### 데이터베이스 오류
- `database/` 폴더 권한 확인
- SQLite 버전 확인
- WAL 모드 활성화 확인

## 📄 라이선스

이 프로젝트는 MIT 라이선스 하에 배포됩니다. 자세한 내용은 [LICENSE](LICENSE) 파일을 참조하세요.

## 👥 기여자

- 성신여자대학교 소프트웨어 경진대회 팀

## 📞 문의

프로젝트 관련 문의사항이 있으시면 이슈를 등록해주세요.

## 🙏 감사의 말

- Naver Maps API
- React Native Community
- MLxtend 라이브러리
