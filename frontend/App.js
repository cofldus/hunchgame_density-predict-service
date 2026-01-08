/**
 * HunchGame Density Predict Service
 * 위치 기반 인파 분산 서비스 메인 앱
 */
import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  ActivityIndicator,
  Platform,
  PermissionsAndroid,
} from 'react-native';
import MapView, { Marker, Circle } from 'react-native-maps';
import Geolocation from '@react-native-community/geolocation';
import axios from 'axios';
import SQLite from 'react-native-sqlite-storage';

// API 서버 URL (개발 환경)
const API_BASE_URL = 'http://localhost:5000/api';

// SQLite 초기화
SQLite.DEBUG(true);
SQLite.enablePromise(true);

const App = () => {
  const [userLocation, setUserLocation] = useState(null);
  const [congestionData, setCongestionData] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [alertLevel, setAlertLevel] = useState('safe');
  const [loading, setLoading] = useState(true);
  const [userId] = useState('user_' + Date.now());
  const [db, setDb] = useState(null);

  // 위치 권한 요청
  const requestLocationPermission = async () => {
    if (Platform.OS === 'android') {
      try {
        const granted = await PermissionsAndroid.request(
          PermissionsAndroid.PERMISSIONS.ACCESS_FINE_LOCATION,
          {
            title: '위치 권한 필요',
            message: '혼잡한 곳을 피하려면 현재 위치가 필요해요 😊',
            buttonNeutral: '나중에',
            buttonNegative: '거부',
            buttonPositive: '허용',
          }
        );
        return granted === PermissionsAndroid.RESULTS.GRANTED;
      } catch (err) {
        console.warn(err);
        return false;
      }
    }
    return true;
  };

  // SQLite 데이터베이스 초기화
  const initDatabase = async () => {
    try {
      const database = await SQLite.openDatabase({
        name: 'HunchGameDB.db',
        location: 'default',
      });

      // 테이블 생성
      await database.executeSql(`
        CREATE TABLE IF NOT EXISTS congestion_cache (
          place_id TEXT PRIMARY KEY,
          lat REAL NOT NULL,
          lng REAL NOT NULL,
          congestion_level INTEGER NOT NULL,
          timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
      `);

      await database.executeSql(`
        CREATE TABLE IF NOT EXISTS location_logs (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id TEXT NOT NULL,
          lat REAL NOT NULL,
          lng REAL NOT NULL,
          place_name TEXT,
          timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
      `);

      setDb(database);
      console.log('Database initialized');
    } catch (error) {
      console.error('Database initialization error:', error);
    }
  };

  // 사용자 위치 추적
  const watchUserLocation = useCallback(() => {
    const watchId = Geolocation.watchPosition(
      (position) => {
        const newLocation = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy,
        };
        setUserLocation(newLocation);

        // 위치 로그 저장
        if (db) {
          db.executeSql(
            'INSERT INTO location_logs (user_id, lat, lng) VALUES (?, ?, ?)',
            [userId, newLocation.latitude, newLocation.longitude]
          ).catch((err) => console.error('Location log error:', err));
        }

        // 서버에 위치 전송
        sendLocationToServer(newLocation);
      },
      (error) => {
        console.error('Location error:', error);
        // 기본 위치 (서울시청)
        setUserLocation({
          latitude: 37.5665,
          longitude: 126.9780,
        });
      },
      {
        enableHighAccuracy: true,
        distanceFilter: 50, // 50m 이동 시 업데이트
        interval: 10000, // 10초마다 체크
      }
    );

    return () => Geolocation.clearWatch(watchId);
  }, [db, userId]);

  // 서버에 위치 전송
  const sendLocationToServer = async (location) => {
    try {
      await axios.post(`${API_BASE_URL}/user/location`, {
        user_id: userId,
        lat: location.latitude,
        lng: location.longitude,
      });
    } catch (error) {
      console.error('Send location error:', error);
    }
  };

  // 혼잡도 데이터 조회
  const fetchCongestion = useCallback(async () => {
    if (!userLocation) return;

    try {
      // 주요 지역 혼잡도 조회
      const majorPlaces = [
        { name: '홍대', lat: 37.5563, lng: 126.9236 },
        { name: '강남', lat: 37.4979, lng: 127.0276 },
        { name: '이태원', lat: 37.5345, lng: 126.9947 },
        { name: '명동', lat: 37.5636, lng: 126.9826 },
        { name: '신촌', lat: 37.5551, lng: 126.9368 },
      ];

      const locations = majorPlaces.map((p) => ({
        lat: p.lat,
        lng: p.lng,
      }));

      const response = await axios.post(`${API_BASE_URL}/congestion/batch`, {
        locations,
      });

      const results = response.data.results.map((r, idx) => ({
        ...r,
        name: majorPlaces[idx].name,
      }));

      setCongestionData(results);

      // 위험 수준 판단
      const nearbyDanger = results.filter(
        (p) =>
          getDistance(userLocation, { lat: p.lat, lng: p.lng }) < 1 &&
          p.congestion > 80
      );

      if (nearbyDanger.length > 0) {
        setAlertLevel('danger');
      } else if (
        results.some(
          (p) =>
            getDistance(userLocation, { lat: p.lat, lng: p.lng }) < 1 &&
            p.congestion > 60
        )
      ) {
        setAlertLevel('warning');
      } else {
        setAlertLevel('safe');
      }
    } catch (error) {
      console.error('Fetch congestion error:', error);
      // 오프라인 모드: 캐시 사용
      loadCachedData();
    }
  }, [userLocation]);

  // 추천 장소 조회
  const fetchRecommendations = useCallback(async () => {
    if (!userLocation) return;

    try {
      const response = await axios.post(`${API_BASE_URL}/recommendations`, {
        user_id: userId,
        lat: userLocation.latitude,
        lng: userLocation.longitude,
        age: '20s',
        gender: 'F',
      });

      setRecommendations(response.data.recommendations || []);
    } catch (error) {
      console.error('Fetch recommendations error:', error);
    }
  }, [userLocation, userId]);

  // 거리 계산 (km)
  const getDistance = (loc1, loc2) => {
    const R = 6371; // 지구 반지름
    const dLat = ((loc2.lat - loc1.latitude) * Math.PI) / 180;
    const dLng = ((loc2.lng - loc1.longitude) * Math.PI) / 180;
    const a =
      Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos((loc1.latitude * Math.PI) / 180) *
        Math.cos((loc2.lat * Math.PI) / 180) *
        Math.sin(dLng / 2) *
        Math.sin(dLng / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return R * c;
  };

  // 혼잡도 색상
  const getHeatmapColor = (congestion) => {
    if (congestion < 30) return 'rgba(0, 255, 0, 0.3)'; // 초록
    if (congestion < 60) return 'rgba(255, 255, 0, 0.3)'; // 노랑
    if (congestion < 80) return 'rgba(255, 165, 0, 0.3)'; // 주황
    return 'rgba(255, 0, 0, 0.3)'; // 빨강
  };

  // 캐시 데이터 로드
  const loadCachedData = async () => {
    if (!db) return;
    try {
      const [results] = await db.executeSql(
        'SELECT * FROM congestion_cache WHERE timestamp > datetime("now", "-30 minutes")'
      );
      const rows = results.rows.raw();
      setCongestionData(rows);
    } catch (error) {
      console.error('Load cache error:', error);
    }
  };

  // 사용자 제보
  const submitReport = async (congestionLevel) => {
    if (!userLocation) return;

    try {
      await axios.post(`${API_BASE_URL}/user/report`, {
        user_id: userId,
        lat: userLocation.latitude,
        lng: userLocation.longitude,
        congestion_level: congestionLevel,
      });
      Alert.alert('제보 완료', '감사합니다! 다른 사용자에게 도움이 됩니다.');
    } catch (error) {
      Alert.alert('오류', '제보에 실패했습니다.');
      console.error('Submit report error:', error);
    }
  };

  // 초기화
  useEffect(() => {
    const init = async () => {
      await initDatabase();
      const hasPermission = await requestLocationPermission();
      if (hasPermission) {
        watchUserLocation();
      } else {
        // 기본 위치 설정
        setUserLocation({
          latitude: 37.5665,
          longitude: 126.9780,
        });
      }
      setLoading(false);
    };
    init();
  }, []);

  // 혼잡도 데이터 주기적 갱신
  useEffect(() => {
    if (!userLocation) return;

    fetchCongestion();
    fetchRecommendations();

    const interval = setInterval(() => {
      fetchCongestion();
      fetchRecommendations();
    }, 5 * 60 * 1000); // 5분마다

    return () => clearInterval(interval);
  }, [userLocation, fetchCongestion, fetchRecommendations]);

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#007AFF" />
        <Text style={styles.loadingText}>위치 정보를 불러오는 중...</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {/* 지도 */}
      <MapView
        style={styles.map}
        initialRegion={{
          latitude: userLocation?.latitude || 37.5665,
          longitude: userLocation?.longitude || 126.9780,
          latitudeDelta: 0.05,
          longitudeDelta: 0.05,
        }}
        region={
          userLocation
            ? {
                latitude: userLocation.latitude,
                longitude: userLocation.longitude,
                latitudeDelta: 0.05,
                longitudeDelta: 0.05,
              }
            : undefined
        }
      >
        {/* 사용자 위치 마커 */}
        {userLocation && (
          <Marker
            coordinate={{
              latitude: userLocation.latitude,
              longitude: userLocation.longitude,
            }}
            title="현재 위치"
            pinColor="blue"
          />
        )}

        {/* 혼잡도 히트맵 */}
        {congestionData.map((place, index) => (
          <React.Fragment key={index}>
            <Circle
              center={{ latitude: place.lat, longitude: place.lng }}
              radius={500}
              fillColor={getHeatmapColor(place.congestion)}
              strokeColor={getHeatmapColor(place.congestion)}
            />
            <Marker
              coordinate={{ latitude: place.lat, longitude: place.lng }}
              title={place.name}
              description={`혼잡도: ${place.congestion}%`}
            />
          </React.Fragment>
        ))}
      </MapView>

      {/* 위험 알림 배너 */}
      {alertLevel === 'danger' && (
        <View style={styles.alertBanner}>
          <Text style={styles.alertText}>
            ⚠️ 근처에 매우 혼잡한 지역이 있습니다!
          </Text>
        </View>
      )}

      {/* 추천 리스트 */}
      <View style={styles.bottomSheet}>
        <Text style={styles.sectionTitle}>🎯 추천 장소</Text>
        <ScrollView horizontal showsHorizontalScrollIndicator={false}>
          {recommendations.map((rec, index) => (
            <View key={index} style={styles.recommendationCard}>
              <Text style={styles.placeName}>{rec.name}</Text>
              <Text style={styles.congestion}>
                혼잡도: {rec.congestion}%
                {rec.congestion < 30 && ' ✅'}
              </Text>
              <Text style={styles.distance}>거리: {rec.distance}km</Text>
              <Text style={styles.score}>추천 점수: {rec.score}/100</Text>
              <TouchableOpacity
                style={[
                  styles.button,
                  rec.congestion < 30 ? styles.buttonSafe : styles.buttonWarning,
                ]}
                onPress={() => Alert.alert('길찾기', `${rec.name}로 이동합니다.`)}
              >
                <Text style={styles.buttonText}>길찾기</Text>
              </TouchableOpacity>
            </View>
          ))}
        </ScrollView>

        {/* 제보 버튼 */}
        <View style={styles.reportSection}>
          <Text style={styles.reportTitle}>현재 위치 혼잡도 제보</Text>
          <View style={styles.reportButtons}>
            {[1, 2, 3, 4, 5].map((level) => (
              <TouchableOpacity
                key={level}
                style={styles.reportButton}
                onPress={() => submitReport(level)}
              >
                <Text style={styles.reportButtonText}>{level}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    marginTop: 10,
    fontSize: 16,
    color: '#666',
  },
  map: {
    flex: 1,
  },
  alertBanner: {
    position: 'absolute',
    top: 50,
    left: 20,
    right: 20,
    backgroundColor: 'red',
    padding: 15,
    borderRadius: 10,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.3,
    shadowRadius: 4,
    elevation: 5,
  },
  alertText: {
    color: 'white',
    fontSize: 16,
    fontWeight: 'bold',
  },
  bottomSheet: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    backgroundColor: 'white',
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    padding: 15,
    maxHeight: 300,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 5,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 10,
  },
  recommendationCard: {
    width: 200,
    backgroundColor: '#f0f0f0',
    padding: 15,
    marginRight: 10,
    borderRadius: 10,
  },
  placeName: {
    fontSize: 16,
    fontWeight: 'bold',
    marginBottom: 5,
  },
  congestion: {
    fontSize: 14,
    color: '#666',
    marginBottom: 3,
  },
  distance: {
    fontSize: 14,
    color: '#666',
    marginBottom: 3,
  },
  score: {
    fontSize: 12,
    color: '#999',
    marginBottom: 10,
  },
  button: {
    padding: 8,
    borderRadius: 5,
    alignItems: 'center',
  },
  buttonSafe: {
    backgroundColor: 'green',
  },
  buttonWarning: {
    backgroundColor: 'orange',
  },
  buttonText: {
    color: 'white',
    fontWeight: 'bold',
  },
  reportSection: {
    marginTop: 15,
    paddingTop: 15,
    borderTopWidth: 1,
    borderTopColor: '#eee',
  },
  reportTitle: {
    fontSize: 14,
    fontWeight: 'bold',
    marginBottom: 10,
  },
  reportButtons: {
    flexDirection: 'row',
    justifyContent: 'space-around',
  },
  reportButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: '#007AFF',
    justifyContent: 'center',
    alignItems: 'center',
  },
  reportButtonText: {
    color: 'white',
    fontWeight: 'bold',
  },
});

export default App;
