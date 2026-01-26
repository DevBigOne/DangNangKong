from settings.schema import LearningRequest
from models.update_slope import slope_calculator

class ParameterUpdateService:
    def __init__(self):
        pass # 파일 경로는 이제 필요 없음

    def update_slopes(self, request_data: LearningRequest):
        
        # 1. 데이터가 있는지 확인
        if not request_data.glucose_logs or not request_data.meal_logs:
             return {
                "rise_slope": request_data.rise_slope,
                "decay_slope": request_data.decay_slope,
                "msg": "데이터 부족으로 업데이트 건너뜀"
            }

        # 2. 리스트 데이터를 DataFrame으로 변환
        bg_df, events_df = slope_calculator.preprocess_from_list(
            request_data.glucose_logs, 
            request_data.meal_logs
        )

        if bg_df.empty:
             return {"msg": "유효한 혈당 데이터 없음"}

        # 3. 오늘 하루치의 실제 기울기 측정
        measured_rise, measured_decay = slope_calculator.calculate_daily_measured_slopes(bg_df, events_df)
        
        # 4. 이동 평균법으로 업데이트
        new_rise = slope_calculator.apply_moving_average(request_data.rise_slope, measured_rise)
        new_decay = slope_calculator.apply_moving_average(request_data.decay_slope, measured_decay)

        return {
            "rise_slope": new_rise,
            "decay_slope": new_decay,
            "measured_today": {
                "rise": round(measured_rise, 2) if measured_rise else 0,
                "decay": round(measured_decay, 2) if measured_decay else 0
            }
        }

parameter_update = ParameterUpdateService()