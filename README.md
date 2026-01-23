## main.py
1. 음식 AI 분석 요청
- /api/v1/ai/food/analyze
2. 혈당 예측 생성
- /api/v1/predictions
3. 학습 이벤트 (사용자 가중치 업데이트)
- /api/v1/learning/events

## services
1. food_detection.py
- 음식 예측하여 결과값 반환 (음식이름)
2. glucose_prediction.py
- 혈당값 예측하여 결과 모음(배열) 반환
3. update_hyperparameter.py
- 사용자의 혈당 상승 기울기 학습

## models
1. best.pt - food_detection에 사용
2. ~~prediction.py~~ - glucose_prediction.py에 사용
3. ~~train.py~~