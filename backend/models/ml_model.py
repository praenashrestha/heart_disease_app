import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import joblib
import os

class HeartDiseasePredictor:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = [
            'age', 'sex', 'cp', 'trestbps', 'chol', 'fbs',
            'restecg', 'thalach', 'exang', 'oldpeak', 'slope', 'ca', 'thal'
        ]
        self.model_path = 'models/heart_disease_model.pkl'
        self.scaler_path = 'models/scaler.pkl'
        
    def prepare_data(self, data_path='data/heart.csv'):
        """Load and prepare the heart disease dataset"""
        try:
            # Load dataset (you can download from UCI repository)
            df = pd.read_csv(data_path)
            
            # Handle missing values
            df = df.dropna()
            
            # Separate features and target
            X = df[self.feature_names]
            y = df['target']  # 0: no disease, 1: disease
            
            return X, y
        except Exception as e:
            print(f"Error loading data: {e}")
            return None, None
    
    def train_model(self, data_path='data/heart.csv'):
        """Train the heart disease prediction model"""
        X, y = self.prepare_data(data_path)
        
        if X is None:
            return False
        
        # Split the data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale the features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train Random Forest model
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42
        )
        
        self.model.fit(X_train_scaled, y_train)
        
        # Evaluate the model
        y_pred = self.model.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred)
        
        print(f"Model Accuracy: {accuracy:.4f}")
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred))
        
        # Save the model and scaler
        os.makedirs('models', exist_ok=True)
        joblib.dump(self.model, self.model_path)
        joblib.dump(self.scaler, self.scaler_path)
        
        return True
    
    def load_model(self):
        """Load the trained model and scaler"""
        try:
            self.model = joblib.load(self.model_path)
            self.scaler = joblib.load(self.scaler_path)
            return True
        except Exception as e:
            print(f"Error loading model: {e}")
            return False
    
    def predict(self, input_data):
        """Make prediction for heart disease"""
        if self.model is None:
            if not self.load_model():
                raise Exception("Model not available. Please train the model first.")
        
        # Convert input to numpy array and reshape
        input_array = np.array(input_data).reshape(1, -1)
        
        # Scale the input
        input_scaled = self.scaler.transform(input_array)
        
        # Make prediction
        prediction = self.model.predict(input_scaled)[0]
        probability = self.model.predict_proba(input_scaled)
        
        # Calculate confidence score
        confidence_score = max(probability)
        
        # Determine risk level
        if prediction == 0:
            if confidence_score > 0.8:
                risk_level = "low"
            else:
                risk_level = "moderate"
        else:
            if confidence_score > 0.8:
                risk_level = "high"
            else:
                risk_level = "moderate"
        
        return {
            'prediction': int(prediction),
            'confidence_score': float(confidence_score),
            'risk_level': risk_level,
            'probability_no_disease': float(probability[0]),
            'probability_disease': float(probability[1])
        }

# Initialize the predictor
predictor = HeartDiseasePredictor()
