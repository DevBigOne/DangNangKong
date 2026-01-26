from settings.schema import LearningRequest
from models.update_slope import slope_calculator

class ParameterUpdateService:
    def __init__(self):
        pass 

    def update_slopes(self, request_data: LearningRequest):
        
        # 0. 기본 반환값 설정 (실패 시 기존 값을 그대로 돌려주기 위함)
        default_response = {
            "rise_slope": request_data.rise_slope,
            "decay_slope": request_data.decay_slope
        }

        # 1. 데이터가 있는지 확인 (리스트가 비어있는지)
        if not request_data.glucose_logs or not request_data.meal_logs:
             print("⚠️ 데이터 부족: 로그 리스트가 비어있습니다.")
             return default_response

        # 2. 리스트 데이터를 DataFrame으로 변환
        bg_df, events_df = slope_calculator.preprocess_from_list(
            request_data.glucose_logs, 
            request_data.meal_logs
        )

        # 변환 후 데이터가 비어있는지 재확인
        if bg_df.empty:
             print("⚠️ 데이터 오류: 유효한 혈당 데이터프레임을 생성할 수 없습니다.")
             return default_response

        # 3. 오늘 하루치의 실제 기울기 측정
        measured_rise, measured_decay = slope_calculator.calculate_daily_measured_slopes(bg_df, events_df)
        
        # (로그 확인용)
        if measured_rise is None:
            print("ℹ️ 분석 결과: 유효한 식사 이벤트를 찾지 못해 기울기를 측정하지 못했습니다.")
        else:
            print(f"✅ 분석 완료: 측정된 상승({measured_rise:.2f}), 하강({measured_decay:.2f})")

        # 4. 이동 평균법으로 업데이트
        # (measured 값이 None이면 slope_calculator 내부에서 알아서 기존 값을 반환함)
        new_rise = slope_calculator.apply_moving_average(request_data.rise_slope, measured_rise)
        new_decay = slope_calculator.apply_moving_average(request_data.decay_slope, measured_decay)

        # 5. 최종 결과 반환 (항상 숫자값 2개 리턴)
        return {
            "rise_slope": new_rise,
            "decay_slope": new_decay,
        }

parameter_update = ParameterUpdateService()