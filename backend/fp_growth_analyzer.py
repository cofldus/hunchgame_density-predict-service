"""
FP-Growth 기반 연관 규칙 분석 모듈
사용자 이동 패턴 추출 및 분석
"""
import pandas as pd
from mlxtend.frequent_patterns import fpgrowth, association_rules
from mlxtend.preprocessing import TransactionEncoder
from datetime import datetime
from typing import List, Dict, Optional
from database import DatabaseManager

class FPGrowthAnalyzer:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.min_support = 0.3  # 최소 지지도 30%
        self.min_confidence = 0.7  # 최소 신뢰도 70%
    
    def get_time_period(self, hour: int) -> str:
        """시간대 분류"""
        if 6 <= hour < 12:
            return 'morning'
        elif 12 <= hour < 14:
            return 'lunch'
        elif 14 <= hour < 18:
            return 'afternoon'
        elif 18 <= hour < 22:
            return 'evening'
        else:
            return 'night'
    
    def prepare_transactions(self, logs: List[Dict], 
                           age: Optional[str] = None,
                           gender: Optional[str] = None,
                           time_period: Optional[str] = None) -> List[List[str]]:
        """위치 로그를 트랜잭션 형태로 변환"""
        transactions = []
        user_sequences = {}
        
        # 사용자별 이동 시퀀스 생성
        for log in logs:
            user_id = log['user_id']
            place_name = log.get('place_name') or f"{log['lat']:.4f},{log['lng']:.4f}"
            timestamp = datetime.fromisoformat(log['timestamp'])
            
            # 필터링
            if age and log.get('age') != age:
                continue
            if gender and log.get('gender') != gender:
                continue
            if time_period and time_period != 'all':
                log_time_period = self.get_time_period(timestamp.hour)
                if log_time_period != time_period:
                    continue
            
            if user_id not in user_sequences:
                user_sequences[user_id] = []
            
            user_sequences[user_id].append({
                'place': place_name,
                'timestamp': timestamp
            })
        
        # 시간순 정렬 후 이동 패턴 추출
        for user_id, sequence in user_sequences.items():
            sequence.sort(key=lambda x: x['timestamp'])
            
            # 연속된 위치 쌍을 트랜잭션으로 변환
            for i in range(len(sequence) - 1):
                from_place = sequence[i]['place']
                to_place = sequence[i + 1]['place']
                
                # 같은 장소는 제외
                if from_place != to_place:
                    transactions.append([from_place, to_place])
        
        return transactions
    
    def train_model(self) -> Dict:
        """FP-Growth 모델 학습"""
        # 로그 데이터 로드
        logs = self.db_manager.get_location_logs(limit=10000)
        
        if len(logs) < 100:
            return {
                'success': False,
                'message': 'Insufficient data (need at least 100 logs)',
                'patterns_count': 0
            }
        
        # 트랜잭션 준비
        transactions = self.prepare_transactions(logs)
        
        if len(transactions) < 50:
            return {
                'success': False,
                'message': 'Insufficient transactions',
                'patterns_count': 0
            }
        
        # TransactionEncoder로 변환
        te = TransactionEncoder()
        te_ary = te.fit(transactions).transform(transactions)
        df = pd.DataFrame(te_ary, columns=te.columns_)
        
        # FP-Growth 실행
        frequent_itemsets = fpgrowth(df, min_support=self.min_support, use_colnames=True)
        
        if len(frequent_itemsets) == 0:
            return {
                'success': False,
                'message': 'No frequent patterns found',
                'patterns_count': 0
            }
        
        # 연관 규칙 생성
        rules = association_rules(
            frequent_itemsets, 
            metric="confidence", 
            min_threshold=self.min_confidence
        )
        
        # 결과 정리
        patterns = []
        for _, rule in rules.iterrows():
            antecedents = list(rule['antecedents'])
            consequents = list(rule['consequents'])
            
            patterns.append({
                'from': antecedents[0] if antecedents else None,
                'to': consequents[0] if consequents else None,
                'support': float(rule['support']),
                'confidence': float(rule['confidence']),
                'lift': float(rule['lift'])
            })
        
        return {
            'success': True,
            'patterns_count': len(patterns),
            'patterns': patterns[:100]  # 상위 100개만 반환
        }
    
    def get_patterns(self, age: Optional[str] = None,
                    gender: Optional[str] = None,
                    time_period: str = 'all') -> List[Dict]:
        """저장된 패턴 조회 (실제로는 재학습 또는 캐시 사용)"""
        # 간단한 구현: 최근 로그로 재학습
        logs = self.db_manager.get_location_logs(limit=5000)
        
        if len(logs) < 50:
            return []
        
        transactions = self.prepare_transactions(logs, age, gender, time_period)
        
        if len(transactions) < 20:
            return []
        
        try:
            te = TransactionEncoder()
            te_ary = te.fit(transactions).transform(transactions)
            df = pd.DataFrame(te_ary, columns=te.columns_)
            
            frequent_itemsets = fpgrowth(df, min_support=self.min_support, use_colnames=True)
            
            if len(frequent_itemsets) == 0:
                return []
            
            rules = association_rules(
                frequent_itemsets,
                metric="confidence",
                min_threshold=self.min_confidence
            )
            
            patterns = []
            for _, rule in rules.iterrows():
                antecedents = list(rule['antecedents'])
                consequents = list(rule['consequents'])
                
                if antecedents and consequents:
                    patterns.append({
                        'from': antecedents[0],
                        'to': consequents[0],
                        'support': float(rule['support']),
                        'confidence': float(rule['confidence']),
                        'lift': float(rule['lift'])
                    })
            
            # 신뢰도 순 정렬
            patterns.sort(key=lambda x: x['confidence'], reverse=True)
            
            return patterns[:50]  # 상위 50개 반환
            
        except Exception as e:
            print(f"Error in get_patterns: {e}")
            return []
