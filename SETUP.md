# 설치 가이드

## 1. 백엔드 설정

### Python 환경 설정

```bash
# Python 3.8 이상 필요
python --version

# 가상환경 생성 (권장)
python -m venv venv

# 가상환경 활성화
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 의존성 설치

```bash
cd backend
pip install -r requirements.txt
```

### 환경 변수 설정

`.env` 파일을 생성하고 다음 내용을 입력:

```env
NAVER_CLIENT_ID=your_client_id_here
NAVER_CLIENT_SECRET=your_client_secret_here
FLASK_ENV=development
FLASK_DEBUG=True
FLASK_PORT=5000
DB_PATH=../database/app.db
```

### Naver Maps API 키 발급

1. [Naver Cloud Platform](https://www.ncloud.com/) 접속
2. 콘솔 > Application > Application 등록
3. Maps API 선택
4. Client ID와 Client Secret 발급

### 데이터베이스 초기화

```bash
python init_db.py
```

### 서버 실행

```bash
python main.py
```

서버가 `http://localhost:5000`에서 실행됩니다.

## 2. 프론트엔드 설정

### Node.js 설치

Node.js 16 이상 필요:

```bash
node --version
npm --version
```

### React Native 환경 설정

#### iOS (macOS만 가능)

```bash
# CocoaPods 설치
sudo gem install cocoapods

cd frontend/ios
pod install
cd ..
```

#### Android

1. Android Studio 설치
2. Android SDK 설정
3. 환경 변수 설정:
   - `ANDROID_HOME`
   - `JAVA_HOME`

### 의존성 설치

```bash
cd frontend
npm install
```

### 앱 실행

#### iOS

```bash
npm run ios
```

#### Android

```bash
npm run android
```

## 3. 개발 환경 설정

### VS Code 확장 프로그램 (권장)

- Python
- ESLint
- Prettier
- React Native Tools

### 디버깅

#### 백엔드
- Flask 디버그 모드 활성화 (`.env`에서 `FLASK_DEBUG=True`)
- VS Code Python 디버거 사용

#### 프론트엔드
- React Native Debugger 설치
- Chrome DevTools 사용

## 4. 테스트 데이터 생성

```bash
cd backend
python seed_data.py
```

100명의 사용자와 약 2,000개의 이동 로그가 생성됩니다.

## 5. 문제 해결

### 포트 충돌

```bash
# 포트 5000 사용 중인 프로세스 확인
# Windows:
netstat -ano | findstr :5000
# macOS/Linux:
lsof -i :5000

# 프로세스 종료 후 재시작
```

### 모듈 import 오류

```bash
# Python 경로 확인
python -c "import sys; print(sys.path)"

# 가상환경 활성화 확인
which python  # macOS/Linux
where python  # Windows
```

### React Native 빌드 오류

```bash
# 캐시 정리
npm start -- --reset-cache

# node_modules 재설치
rm -rf node_modules
npm install

# iOS Pod 재설치
cd ios
pod deintegrate
pod install
cd ..
```
