from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional, Any

# ==========================================
# 1. [예측용] Prediction Input (단일 데이터)
# ==========================================
class PredictionInput(BaseModel):
    user_id: int
    glucose: float        # 현재 혈당
    carbs_in: float       # 현재 섭취량
    timestamp: str        # 현재 시간
    
    # 백엔드가 DB 보고 판단/조회한 값들
    has_enough_data: bool = False 
    weight: float = 70.0
    height: float = 170.0
    is_t2d: bool = True

# ==========================================
# 2. [학습용] Training Input (리스트 뭉치)
# ==========================================

# (1) 혈당 데이터 1줄 모양 (DB 테이블 구조 반영)
class GlucoseEntry(BaseModel):
    glucose_id: Optional[int] = Field(None, alias="glucoseId")
    user_id: int = Field(None, alias="userId")
    sensor_id: Optional[int] = Field(None, alias="sensorId")
    value: float          # ★ 핵심: 혈당 값
    trend: Optional[str] = None
    measured_at: str = Field(None, alias="measuredAt")  # ★ 핵심: 측정 시간

    # 나머지 잡다한 필드는 받아도 무시함 (Any 처리하거나 생략 가능)
    model_config = ConfigDict(
        extra='ignore',       # 모델에 정의되지 않은 필드(trendRate, createdAt 등)는 에러 없이 무시
        populate_by_name=True # Python 변수명(snake_case)으로 데이터를 넣어도 허용
    )

# (2) 식사 데이터 1줄 모양
class EventEntry(BaseModel):
    value: float          # ★ 핵심: 탄수화물 양
    measured_at: str = Field(None, alias="measuredAt")     # ★ 핵심: 섭취 시간

# (3) 전체 학습 요청 메시지
class TrainingRequest(BaseModel):
    user_id: int = Field(None, alias="userId")
    glucose: List[GlucoseEntry] # 혈당 배열
    events: List[EventEntry]    # 식사 배열

# ==========================================
# 3. 응답 (Response)
# ==========================================
class PredictionResponse(BaseModel):
    status: str
    method: Optional[str] = None
    forecast: List[float] = []
    message: Optional[str] = None