from app import db
from datetime import datetime
from sqlalchemy.dialects.postgresql import JSON

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone = db.Column(db.String(20))
    date_of_birth = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    predictions = db.relationship('Prediction', backref='user', lazy=True, cascade='all, delete-orphan')
    recommendations = db.relationship('Recommendation', backref='user', lazy=True, cascade='all, delete-orphan')

class Doctor(db.Model):
    __tablename__ = 'doctors'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialty = db.Column(db.String(100), nullable=False)
    subspecialty = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True)
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    city = db.Column(db.String(50), nullable=False)
    state = db.Column(db.String(50))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    years_experience = db.Column(db.Integer)
    rating = db.Column(db.Float, default=0.0)
    total_ratings = db.Column(db.Integer, default=0)
    consultation_fee = db.Column(db.Integer)
    availability_status = db.Column(db.String(20), default='available')  # available, busy, unavailable
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    recommendations = db.relationship('Recommendation', backref='doctor', lazy=True)

class Prediction(db.Model):
    __tablename__ = 'predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Input features
    age = db.Column(db.Integer, nullable=False)
    sex = db.Column(db.Integer, nullable=False)  # 1: male, 0: female
    chest_pain_type = db.Column(db.Integer, nullable=False)  # 0-3
    resting_bp = db.Column(db.Integer, nullable=False)
    cholesterol = db.Column(db.Integer, nullable=False)
    fasting_blood_sugar = db.Column(db.Integer, nullable=False)  # 1 if >120 mg/dl
    resting_ecg = db.Column(db.Integer, nullable=False)  # 0-2
    max_heart_rate = db.Column(db.Integer, nullable=False)
    exercise_angina = db.Column(db.Integer, nullable=False)  # 1: yes, 0: no
    oldpeak = db.Column(db.Float, nullable=False)  # ST depression
    slope = db.Column(db.Integer, nullable=False)  # 0-2
    ca = db.Column(db.Integer, nullable=False)  # 0-3 major vessels
    thal = db.Column(db.Integer, nullable=False)  # 1,2,3
    
    # Prediction results
    prediction_result = db.Column(db.Integer, nullable=False)  # 0: no disease, 1: disease
    confidence_score = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.String(20), nullable=False)  # low, moderate, high
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    recommendations = db.relationship('Recommendation', backref='prediction', lazy=True)

class Recommendation(db.Model):
    __tablename__ = 'recommendations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=False)
    prediction_id = db.Column(db.Integer, db.ForeignKey('predictions.id'), nullable=False)
    
    recommendation_score = db.Column(db.Float, nullable=False)
    distance_km = db.Column(db.Float)
    reasoning = db.Column(db.Text)  # Why this doctor was recommended
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
