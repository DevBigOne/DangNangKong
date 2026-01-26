## main.py
1. 음식 AI 분석 요청
- /api/v1/ai/food/analyze

2. 혈당 예측 생성
- /api/v1/predictions

3. 학습 이벤트 (사용자 가중치 업데이트)
- /api/v1/learning/events

## services
1. food_detection.py
- 입력: 이미지 파일
    - 음식 예측하여 결과값 반환 (음식 이름, 확신도, 음식의 위치를 선으로 나타내고 싶다면?)
    > "result": {
        "food_name": food_name,
        "confidence": round(confidence, 2),
        "box": {
                "x_min": x1, 
                "y_min": y1, 
                "x_max": x2, 
                "y_max": y2  
                }
            }

2. glucose_prediction.py
- 입력: 환자데이터와 음식 데이터
    - 혈당값 예측하여 결과 25개의 원소를 가진 배열 반환
    > {"result": [0, 1, ...25]}

3. update_hyperparameter.py
- 사용자의 혈당 상승 기울기 학습

## models
1. best.pt - food_detection에 사용하여 예측값을 반환

2. prediction_model_ex_insulin - glucose_prediction.py에 사용

3. ~~train.py~~