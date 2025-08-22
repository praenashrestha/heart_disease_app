from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database_models import Doctor, Recommendation
from app import db
from sqlalchemy import func

doctor_bp = Blueprint('doctor', __name__)

@doctor_bp.route('/', methods=['GET'])
@jwt_required()
def get_doctors():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        specialty = request.args.get('specialty')
        city = request.args.get('city')
        min_rating = request.args.get('min_rating', type=float)
        
        query = Doctor.query
        
        # Apply filters
        if specialty:
            query = query.filter(Doctor.specialty.ilike(f'%{specialty}%'))
        if city:
            query = query.filter(Doctor.city.ilike(f'%{city}%'))
        if min_rating:
            query = query.filter(Doctor.rating >= min_rating)
        
        # Order by rating and experience
        query = query.order_by(Doctor.rating.desc(), Doctor.years_experience.desc())
        
        doctors = query.paginate(page=page, per_page=per_page, error_out=False)
        
        doctors_data = []
        for doctor in doctors.items:
            doctors_data.append({
                'id': doctor.id,
                'name': doctor.name,
                'specialty': doctor.specialty,
                'subspecialty': doctor.subspecialty,
                'city': doctor.city,
                'state': doctor.state,
                'rating': doctor.rating,
                'total_ratings': doctor.total_ratings,
                'years_experience': doctor.years_experience,
                'consultation_fee': doctor.consultation_fee,
                'availability_status': doctor.availability_status
            })
        
        return jsonify({
            'doctors': doctors_data,
            'total': doctors.total,
            'pages': doctors.pages,
            'current_page': doctors.page,
            'has_next': doctors.has_next,
            'has_prev': doctors.has_prev
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@doctor_bp.route('/<int:doctor_id>', methods=['GET'])
@jwt_required()
def get_doctor_detail(doctor_id):
    try:
        doctor = Doctor.query.get(doctor_id)
        if not doctor:
            return jsonify({'error': 'Doctor not found'}), 404
        
        return jsonify({
            'doctor': {
                'id': doctor.id,
                'name': doctor.name,
                'specialty': doctor.specialty,
                'subspecialty': doctor.subspecialty,
                'email': doctor.email,
                'phone': doctor.phone,
                'address': doctor.address,
                'city': doctor.city,
                'state': doctor.state,
                'rating': doctor.rating,
                'total_ratings': doctor.total_ratings,
                'years_experience': doctor.years_experience,
                'consultation_fee': doctor.consultation_fee,
                'availability_status': doctor.availability_status,
                'created_at': doctor.created_at.isoformat()
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@doctor_bp.route('/specialties', methods=['GET'])
@jwt_required()
def get_specialties():
    try:
        specialties = db.session.query(Doctor.specialty, func.count(Doctor.id).label('count'))\
                               .group_by(Doctor.specialty)\
                               .order_by(func.count(Doctor.id).desc())\
                               .all()
        
        specialty_data = [{'specialty': s[0], 'count': s[1]} for s in specialties]
        
        return jsonify({'specialties': specialty_data}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@doctor_bp.route('/cities', methods=['GET'])
@jwt_required()
def get_cities():
    try:
        cities = db.session.query(Doctor.city, func.count(Doctor.id).label('count'))\
                          .filter(Doctor.city.isnot(None))\
                          .group_by(Doctor.city)\
                          .order_by(func.count(Doctor.id).desc())\
                          .limit(50)\
                          .all()
        
        city_data = [{'city': c[0], 'count': c[1]} for c in cities]
        
        return jsonify({'cities': city_data}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@doctor_bp.route('/recommendations', methods=['GET'])
@jwt_required()
def get_user_recommendations():
    try:
        user_id = get_jwt_identity()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        recommendations = Recommendation.query.filter_by(user_id=user_id)\
                                            .order_by(Recommendation.created_at.desc())\
                                            .paginate(page=page, per_page=per_page, error_out=False)
        
        recommendations_data = []
        for rec in recommendations.items:
            doctor = rec.doctor
            recommendations_data.append({
                'id': rec.id,
                'doctor': {
                    'id': doctor.id,
                    'name': doctor.name,
                    'specialty': doctor.specialty,
                    'city': doctor.city,
                    'phone': doctor.phone,
                    'email': doctor.email,
                    'rating': doctor.rating
                },
                'recommendation_score': rec.recommendation_score,
                'distance_km': rec.distance_km,
                'reasoning': rec.reasoning,
                'created_at': rec.created_at.isoformat(),
                'prediction_id': rec.prediction_id
            })
        
        return jsonify({
            'recommendations': recommendations_data,
            'total': recommendations.total,
            'pages': recommendations.pages,
            'current_page': recommendations.page,
            'has_next': recommendations.has_next,
            'has_prev': recommendations.has_prev
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
