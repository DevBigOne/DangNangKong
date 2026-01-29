import os
import joblib
import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.multioutput import MultiOutputRegressor
from app.glucose.physio_engine import run_math_simulation

# ---------------------------------------------------------
# [설정] 경로 및 기준
# ---------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODEL_DIR = os.path.join(BASE_DIR, "models", "glucose")
MODEL_PATH = os.path.join(MODEL_DIR, "glucose_model.pkl")

# ★ 4일치 데이터 기준
MIN_TRAIN_DATA = 1152 

# =========================================================
# 🛠️ [공통] 데이터 전처리
# =========================================================
def preprocess_for_train(df: pd.DataFrame):
    if 'timestamp' in df.columns and not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')

    df['past_velocity_15m'] = df['glucose_lag_15m'] - df['glucose_lag_30m']
    prev_past_velocity = df['glucose_lag_30m'] - df['glucose_lag_60m']
    df['past_accel_15m'] = df['past_velocity_15m'] - prev_past_velocity
    df['net_active_insulin'] = df['IOB'] - (df['COB'] * 0.1) 
    df['carb_insulin_ratio'] = df['COB'] / (df['IOB'] + 0.5)

    df = df.dropna()

    future_steps = 24 
    target_cols = []
    for i in range(1, future_steps + 1):
        col_name = f'target_{i*5}m'
        df[col_name] = df['glucose'].shift(-i)
        target_cols.append(col_name)
    
    df = df.dropna()

    df['sample_weight'] = 1.0
    cond_event = (df['COB'] > 1.0) | (df['IOB'] > 1.0)
    df.loc[cond_event, 'sample_weight'] = 5.0 

    drop_cols = ['timestamp', 'measured_at', 'sample_weight'] + target_cols
    available_drop_cols = [c for c in drop_cols if c in df.columns]
    
    X = df.drop(columns=available_drop_cols)
    y = df[target_cols]
    weights = df['sample_weight']
    
    return X, y, weights

# =========================================================
# 1. 학습 로직
# =========================================================
def train_model_logic(data_list: list):
    df = pd.DataFrame([item.dict() for item in data_list])
    current_len = len(df)
    
    print(f"📊 [Train] 수신된 데이터: {current_len}개")

    if current_len < MIN_TRAIN_DATA:
        msg = f"📉 데이터 부족 ({current_len} < {MIN_TRAIN_DATA}). 수학 모델을 사용합니다."
        print(msg)
        
        if os.path.exists(MODEL_PATH):
            os.remove(MODEL_PATH)
            print("🗑️ 기존 AI 모델 삭제 완료")
            
        return {"status": "switched_to_math", "message": msg}

    X, y, weights = preprocess_for_train(df)
    
    if len(X) == 0:
        return {"status": "error", "message": "유효한 학습 데이터가 없습니다."}

    print(f"🚀 AI 학습 시작... (학습 데이터: {len(X)}개)")
    
    base_model = xgb.XGBRegressor(n_estimators=1000, n_jobs=-1, random_state=42)
    model = MultiOutputRegressor(base_model)
    model.fit(X, y, sample_weight=weights)
    
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    
    return {"status": "success", "message": f"✅ AI 모델 업데이트 완료! ({len(X)}개 데이터 학습)"}

# =========================================================
# 2. 예측 로직 (사용자 입력값 100% 반영!)
# =========================================================
def predict_logic(input_data: dict):
    has_model = os.path.exists(MODEL_PATH)
    
    # -----------------------------------------------------
    # [SCENARIO A] AI 모델 없음 -> 수학 모델(ODE) 가동
    # -----------------------------------------------------
    if not has_model:
        print("⚠️ [Predict] AI 모델 없음 -> 수학 모델(ODE) 가동")
        
        try:
            # ★ [수정됨] 기본값(default) 제거! 사용자가 보낸 값 강제 추출!
            # schemas.py에서 이미 필수값으로 지정했으므로 데이터가 무조건 있다고 가정
            
            weight_val = float(input_data['weight'])      # 사용자 몸무게
            height_val = float(input_data['height'])      # 사용자 키
            is_t2d_val = bool(input_data['is_t2d'])       # 당뇨 여부
            
            curr_bg = float(input_data['glucose'])        # 현재 혈당
            carbs = float(input_data['carbs_in'])         # 탄수화물 섭취량
            insulin = float(input_data['insulin_in'])     # 인슐린 주입량
            
            # 수학 모델 실행 (사용자 실제 신체 데이터 반영)
            math_forecast = run_math_simulation(
                weight=weight_val, 
                height=height_val, 
                current_bg=curr_bg, 
                carbs=carbs, 
                insulin=insulin, 
                is_t2d=is_t2d_val 
            )
            
            return {
                "status": "success", 
                "method": "math_engine", 
                "message": "사용자 신체 정보를 반영한 수학적 예측입니다.",
                "forecast": math_forecast
            }
        except KeyError as e:
            # 혹시라도 JSON 키가 틀렸을 때를 대비한 안전장치
            return {"status": "error", "message": f"필수 입력값이 누락되었습니다: {str(e)}"}
        except Exception as e:
            return {"status": "error", "message": f"수학 모델 에러: {str(e)}"}

    # -----------------------------------------------------
    # [SCENARIO B] AI 모델 있음 -> XGBoost 예측
    # -----------------------------------------------------
    try:
        model = joblib.load(MODEL_PATH)
        input_df = pd.DataFrame([input_data])
        
        # AI 예측을 위한 파생변수 생성
        input_df['past_velocity_15m'] = input_df['glucose_lag_15m'] - input_df['glucose_lag_30m']
        prev = input_df['glucose_lag_30m'] - input_df['glucose_lag_60m']
        input_df['past_accel_15m'] = input_df['past_velocity_15m'] - prev
        input_df['net_active_insulin'] = input_df['IOB'] - (input_df['COB'] * 0.1)
        input_df['carb_insulin_ratio'] = input_df['COB'] / (input_df['IOB'] + 0.5)
        
        # AI 학습에 쓰이지 않는 컬럼 안전하게 제거
        cols_to_drop = ['timestamp', 'measured_at', 'sample_weight']
        input_df = input_df.drop(columns=[c for c in cols_to_drop if c in input_df.columns], errors='ignore')

        pred = model.predict(input_df)
        return {"status": "success", "method": "ai_xgboost", "forecast": pred[0].tolist()}
    except Exception as e:
        return {"status": "error", "message": f"AI Error: {str(e)}"}