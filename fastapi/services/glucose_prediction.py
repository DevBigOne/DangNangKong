import pickle

class GlucosePrediction:

    def __init__(self):
        # self.weights = pickle.load(open("models/glucose_model.pkl", "rb"))
        pass

    def predict(self, carb, prot, fat, fiber, sodium, bg, bp):

        # 만약 수학적 모델링으로 예측하게 된다면?
        # 시간에 따른 예측치를 배열로 반환한다.
        predicted_value = [carb, fiber, prot, fat, sodium, bg, bp]
        return predicted_value
    

glucose_pred = GlucosePrediction()