import torch
import torch.nn as nn
# ImageDraw, ImageFont 추가됨
from torchvision import transforms, models
from ultralytics import YOLO
from PIL import Image, ImageDraw, ImageFont 
import io
import os
import platform # 운영체제 확인용 (폰트 경로 때문)

# ======================================================
# [설정] ResNet 가중치 파일 경로 (본인 경로로 수정 필수!)
# ======================================================
RESNET_MODEL_PATH = r"C:\Users\SSAFY\Desktop\S14P11C105\ai\models\food\new_opencv_ckpt_b84_e200.pth"
YOLO_MODEL_PATH = r'C:\Users\SSAFY\Desktop\S14P11C105\ai\models\food\best.pt'
TEST_IMAGE_PATH = r"C:\Users\SSAFY\Desktop\test_images14.webp"

class FoodDetection:

    # 모델 초기화
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"🚀 사용 장치: {self.device}")

        # 1. YOLO 모델 로드
        self.yolo_model = YOLO(YOLO_MODEL_PATH)

        # 2. ResNet 모델 로드 (양 추정용)
        self.resnet_model = self._load_resnet_model(RESNET_MODEL_PATH)
        
        # 3. ResNet용 이미지 전처리기 (224x224 리사이즈 등)
        self.transforms = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])

    # 내부 함수: ResNet 모델 불러오기
    def _load_resnet_model(self, path):
        try:
            model = models.resnet18(weights=None)
            model.fc = nn.Linear(model.fc.in_features, 5) # Q1 ~ Q5
            
            # 가중치 파일 로드 (CPU/GPU 자동 매핑)
            checkpoint = torch.load(path, map_location=self.device, weights_only=False)
            
            # 딕셔너리 구조에 따라 유연하게 로드
            state_dict = None
            if isinstance(checkpoint, dict):
                if 'model_ft' in checkpoint:
                    state_dict = checkpoint['model_ft'].state_dict() if isinstance(checkpoint['model_ft'], nn.Module) else checkpoint['model_ft']
                elif 'state_dict' in checkpoint:
                    state_dict = checkpoint['state_dict']
                else:
                    state_dict = checkpoint
            elif isinstance(checkpoint, nn.Module):
                state_dict = checkpoint.state_dict()
            
            if state_dict:
                model.load_state_dict(state_dict, strict=False)
            else:
                print("⚠️ ResNet 가중치를 제대로 불러오지 못했습니다. (빈 모델 사용)")

            model.to(self.device).eval()
            return model
        except Exception as e:
            print(f"❌ ResNet 로드 실패: {e}")
            return None

    # 이름, 정확도, 박스 위치, **양(Quantity)**을 반환한다.
    def food_detect(self, image_bytes):
        image = Image.open(io.BytesIO(image_bytes))
        
        # YOLO 추론
        results = self.yolo_model(image, verbose=False, conf=0.1, iou=0.4)

        detected_foods = []
    
        for result in results:
            # 감지된 박스들을 하나씩 순회
            for box in result.boxes:
                # ---------------- [기존 YOLO 로직] ----------------
                class_id = int(box.cls[0])
                food_name = result.names[class_id]
                confidence = float(box.conf[0])
                x1_n, y1_n, x2_n, y2_n = box.xyxyn[0].tolist() # 정규화된 좌표 (리턴용)
                
                # ---------------- [추가된 ResNet 로직] ----------------
                quantity_label = "Unknown"
                if self.resnet_model:
                    # 1. 크롭을 위해 절대 좌표(픽셀) 가져오기
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                    
                    # 2. 이미지 자르기 (Crop)
                    # 좌표가 이미지 범위를 벗어나지 않도록 클리핑
                    img_w, img_h = image.size
                    x1 = max(0, x1)
                    y1 = max(0, y1)
                    x2 = min(img_w, x2)
                    y2 = min(img_h, y2)

                    if x2 > x1 and y2 > y1:
                        cropped_img = image.crop((x1, y1, x2, y2))
                        
                        # 3. 전처리 및 추론
                        input_tensor = self.transforms(cropped_img).unsqueeze(0).to(self.device)
                        with torch.no_grad():
                            outputs = self.resnet_model(input_tensor)
                            _, preds = torch.max(outputs, 1)
                            quantity_label = ['Q1', 'Q2', 'Q3', 'Q4', 'Q5'][preds.item()]
                    else:
                        print(f"⚠️ 경고: 잘못된 크롭 좌표 ({food_name}) - 건너뜀")


                # ---------------- [결과 저장] ----------------
                detected_foods.append({
                    "food_name": food_name,
                    "confidence": round(confidence, 2),
                    "quantity": quantity_label,  # <--- 여기가 추가됨!
                    "box": {
                        "x_min": x1_n, 
                        "y_min": y1_n, 
                        "x_max": x2_n, 
                        "y_max": y2_n  
                    }
                })
        return detected_foods

# ======================================================
# 테스트 실행 코드 (메인)
# ======================================================
if __name__ == "__main__":
    # 테스트할 이미지 경로 (상단 상수 사용)
    
    if not os.path.exists(TEST_IMAGE_PATH):
        print(f"❌ 오류: 파일이 존재하지 않습니다.\n경로를 확인해주세요: {TEST_IMAGE_PATH}")
        exit()

    with open(TEST_IMAGE_PATH, "rb") as f:
        img_bytes = f.read()

    print("📂 모델 로딩 중...")
    detector = FoodDetection()

    print(f"🔍 이미지 분석 중... ({os.path.basename(TEST_IMAGE_PATH)})")
    results = detector.food_detect(img_bytes)
    
    print("-" * 50)
    if not results:
        print("❌ 감지된 음식이 없습니다.")
    else:
        print(f"✅ 총 {len(results)}개의 음식을 찾았습니다!\n")
        for i, item in enumerate(results):
            name = item['food_name']
            conf = item['confidence']
            qty = item['quantity'] # 양 정보
            box = item['box']
            
            print(f"[{i+1}] {name} (확신도: {conf})")
            print(f"    └ 🍱 양 추정: {qty}")
            print(f"    └ 📍 위치: x({box['x_min']:.2f}~{box['x_max']:.2f}), y({box['y_min']:.2f}~{box['y_max']:.2f})")
        print("-" * 50)

        # ======================================================
        # [시각화: 결과 이미지 그리기] 로컬 테스트용
        # ======================================================
        print("🖼️ 결과 이미지 생성 중...")
        
        # 1. 원본 이미지를 PIL Image 객체로 엽니다.
        visualization_image = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        draw = ImageDraw.Draw(visualization_image)
        img_width, img_height = visualization_image.size

        # 2. 폰트 설정 (운영체제별 기본 폰트 시도, 실패시 기본 폰트)
        try:
            font_size = max(20, int(img_height / 30)) # 이미지 크기에 비례하게 폰트 크기 설정
            if platform.system() == "Windows":
                font = ImageFont.truetype("arial.ttf", font_size)
            elif platform.system() == "Darwin": # macOS
                font = ImageFont.truetype("Helvetica.ttc", font_size)
            else: # Linux 등
                font = ImageFont.truetype("DejaVuSans.ttf", font_size)
        except IOError:
            print("⚠️ 시스템 폰트를 찾을 수 없어 기본 폰트를 사용합니다.")
            font = ImageFont.load_default()

        # 색상 설정
        box_color = (255, 50, 50)       # 박스 테두리 색 (빨강 계열)
        text_bg_color = (255, 50, 50)   # 텍스트 배경색
        text_color = (255, 255, 255)    # 텍스트 글자색 (흰색)

        # 3. 결과 순회하며 그리기
        for item in results:
            box_data = item['box']
            
            # 정규화된 좌표(0.0~1.0)를 실제 픽셀 좌표로 변환
            x1 = int(box_data['x_min'] * img_width)
            y1 = int(box_data['y_min'] * img_height)
            x2 = int(box_data['x_max'] * img_width)
            y2 = int(box_data['y_max'] * img_height)

            # 3-1. 바운딩 박스 그리기
            line_width = max(3, int(img_width / 300)) # 이미지 크기에 비례한 선 두께
            draw.rectangle([(x1, y1), (x2, y2)], outline=box_color, width=line_width)

            # 3-2. 라벨 텍스트 준비 (이름, 양, 확신도)
            label_text = f"{item['food_name']} [{item['quantity']}] ({item['confidence']})"
            
            # 텍스트 배경 박스 크기 계산 (가독성을 위해)
            text_bbox = draw.textbbox((x1, y1), label_text, font=font)
            text_width = text_bbox[2] - text_bbox[0]
            text_text_height = text_bbox[3] - text_bbox[1]
            
            # 텍스트 배경 그리기 (박스 좌상단 위쪽)
            draw.rectangle(
                [(x1, y1 - text_text_height - 10), (x1 + text_width + 10, y1)],
                fill=text_bg_color, outline=text_bg_color
            )
            
            # 텍스트 그리기
            draw.text((x1 + 5, y1 - text_text_height - 5), label_text, fill=text_color, font=font)

        # 4. 이미지 띄우기 (로컬 환경 기본 이미지 뷰어 실행)
        visualization_image.show()
        print("✨ 이미지 시각화 완료!")