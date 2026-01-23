from ultralytics import YOLO
from PIL import Image
import io


class FoodDetection:

    # 모델 초기화
    def __init__ (self):
        self.model = YOLO('../models/best.pt') 

    # 이름, 정확도, 박스 위치를 반환한다.
    def food_detect(self, image_bytes):

        image = Image.open(io.BytesIO(image_bytes))
        results = self.model(image)

        detected_foods = []
    
        for result in results:
            # 감지된 박스들을 하나씩 순회
            for box in result.boxes:
                class_id = int(box.cls[0])
                food_name = result.names[class_id]
                confidence = float(box.conf[0])
                x1, y1, x2, y2 = box.xyxyn[0].tolist() # 1: 왼쪽 위 지점, 2: 오른쪽 아래 지점
                detected_foods.append({
                    "food_name": food_name,
                    "confidence": round(confidence, 2),
                    "box": {
                        "x_min": x1, 
                        "y_min": y1, 
                        "x_max": x2, 
                        "y_max": y2  
                    }
                })
        return detected_foods

food = FoodDetection()