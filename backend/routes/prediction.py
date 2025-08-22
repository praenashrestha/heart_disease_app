from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database_models import User, Prediction, Recommendation
from models.ml_model import predictor
from utils.recommendation import recommendation_engine
from app import db

prediction_bp = Blueprint('prediction', __name__)

@prediction_bp.route('/predict', methods=['POST'])
@jwt_required()
def predict_heart_disease():
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        # Validate required input features
        required_features = [
            'age', 'sex', 'chest_pain_type', 'resting_bp', 'cholesterol',
            'fasting_blood_sugar', 'resting_ecg', 'max_heart_rate',
            'exercise_angina', 'oldpeak', 'slope', 'ca', 'thal'
        ]
        
        for feature in required_features:
            if feature not in data:
                return jsonify({'error': f'Missing required field: {feature}'}), 400
        
        # Validate input ranges
        validations = {
            'age': (1, 120),
            'sex': (0, 1),
            'chest_pain_type': (0, 3),
            'resting_bp': (50, 300),
            'cholesterol': (100, 600),
            'fasting_blood_sugar': (0, 1),
            'resting_ecg': (0, 2),
            'max_heart_rate': (60, 220),
            'exercise_angina': (0, 1),
            'oldpeak': (0, 10),
            'slope': (0, 2),
            'ca': (0, 3),
            'thal': (1, 3)
        }
        
        for feature, (min_val, max_val) in validations.items():
            value = data[feature]
            if not isinstance(value, (int, float)) or not (min_val <= value <= max_val):
                return jsonify({
                    'error': f'{feature} must be between {min_val} and {max_val}'
                }), 400
        
        # Prepare input for prediction
        input_features = [
            data['age'], data['sex'], data['chest_pain_type'],
            data['resting_bp'], data['cholesterol'], data['fasting_blood_sugar'],
            data['resting_ecg'], data['max_heart_rate'], data['exercise_angina'],
            data['oldpeak'], data['slope'], data['ca'], data['thal']
        ]
        
        # Make prediction
        result = predictor.predict(input_features)
        
        # Save prediction to database
        prediction = Prediction(
            user_id=user_id,
            age=data['age'],
            sex=data['sex'],
            chest_pain_type=data['chest_pain_type'],
            resting_bp=data['resting_bp'],
            cholesterol=data['cholesterol'],
            fasting_blood_sugar=data['fasting_blood_sugar'],
            resting_ecg=data['resting_ecg'],
            max_heart_rate=data['max_heart_rate'],
            exercise_angina=data['exercise_angina'],
            oldpeak=data['oldpeak'],
            slope=data['slope'],
            ca=data['ca'],
            thal=data['thal'],
            prediction_result=result['prediction'],
            confidence_score=result['confidence_score'],
            risk_level=result['risk_level']
        )
        
        db.session.add(prediction)
        db.session.commit()
        
        # Get doctor recommendations
        user_location = data.get('location')  # Optional: {'latitude': float, 'longitude': float}
        doctor_recommendations = recommendation_engine.recommend_doctors(
            result, user_location, limit=5
        )
        
        # Save recommendations to database
        recommendation_objects = []
        for rec in doctor_recommendations:
            recommendation_obj = Recommendation(
                user_id=user_id,
                doctor_id=rec['doctor'].id,
                prediction_id=prediction.id,
                recommendation_score=rec['score'],
                distance_km=rec['distance_km'],
                reasoning=rec['reasoning']
            )
            db.session.add(recommendation_obj)
            recommendation_objects.append(recommendation_obj)
        
        db.session.commit()
        
        # Format response
        recommendations_data = []
        for i, rec in enumerate(doctor_recommendations):
            doctor = rec['doctor']
            recommendations_data.append({
                'id': recommendation_objects[i].id,
                'doctor': {
                    'id': doctor.id,
                    'name': doctor.name,
                    'specialty': doctor.specialty,
                    'subspecialty': doctor.subspecialty,
                    'phone': doctor.phone,
                    'email': doctor.email,
                    'address': doctor.address,
                    'city': doctor.city,
                    'rating': doctor.rating,
                    'years_experience': doctor.years_experience,
                    'consultation_fee': doctor.consultation_fee
                },
                'score': rec['score'],
                'distance_km': rec['distance_km'],
                'reasoning': rec['reasoning']
            })
        
        return jsonify({
            'prediction': {
                'id': prediction.id,
                'result': result['prediction'],
                'risk_level': result['risk_level'],
                'confidence_score': result['confidence_score'],
                'probability_no_disease': result['probability_no_disease'],
                'probability_disease': result['probability_disease'],
                'message': get_prediction_message(result)
            },
            'recommendations': recommendations_data
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@prediction_bp.route('/history', methods=['GET'])
@jwt_required()
def get_prediction_history():
    try:
        user_id = get_jwt_identity()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        predictions = Prediction.query.filter_by(user_id=user_id)\
                                    .order_by(Prediction.created_at.desc())\
                                    .paginate(page=page, per_page=per_page, error_out=False)
        
        prediction_data = []
        for pred in predictions.items:
            prediction_data.append({
                'id': pred.id,
                'prediction_result': pred.prediction_result,
                'risk_level': pred.risk_level,
                'confidence_score': pred.confidence_score,
                'created_at': pred.created_at.isoformat(),
                'input_data': {
                    'age': pred.age,
                    'sex': pred.sex,
                    'chest_pain_type': pred.chest_pain_type,
                    'resting_bp': pred.resting_bp,
                    'cholesterol': pred.cholesterol,
                    'max_heart_rate': pred.max_heart_rate
                }
            })
        
        return jsonify({
            'predictions': prediction_data,
            'total': predictions.total,
            'pages': predictions.pages,
            'current_page': predictions.page,
            'has_next': predictions.has_next,
            'has_prev': predictions.has_prev
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prediction_bp.route('/<int:prediction_id>', methods=['GET'])
@jwt_required()
def get_prediction_detail(prediction_id):
    try:
        user_id = get_jwt_identity()
        
        prediction = Prediction.query.filter_by(id=prediction_id, user_id=user_id).first()
        if not prediction:
            return jsonify({'error': 'Prediction not found'}), 404
        
        # Get associated recommendations
        recommendations = Recommendation.query.filter_by(prediction_id=prediction_id).all()
        
        recommendations_data = []
        for rec in recommendations:
            doctor = rec.doctor
            recommendations_data.append({
                'id': rec.id,
                'doctor': {
                    'id': doctor.id,
                    'name': doctor.name,
                    'specialty': doctor.specialty,
                    'phone': doctor.phone,
                    'email': doctor.email,
                    'city': doctor.city,
                    'rating': doctor.rating
                },
                'score': rec.recommendation_score,
                'distance_km': rec.distance_km,
                'reasoning': rec.reasoning
            })
        
        return jsonify({
            'prediction': {
                'id': prediction.id,
                'prediction_result': prediction.prediction_result,
                'risk_level': prediction.risk_level,
                'confidence_score': prediction.confidence_score,
                'created_at': prediction.created_at.isoformat(),
                'input_data': {
                    'age': prediction.age,
                    'sex': prediction.sex,
                    'chest_pain_type': prediction.chest_pain_type,
                    'resting_bp': prediction.resting_bp,
                    'cholesterol': prediction.cholesterol,
                    'fasting_blood_sugar': prediction.fasting_blood_sugar,
                    'resting_ecg': prediction.resting_ecg,
                    'max_heart_rate': prediction.max_heart_rate,
                    'exercise_angina': prediction.exercise_angina,
                    'oldpeak': prediction.oldpeak,
                    'slope': prediction.slope,
                    'ca': prediction.ca,
                    'thal': prediction.thal
                }
            },
            'recommendations': recommendations_data
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def get_prediction_message(result):
    """Generate user-friendly message based on prediction result"""
    risk_level = result['risk_level']
    confidence = result['confidence_score']
    
    if result['prediction'] == 0:
        if confidence > 0.8:
            return "Good news! Based on your inputs, you have a low risk of heart disease. Continue maintaining a healthy lifestyle."
        else:
            return "Your inputs suggest a low to moderate risk. Consider regular check-ups with your healthcare provider."
    else:
        if risk_level == 'high':
            return "Your inputs indicate a higher risk of heart disease. We strongly recommend consulting with a cardiologist soon."
        else:
            return "Your inputs suggest some risk factors for heart disease. Please consult with a healthcare provider for proper evaluation."
