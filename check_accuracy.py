import joblib
import sys

try:
    model_data = joblib.load('models/svd_model.pkl')
    metadata = model_data.get('metadata', {})
    rmse = metadata.get('rmse', 'N/A')
    mae = metadata.get('mae', 'N/A')
    print(f"Model Accuracy - RMSE: {rmse}, MAE: {mae}")
except Exception as e:
    print(f"Error loading model: {e}")
