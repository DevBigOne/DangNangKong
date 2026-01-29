import numpy as np
from scipy.integrate import odeint

# 네가 만든 클래스들 그대로 가져옴
class PatientConfig:
    def __init__(self, weight_kg, height_cm, sys_bg, is_t2d=True):
        self.weight = weight_kg
        self.height = height_cm
        self.bmi = weight_kg / ((height_cm/100)**2)
        self.sys_bg = sys_bg
        self.is_t2d = is_t2d
        # 데이터가 없으니 기울기는 일단 평균적인 값으로 가정
        self.slope_up = 1.0 
        self.slope_down = -0.5

    def estimate_insulin_sensitivity(self):
        base_si = 0.0005
        if self.is_t2d:
            base_si = 0.0002
        bmi_penalty = max(0, (self.bmi - 23) * 0.05)
        final_si = base_si * (1.0 / (1.0 + bmi_penalty))
        return max(0.00005, final_si)

    def calculate_basal_hgp(self):
        return 1.0 # 기본값

class MealExerciseInput:
    def __init__(self, carbs, sodium):
        self.carbs = carbs
        self.sodium = sodium

    def get_emptying_params(self):
        # 복잡한 계산 대신 평균적인 값 사용 (초기 모델용)
        k_base = 0.03
        lag_time = 10
        return k_base, lag_time

# 미분 방정식 (네 코드 핵심 로직)
def physiological_model(y, t, params):
    G, X, I, Q_st, Q_gut = y
    p, k_empt, lag = params
    
    # 위 배출
    emptying = 1 / (1 + np.exp(-2.0 * (t - lag)))
    rate_gastric_out = k_empt * Q_st * emptying
    
    # 장 흡수
    Ra = 0.1 * Q_gut # 단순화
    Ra_conc = Ra / p['Vd']

    # 인슐린/포도당 동역학
    dGdt = -(p['p1'] * G) - (X * G) + Ra_conc + (p['HGP'] / p['Vd'])
    dXdt = -p['p2'] * X + p['p3'] * (I - p['Ib'])
    dIdt = -p['n'] * (I - p['Ib']) # 외부 인슐린 투여는 초기값으로 처리
    dQ_stdt = -rate_gastric_out
    dQ_gutdt = rate_gastric_out - Ra

    return [dGdt, dXdt, dIdt, dQ_stdt, dQ_gutdt]

# ★ 외부에서 호출할 함수 (Service가 얘를 부름)
def run_math_simulation(weight, height, current_bg, carbs, insulin, is_t2d):
    # 1. 환자 및 식사 설정
    patient = PatientConfig(weight, height, current_bg, is_t2d)
    meal = MealExerciseInput(carbs, sodium=2000) # 나트륨은 기본값
    
    # 2. 파라미터 세팅
    si = patient.estimate_insulin_sensitivity()
    # 수학 모델 파라미터
    params = {
        'p1': 0.015 if not is_t2d else 0.01, # 당뇨면 효율 낮음
        'p2': 0.025,
        'p3': si * 0.05, 
        'n': 0.15,
        'Ib': 10.0,
        'Vd': 1.7 * weight,
        'HGP': patient.calculate_basal_hgp() * weight
    }
    
    k_empt, lag = meal.get_emptying_params()
    
    # 3. 초기 상태 (G, X, I, Q_st, Q_gut)
    # 인슐린(I) 초기값에 주사량(dose)을 반영해서 시작 농도를 높임
    initial_insulin_conc = params['Ib'] + (insulin * 1000 / (weight * 0.12))
    
    y0 = [current_bg, 0, initial_insulin_conc, carbs * 1000, 0]
    
    # 4. 시뮬레이션 (120분, 5분 간격 = 24개 포인트)
    t = np.arange(0, 125, 5) # 0, 5, ..., 120
    solution = odeint(physiological_model, y0, t, args=((params, k_empt, lag),))
    
    # 혈당(G)만 뽑아서 리스트로 반환
    glucose_result = []
    for row in solution:
        glucose_result.append(float(row[0])) # float로 변환
        
    # 첫 번째 값(현재 혈당) 빼고 미래 24개만 반환
    return glucose_result[1:]