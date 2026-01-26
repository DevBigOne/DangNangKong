import pandas as pd
import numpy as np
from datetime import timedelta
from settings.schema import GlucoseData, EventData # 타입 힌트용

class SlopeCalculator:
    def __init__(self, alpha=0.3):
        self.alpha = alpha

    # [수정됨] 파일 경로 대신 리스트 객체를 받습니다.
    def preprocess_from_list(self, glucose_list: list, event_list: list):
        
        # 1. Pydantic 모델 리스트 -> Pandas DataFrame 변환
        # (dict 형태로 변환하여 DataFrame 생성)
        bg_df = pd.DataFrame([data.model_dump() for data in glucose_list])
        events_df = pd.DataFrame([data.model_dump() for data in event_list])

        # 2. 데이터가 비어있는 경우 예외 처리
        if bg_df.empty or events_df.empty:
            return pd.DataFrame(), pd.DataFrame()

        # 3. 시간 형식 변환 (Pydantic이 datetime으로 줬지만, pandas 호환성을 위해 확실히 처리)
        bg_df['measured_at'] = pd.to_datetime(bg_df['measured_at'])
        events_df['measured_at'] = pd.to_datetime(events_df['measured_at'])

        # 4. 시간순 정렬
        bg_df = bg_df.sort_values('measured_at').reset_index(drop=True)
        events_df = events_df.sort_values('measured_at').reset_index(drop=True)

        return bg_df, events_df

    # ... (calculate_daily_measured_slopes 등 나머지 로직은 그대로 유지!) ...