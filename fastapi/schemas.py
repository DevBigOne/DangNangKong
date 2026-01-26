from pydantic import BaseModel, Field

# 변수 정의
class InfoRequest(BaseModel):
    carbs: float = Field(..., description="탄수화물 (g)")
    protein: float = Field(..., description="단백질 (g)")
    fat: float = Field(..., description="지방 (g)")
    fiber: float = Field(..., description="식이섬유 (g)")
    sodium: float = Field(..., description="나트륨 (mg)")
    meal_order: str = Field(..., description="식사 순서")
    exercise_intensity: str = Field(..., description="운동 강도")

    weight_kg: float = Field(..., description="체중 (kg)")
    height_cm: float = Field(..., description="신장 (cm)")
    sys_bg: float = Field(..., description="혈당 (mg/dL)")
    sys_bp: float = Field(..., description="혈압 (mmHg)")
    fasting_hours: float = Field(..., description="혈당 (mg/dL)")
    trend_slope_up: float = Field(..., description="상승 기울기")
    trend_slope_down: float = Field(..., description="하강 기울기")
    is_t2d: bool = Field(..., description="2형 당뇨병 유병 유무")


class LearningRequest(BaseModel):
    insulin_resistance: float = Field(..., description="인슐린 저항성")
    coefficient_factor: float = Field(..., description="감쇠상수")