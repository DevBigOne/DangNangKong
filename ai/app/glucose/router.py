from fastapi import APIRouter, HTTPException
# ★ 자기 자신을 임포트하면 안 됨! 필요한 스키마와 서비스만 가져오기
from app.glucose.schemas import TrainingRequest, PredictionInput, PredictionResponse
from app.glucose.service import train_model_logic, predict_logic

router = APIRouter(prefix="/glucose", tags=["Glucose AI"])

@router.post("/train")
def train_endpoint(request: TrainingRequest):
    result = train_model_logic(request)
    
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@router.post("/predict", response_model=PredictionResponse)
def predict_endpoint(item: PredictionInput):
    result = predict_logic(item)
    
    if result["status"] == "error":
        return PredictionResponse(status="error", message=result["message"])
    
    return PredictionResponse(
        status="success", 
        forecast=result["forecast"], 
        method=result.get("method")
    )