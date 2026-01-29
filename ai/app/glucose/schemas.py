from pydantic import BaseModel
from typing import List, Optional

# 1. InfoRequest (프론트에서 이 모양으로 JSON을 보내야 함!)
class InfoRequest(BaseModel):
    # --- [기존 데이터] ---
    glucose: float
    carbs_in: float
    insulin_in: float
    hour: float
    hour_sin: float
    hour_cos: float
    COB: float
    IOB: float
    glucose_lag_15m: float
    glucose_lag_30m: float
    glucose_lag_60m: float
    glucose_lag_120m: float
    glucose_roc_15m: float
    past_velocity_15m: float
    past_accel_15m: float
    net_active_insulin: float
    carb_insulin_ratio: float
    
    # --- [추가된 사용자 정보] (수학 모델용) ---
    height: float       # 키 (cm)
    weight: float       # 몸무게 (kg)
    is_t2d: bool = True # 당뇨 여부 (기본값 True)

# 2. LearningRequest (학습용 데이터 리스트)
class UpdateRequest(BaseModel):
    dataset: List[InfoRequest]
    
# 3. PredictionResponse
class PredictionResponse(BaseModel):
    status: str
    message: Optional[str] = None
    method: Optional[str] = None
    forecast: Optional[List[float]] = None