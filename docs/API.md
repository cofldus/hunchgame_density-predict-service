# API 문서

## 기본 정보

- Base URL: `http://localhost:5000/api`
- Content-Type: `application/json`

## 엔드포인트

### 1. Health Check

서버 상태 확인

**GET** `/health`

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-08T09:00:00"
}
```

### 2. 혼잡도 조회

특정 위치의 혼잡도 조회

**GET** `/congestion?lat=37.5665&lng=126.9780`

**Response:**
```json
{
  "level": 65,
  "status": "crowded",
  "timestamp": "2024-01-08T09:00:00",
  "lat": 37.5665,
  "lng": 126.9780,
  "user_reports_count": 3,
  "confidence": "high"
}
```

### 3. 일괄 혼잡도 조회

여러 위치의 혼잡도 일괄 조회

**POST** `/congestion/batch`

**Request Body:**
```json
{
  "locations": [
    {"lat": 37.5665, "lng": 126.9780},
    {"lat": 37.4979, "lng": 127.0276}
  ]
}
```

**Response:**
```json
{
  "results": [
    {
      "lat": 37.5665,
      "lng": 126.9780,
      "congestion": 65,
      "timestamp": "2024-01-08T09:00:00"
    }
  ]
}
```

### 4. 추천 장소

사용자 위치 기반 추천 장소 조회

**POST** `/recommendations`

**Request Body:**
```json
{
  "lat": 37.5665,
  "lng": 126.9780,
  "user_id": "user_123",
  "age": "20s",
  "gender": "F"
}
```

**Response:**
```json
{
  "recommendations": [
    {
      "name": "연남동",
      "lat": 37.5640,
      "lng": 126.9230,
      "distance": 1.2,
      "congestion": 25,
      "score": 85.5,
      "scores": {
        "congestion": 75,
        "distance": 60,
        "similarity": 70,
        "time": 100
      }
    }
  ],
  "timestamp": "2024-01-08T09:00:00"
}
```

### 5. 사용자 제보

혼잡도 제보

**POST** `/user/report`

**Request Body:**
```json
{
  "user_id": "user_123",
  "lat": 37.5665,
  "lng": 126.9780,
  "congestion_level": 4
}
```

**Response:**
```json
{
  "success": true,
  "report_id": 123
}
```

### 6. 위치 로그 저장

사용자 위치 로그 저장 (FP-Growth 학습용)

**POST** `/user/location`

**Request Body:**
```json
{
  "user_id": "user_123",
  "lat": 37.5665,
  "lng": 126.9780,
  "place_name": "홍대",
  "age": "20s",
  "gender": "F"
}
```

**Response:**
```json
{
  "success": true,
  "log_id": 456
}
```

### 7. 이동 패턴 조회

FP-Growth 기반 이동 패턴 조회

**GET** `/patterns?age=20s&gender=F&time_period=evening`

**Query Parameters:**
- `age` (optional): 10s, 20s, 30s, etc.
- `gender` (optional): M, F
- `time_period` (optional): morning, lunch, afternoon, evening, night, all

**Response:**
```json
{
  "patterns": [
    {
      "from": "홍대",
      "to": "이태원",
      "support": 0.6,
      "confidence": 0.75,
      "lift": 1.25
    }
  ],
  "timestamp": "2024-01-08T09:00:00"
}
```

### 8. 패턴 모델 재학습

FP-Growth 모델 재학습

**POST** `/patterns/train`

**Response:**
```json
{
  "success": true,
  "patterns_count": 1200,
  "patterns": [...]
}
```

## 에러 응답

모든 에러는 다음 형식으로 반환됩니다:

```json
{
  "error": "Error message"
}
```

**HTTP Status Codes:**
- 200: 성공
- 400: 잘못된 요청
- 500: 서버 오류
