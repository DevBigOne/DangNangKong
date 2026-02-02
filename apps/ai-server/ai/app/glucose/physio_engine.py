import numpy as np

# =========================================================
# 🧮 수학적 시뮬레이션 엔진 (Physio Engine)
# =========================================================
def run_math_simulation(weight, height, current_bg, carbs, is_t2d):
    """
    사용자의 신체 정보와 탄수화물 섭취량만으로 미래 혈당을 예측함.
    (인슐린 데이터 사용 X)
    """
    future_bg = []
    
    # -----------------------------------------------------
    # 1. 개인화 파라미터 추정 (Rule of Thumb)
    # -----------------------------------------------------
    # TDD(하루총인슐린량) 추정: 체중(kg) 기반
    estimated_tdd = weight * 0.55
    if estimated_tdd == 0: estimated_tdd = 40 
    
    # ISF (인슐린 감수성): 1800 / TDD
    isf = 1800.0 / estimated_tdd  

    # ICR (탄수화물 계수): 500 / TDD
    icr = 500.0 / estimated_tdd   
    
    # CSF (탄수화물 감수성): 1g당 혈당 상승폭
    csf = isf / icr 
    
    # 키(height)를 이용한 BMI 보정 (선택 사항)
    # 키가 클수록 대사량이 높을 수 있으므로 미세 보정 (예시)
    bmi = weight / ((height / 100) ** 2)
    if bmi > 25: # 과체중이면 저항성 증가 가정
        csf = csf * 1.05

    # -----------------------------------------------------
    # 2. 당뇨 유형 보정
    # -----------------------------------------------------
    if is_t2d:
        # 2형 당뇨는 저항성이 높으므로 혈당이 조금 더 많이 오름
        csf = csf * 1.1 

    # -----------------------------------------------------
    # 3. 2시간(120분) 시뮬레이션
    # -----------------------------------------------------
    bg = current_bg
    
    for step in range(1, 25): # 5분 간격 * 24회 = 120분
        t_min = step * 5 
        
        # [A] 탄수화물 흡수 곡선 (소화 작용 시뮬레이션)
        # 식후 60분쯤 피크를 찍는 곡선
        peak_time = 60.0
        absorption = (t_min / peak_time) * np.exp((peak_time - t_min) / 40.0)
        if absorption < 0: absorption = 0
        
        # 이번 5분 동안 오르는 혈당량
        delta_rise = carbs * csf * absorption * 0.045 

        # [B] 자연 감소 및 항상성 유지 (기저 인슐린/대사 작용 대체)
        # 혈당이 100보다 높으면 서서히 내려가려는 성질
        target_bg = 100.0
        correction = (target_bg - bg) * 0.015 

        bg = bg + delta_rise + correction
        
        # 저혈당 방지
        if bg < 10: bg = 10
        
        future_bg.append(round(bg, 1))
        
    return future_bg