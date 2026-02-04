from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional, Any

# ==========================================
# 1. [예측용] Prediction Input (단일 데이터)
# ==========================================
class PredictionInput(BaseModel):
    user_id: int
    sys_bg: float = Field(..., alias="sys_bg")       # 현재 혈당
    carbs: float = Field(..., alias="carbs")      # 현재 섭취량
    timestamp: str        # 현재 시간
    
    # 백엔드가 DB 보고 판단/조회한 값들
    has_enough_data: bool
    weight_kg: float = Field(..., alias="weight_kg")
    height_cm: float = Field(..., alias="height_cm")
    is_t2d: bool

    protein: float
    fat: float
    fiber: float
    sodium: float
    meal_order: str
    exercise_intensity: str
    sys_bp: float
    fasting_hours: int
    trend_slope_up: float
    trend_slope_down: float
    is_t2d: bool

    model_config = ConfigDict(
        extra='ignore',
        populate_by_name=True
    )

# ==========================================
# 2. [학습용] Training Input (리스트 뭉치)
# ==========================================

# (1) 혈당 데이터 1줄 모양 (DB 테이블 구조 반영)
class GlucoseEntry(BaseModel):
    glucose_id: Optional[int]
    user_id: int
    sensor_id: Optional[int]
    value: float          # ★ 핵심: 혈당 값
    trend: Optional[str] = None
    measured_at: str  # ★ 핵심: 측정 시간

    # 나머지 잡다한 필드는 받아도 무시함 (Any 처리하거나 생략 가능)
    model_config = ConfigDict(
        extra='ignore',
        populate_by_name=True
    )

# (2) 식사 데이터 1줄 모양
class EventEntry(BaseModel):
    value: float          # ★ 핵심: 탄수화물 양
    measured_at: str      # ★ 핵심: 섭취 시간

# (3) 전체 학습 요청 메시지
class TrainingRequest(BaseModel):
    # user_id: int
    glucose: List[GlucoseEntry] # 혈당 배열
    events: List[EventEntry]    # 식사 배열

    @property
    def user_id(self) -> int:
        if self.glucose:
            return self.glucose[0].user_id
        raise ValueError("Didn't found glucose.user_id")

# ==========================================
# 3. 응답 (Response)
# ==========================================
class PredictionResponse(BaseModel):
    status: str
    method: Optional[str] = None
    forecast: List[float] = []
    message: Optional[str] = None