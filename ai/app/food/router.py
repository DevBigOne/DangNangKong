# 파일 경로: ai/app/food/router.py

from fastapi import APIRouter, UploadFile, File, HTTPException
from app.food.inference import FoodDetection

router = APIRouter(prefix="/food", tags=["Food AI"])

# 서버 시작할 때 모델 로딩 (전역 변수)
print("🍳 [Food AI] 모델 초기화 중...")
try:
    food_detector = FoodDetection()
except Exception as e:
    print(f"❌ 모델 로딩 중 에러 발생: {e}")
    food_detector = None

@router.post("/predict")
async def detect_food_endpoint(file: UploadFile = File(...)):
    if not food_detector:
        raise HTTPException(status_code=500, detail="모델이 로드되지 않았습니다.")
        
    try:
        image_bytes = await file.read()
        results = food_detector.food_detect(image_bytes)
        
        if not results:
            return {"status": "success", "message": "음식이 감지되지 않았습니다.", "results": []}
            
        return {"status": "success", "results": results}
        
    except Exception as e:
        print(f"❌ 분석 에러: {e}")
        raise HTTPException(status_code=500, detail=str(e))