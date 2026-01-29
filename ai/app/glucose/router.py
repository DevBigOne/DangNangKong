# 파일 경로: ai/app/glucose/router.py

from fastapi import APIRouter, HTTPException
from app.glucose.schemas import TrainingRequest, GlucoseDataRow, PredictionResponse
from app.glucose.service import train_model_logic, predict_logic

router = APIRouter(prefix="/glucose", tags=["Glucose AI"])

@router.post("/train")
def train_endpoint(request: TrainingRequest):
    result = train_model_logic(request.dataset)
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@router.post("/predict", response_model=PredictionResponse)
def predict_endpoint(item: GlucoseDataRow):
    result = predict_logic(item.dict())
    if result["status"] == "error":
        # 모델 없을 땐 200 OK로 보내되 에러 메시지 담음 (클라이언트 처리 용이성)
        return PredictionResponse(status="error", message=result["message"])
    return PredictionResponse(status="success", forecast=result["forecast"])