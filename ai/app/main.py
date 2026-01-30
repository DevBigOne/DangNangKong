from fastapi import FastAPI
# 1. 혈당(Glucose) 라우터 가져오기
from app.glucose.router import router as glucose_router
# 2. 음식(Food) 라우터 가져오기
from app.food.router import router as food_router

app = FastAPI()

# =========================================================
# 🔌 라우터 연결 (Router Integration)
# =========================================================

# 1. 혈당 AI API 연결
# - /api/v1/glucose/train   (학습)
# - /api/v1/glucose/predict (예측)
app.include_router(glucose_router, prefix="/api/v1")

# 2. 음식 AI API 연결
# - /api/v1/food/predict    (음식 분석)
# (router.py 자체에 prefix="/food"가 있어서 자동으로 합쳐짐)
app.include_router(food_router, prefix="/api/v1")

# =========================================================
# 🏥 헬스 체크
# =========================================================
@app.get("/")
def read_root():
    return {"status": "AI Server Running", "version": "2.0"}