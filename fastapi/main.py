from fastapi import FastAPI, File, UploadFile
from pydantic import BaseModel, Field
from services.food_detection import food
from services.glucose_prediction import glucose_pred
from services.update_hyperparameter import parameter_u

app = FastAPI()

# 변수 정의
class NutrientRequest(BaseModel):
    carbohydrate: float = Field(..., description="탄수화물 (g)")
    protein: float = Field(..., description="단백질 (g)")
    fat: float = Field(..., description="지방 (g)")
    dietary_fiber: float = Field(..., description="식이섬유 (g)")
    sodium: float = Field(..., description="나트륨 (mg)")
    blood_glucose: float = Field(..., description="혈당 (mg/dL)")
    blood_pressure: float = Field(..., description="혈압 (mmHg)")

class LearningRequest(BaseModel):
    insulin_resistance: float = Field(..., description="인슐린 저항성")
    coefficient_factor: float = Field(..., description="감쇠상수")

# 서버 살아있는지 확인
@app.get("/")
def read_root():
    return {"안녕": "FastAPI"}

# 음식 탐지
@app.post("/api/v1/ai/food/analyze")
async def analyze(file: UploadFile = File(...)) -> dict:
    image_bytes = await file.read()
    result = food.food_detect(image_bytes)
    return {"result": result}

# 혈당 예측
@app.post("/api/v1/predictions")
def predictions(data: NutrientRequest) -> dict:
    result = glucose_pred.predict(
        carb = data.carbohydrate, 
        prot = data.protein, 
        fat = data.fat, 
        fiber = data.dietary_fiber, 
        sodium = data.sodium,
        bg = data.blood_glucose,
        bp = data.blood_pressure)
    return {"result": result} 

# 개인의 가중치 업데이트
@app.post("/api/v1/learning/events")
def learning(data: LearningRequest) -> dict:
    result = parameter_u.update(res=data.insulin_resistance, cof=data.coefficient_factor)

    return {"result": result} # insulin Sensitivity, Correction Factor