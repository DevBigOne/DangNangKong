import os
import joblib
import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.multioutput import MultiOutputRegressor
# ★ 수학 엔진은 분리된 파일에서 불러옵니다 (깔끔한 구조)
from app.glucose.physio_engine import run_simulation, PatientConfig, MealExerciseInput

# ---------------------------------------------------------
# [설정] 경로 및 기준
# ---------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODEL_DIR = os.path.join(BASE_DIR, "models", "glucose")

# 4일치 데이터 기준
MIN_TRAIN_DATA = 1152 

# ★ 핵심 1: 사용자별 모델 파일 경로 생성
def get_user_model_path(user_id: int):
    os.makedirs(MODEL_DIR, exist_ok=True)
    # 파일명 예시: glucose_model_101.pkl
    return os.path.join(MODEL_DIR, f"glucose_model_{user_id}.pkl")

# =========================================================
# 🛠️ [Helper] 전처리 함수 (학습/예측 공용)
# =========================================================
def preprocess_features(df: pd.DataFrame, is_training: bool = True):
    # 1. 시간 정렬
    if 'timestamp' in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
    
    # 2. 시간 변수
    if 'timestamp' in df.columns:
        df['hour'] = df['timestamp'].dt.hour
        df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
        df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
    else:
        df['hour_sin'] = 0.0
        df['hour_cos'] = 0.0

    # 3. COB (잔존 탄수화물)
    if is_training:
        decay_rate = 0.96
        cob_values = []
        curr_cob = 0.0
        vals = df['carbs_in'].values
        for i in range(len(vals)):
            curr_cob = (curr_cob * decay_rate) + vals[i]
            cob_values.append(curr_cob)
        df['COB'] = cob_values
    else:
        # 예측 시(단일 행)에는 계산된 COB를 알 수 없으므로 현재 섭취량 사용
        df['COB'] = df['carbs_in']

    # 4. Lag Features (과거 혈당)
    if is_training:
        df['glucose_lag_15m'] = df['glucose'].shift(3)
        df['glucose_lag_30m'] = df['glucose'].shift(6)
        df['glucose_lag_60m'] = df['glucose'].shift(12)
        df['glucose_lag_120m'] = df['glucose'].shift(24)
    else:
        # 예측 시(단일 행)에는 과거 데이터 부재로 현재값 유지 가정 (Imputation)
        df['glucose_lag_15m'] = df['glucose']
        df['glucose_lag_30m'] = df['glucose']
        df['glucose_lag_60m'] = df['glucose']
        df['glucose_lag_120m'] = df['glucose']

    # 5. 파생변수
    df['glucose_roc_15m'] = df['glucose'] - df['glucose_lag_15m']
    df['past_velocity_15m'] = df['glucose_lag_15m'] - df['glucose_lag_30m']
    prev_vel = df['glucose_lag_30m'] - df['glucose_lag_60m']
    df['past_accel_15m'] = df['past_velocity_15m'] - prev_vel

    # 6. 타겟 (학습용)
    target_cols = []
    if is_training:
        future_steps = 24
        for i in range(1, future_steps + 1):
            c_name = f'target_{i*5}m'
            df[c_name] = df['glucose'].shift(-i)
            target_cols.append(c_name)
        df = df.dropna()
    
    # 7. 가중치
    weights = None
    if is_training:
        weights = np.where(df['COB'] > 1.0, 5.0, 1.0)

    # 8. 컬럼 선택
    feature_cols = [
        'glucose', 'carbs_in', 'COB', 
        'hour_sin', 'hour_cos',
        'glucose_lag_15m', 'glucose_lag_30m', 'glucose_lag_60m', 'glucose_lag_120m',
        'glucose_roc_15m', 'past_velocity_15m', 'past_accel_15m'
    ]
    
    for c in feature_cols:
        if c not in df.columns: df[c] = 0.0
            
    X = df[feature_cols]
    y = df[target_cols] if is_training else None
    
    return X, y, weights

# =========================================================
# 🛠️ [Helper] 데이터 병합 함수
# =========================================================
def merge_data_streams(glucose_list, events_list):
    df_g = pd.DataFrame([item.dict() for item in glucose_list])
    if df_g.empty: return pd.DataFrame()

    df_g['timestamp'] = pd.to_datetime(df_g['measured_at'])
    df_g = df_g.rename(columns={'value': 'glucose'})
    df_g = df_g[['timestamp', 'glucose']].sort_values('timestamp')

    if not events_list:
        df_final = df_g.set_index('timestamp').resample('5min').mean()
        df_final['glucose'] = df_final['glucose'].interpolate()
        df_final['carbs_in'] = 0.0
        return df_final.dropna().reset_index()

    df_e = pd.DataFrame([item.dict() for item in events_list])
    df_e['timestamp'] = pd.to_datetime(df_e['measured_at'])
    df_e = df_e.rename(columns={'value': 'carbs_in'})
    df_e = df_e[['timestamp', 'carbs_in']].sort_values('timestamp')

    combined = pd.concat([df_g.set_index('timestamp'), df_e.set_index('timestamp')], axis=0).sort_index()
    
    df_final = combined.resample('5min').agg({'glucose': 'mean', 'carbs_in': 'sum'})
    df_final['glucose'] = df_final['glucose'].interpolate()
    df_final['carbs_in'] = df_final['carbs_in'].fillna(0)
    
    return df_final.dropna().reset_index()

# =========================================================
# 1. 모델 업데이트 (학습) 로직 (매일 밤 12시 실행)
# =========================================================
def train_model_logic(request_data):
    user_id = request_data.user_id
    model_path = get_user_model_path(user_id) # ★ 사용자별 경로 확인

    print(f"🔄 [Update] User {user_id} 모델 업데이트 중...")
    
    # 1. 병합
    df = merge_data_streams(request_data.glucose, request_data.events)
    
    # 2. 데이터 부족 -> 기존 모델 삭제 (오염 방지)
    if len(df) < MIN_TRAIN_DATA:
        if os.path.exists(model_path):
            os.remove(model_path)
        return {"status": "switched_to_math", "message": "데이터 부족"}

    # 3. 전처리
    X, y, weights = preprocess_features(df, is_training=True)
    
    if len(X) == 0:
        return {"status": "error", "message": "유효 데이터 없음"}

    # 4. 학습 (Fit)
    model = MultiOutputRegressor(xgb.XGBRegressor(n_estimators=1000, n_jobs=-1, random_state=42))
    model.fit(X, y, sample_weight=weights)
    
    # 5. 저장 (Dump)
    joblib.dump(model, model_path)
    
    return {"status": "success", "message": f"User {user_id} 모델 저장 완료"}

# =========================================================
# 2. 예측 로직 (사용자 요청 시 즉시 연산)
# =========================================================
def predict_logic(input_data):
    user_id = input_data.user_id
    model_path = get_user_model_path(user_id) # ★ 사용자별 경로 확인

    # [조건 1] 데이터 부족 OR 모델 파일 없음 -> 수학 모델
    if not input_data.has_enough_data or not os.path.exists(model_path):
        print(f"⚠️ User {user_id}: AI 모델 없음 -> 수학 모델 실행")
        try:
            patient = PatientConfig(
                weight_kg = input_data.weight_kg,
                height_cm = input_data.height_cm,
                sys_bg = input_data.sys_bg,
                sys_bp = input_data.sys_bp,
                fasting_hours = input_data.fasting_hours,
                trend_slope_up = input_data.trend_slope_up,
                trend_slope_down = input_data.trend_slope_down,
                is_t2d = input_data.is_t2d
            )
            meal = MealExerciseInput(
                carbs = input_data.carbs,
                protein = input_data.protein,
                fat = input_data.fat,
                fiber = input_data.fiber,
                sodium = input_data.sodium,
                meal_order = input_data.meal_order,
                exercise_intensity = input_data.exercise_intensity
            )
            _, sim_results = run_simulation(patient=patient, 
                                            meal=meal, 
                                            current_bg=patient.sys_bg,  # current Blood Glucose
                                            insulin_dose=0.005, # insulin dose
                                            duration_min=120, # Duration min
                                            slope_up_factor=patient.slope_up,
                                            slope_down_factor=patient.slope_down)
            glucose_only = sim_results[:, 0] 
            glucose_forecast = glucose_only.tolist()
            return {
                "status": "success", 
                "method": "math_engine", 
                "forecast": glucose_forecast
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # [조건 2] AI 모델 있음 -> 파일 로드 & 연산
    try:
        # ★ 파일만 읽어옵니다 (Load) - 학습 안 함!
        model = joblib.load(model_path) 
        
        # 입력 데이터 변환
        single_row = pd.DataFrame([{
            'timestamp': input_data.timestamp,
            'glucose': input_data.glucose,
            'carbs_in': input_data.carbs_in
        }])
        
        # 전처리 (예측 모드)
        X_input, _, _ = preprocess_features(single_row, is_training=False)
        
        # 연산 (Predict)
        pred = model.predict(X_input)
        
        return {
            "status": "success", 
            "method": "ai_xgboost", 
            "forecast": pred[0].tolist()
        }
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return {"status": "error", "message": str(e)}