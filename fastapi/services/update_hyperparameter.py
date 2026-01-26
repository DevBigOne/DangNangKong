# 사용자 개인 파라미터 업데이트 (인슐린 저항성, 감쇠계수, 외부 영향등)

class ParameterUpdate:
    
    def __init__(self):
        pass

    def update(self, res, cof):

        # 하이퍼 파라미터 학습하여 적절한 가중치로 업데이트

        parameter = [res, cof]
        return parameter

parameter_update = ParameterUpdate()