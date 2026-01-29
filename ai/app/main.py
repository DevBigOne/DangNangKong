# 파일 경로: ai/app/main.py

from fastapi import FastAPI, File, UploadFile, HTTPException
# 새로 만든 파일들에서 클래스와 함수를 가져옴
from app.glucose.schemas import InfoRequest, UpdateRequest
from app.food.inference import FoodDetection
from app.glucose.service import predict_logic, train_model_logic    

app = FastAPI()

# ★ 서버 켜질 때 음식 모델 미리 로딩 (속도 향상)
print("🍳 [System] Food Detection 모델 초기화 중...")
food_detector = FoodDetection()
print("🍳 [System] 모델 로드 완료!")

# 0. 서버 살아있는지 확인
@app.get("/")
def read_root():
    return {"안녕": "FastAPI"}

# 1. 음식 탐지
@app.post("/api/v1/ai/food/analyze")
async def analyze(file: UploadFile = File(...)) -> dict:
    try:
        image_bytes = await file.read()
        # FoodDetection 클래스의 food_detect 메서드 호출
        result = food_detector.food_detect(image_bytes)
        return {"result": result}
    except Exception as e:
        print(f"❌ 음식 분석 에러: {e}")
        # 에러 나면 500번 대신 빈 리스트나 에러 메시지 반환 (프론트 처리에 따라 조절)
        return {"result": [], "error": str(e)}

# 2. 혈당 예측
@app.post("/api/v1/predictions")
def predictions(data: InfoRequest) -> dict:
    # service.py의 predict_logic 호출 (dict로 변환해서 전달)
    result = predict_logic(data.dict())
    
    if result["status"] == "error":
        # 모델이 없거나 에러 발생 시 처리
        return {"result": [], "message": result["message"]}
        
    return {"result": result["forecast"]}

# 3. 개인의 가중치 업데이트 (학습)
@app.post("/api/v1/model/update") 
def update_model(data: UpdateRequest) -> dict:
    # service.py의 로직은 그대로 사용 (이름 바꿀 필요 없음)
    result = train_model_logic(data.dataset)
    
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
        
    return {"result": result["message"]}