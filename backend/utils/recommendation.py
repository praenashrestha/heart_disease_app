import math
from models.database_models import Doctor
from app import db

class DoctorRecommendationEngine:
    def __init__(self):
        self.weights = {
            'specialty_match': 0.4,
            'distance': 0.25,
            'rating': 0.2,
            'experience': 0.1,
            'availability': 0.05
        }
    
    def calculate_distance(self, lat1, lon1, lat2, lon2):
        """Calculate distance between two points using Haversine formula"""
        if not all([lat1, lon1, lat2, lon2]):
            return float('inf')
        
        R = 6371  # Earth's radius in kilometers
        
        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c
    
    def get_specialty_score(self, doctor, risk_level):
        """Calculate specialty match score based on risk level"""
        specialty_scores = {
            'low': {
                'General Practice': 1.0,
                'Family Medicine': 1.0,
                'Internal Medicine': 0.8,
                'Cardiology': 0.6
            },
            'moderate': {
                'Internal Medicine': 1.0,
                'Cardiology': 1.0,
                'General Practice': 0.7,
                'Family Medicine': 0.7
            },
            'high': {
                'Cardiology': 1.0,
                'Interventional Cardiology': 1.0,
                'Cardiac Surgery': 0.9,
                'Internal Medicine': 0.6
            }
        }
        
        return specialty_scores.get(risk_level, {}).get(doctor.specialty, 0.3)
    
    def normalize_score(self, value, min_val, max_val):
        """Normalize score to 0-1 range"""
        if max_val == min_val:
            return 1.0
        return (value - min_val) / (max_val - min_val)
    
    def recommend_doctors(self, prediction_result, user_location=None, limit=5):
        """
        Recommend doctors based on prediction results and user preferences
        
        Args:
            prediction_result: dict with prediction, risk_level, confidence_score
            user_location: dict with 'latitude', 'longitude' keys
            limit: number of doctors to recommend
        """
        risk_level = prediction_result['risk_level']
        
        # Get all available doctors
        doctors = Doctor.query.filter_by(availability_status='available').all()
        
        if not doctors:
            return []
        
        recommendations = []
        
        # Calculate distances if user location is provided
        distances = {}
        if user_location:
            for doctor in doctors:
                distances[doctor.id] = self.calculate_distance(
                    user_location['latitude'], user_location['longitude'],
                    doctor.latitude, doctor.longitude
                )
        
        # Get min/max values for normalization
        if distances:
            min_distance = min(d for d in distances.values() if d != float('inf'))
            max_distance = max(d for d in distances.values() if d != float('inf'))
        else:
            min_distance = max_distance = 0
        
        min_experience = min(d.years_experience or 0 for d in doctors)
        max_experience = max(d.years_experience or 0 for d in doctors)
        
        for doctor in doctors:
            # Calculate individual scores
            specialty_score = self.get_specialty_score(doctor, risk_level)
            
            # Distance score (closer is better)
            if user_location and doctor.id in distances:
                distance_km = distances[doctor.id]
                if distance_km == float('inf'):
                    distance_score = 0
                else:
                    distance_score = 1 - self.normalize_score(distance_km, min_distance, max_distance)
            else:
                distance_score = 0.5  # Neutral score if no location data
                distance_km = None
            
            # Rating score (higher is better)
            rating_score = (doctor.rating or 0) / 5.0
            
            # Experience score (more experience is better)
            experience_score = self.normalize_score(
                doctor.years_experience or 0, min_experience, max_experience
            )
            
            # Availability score
            availability_score = 1.0 if doctor.availability_status == 'available' else 0.0
            
            # Calculate weighted total score
            total_score = (
                self.weights['specialty_match'] * specialty_score +
                self.weights['distance'] * distance_score +
                self.weights['rating'] * rating_score +
                self.weights['experience'] * experience_score +
                self.weights['availability'] * availability_score
            )
            
            # Generate reasoning
            reasoning = self.generate_reasoning(
                doctor, risk_level, specialty_score, distance_km, rating_score
            )
            
            recommendations.append({
                'doctor': doctor,
                'score': total_score,
                'distance_km': distance_km,
                'reasoning': reasoning,
                'specialty_match': specialty_score,
                'rating_score': rating_score,
                'experience_score': experience_score
            })
        
        # Sort by score and return top recommendations
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:limit]
    
    def generate_reasoning(self, doctor, risk_level, specialty_score, distance_km, rating_score):
        """Generate human-readable reasoning for the recommendation"""
        reasons = []
        
        # Specialty reasoning
        if specialty_score >= 0.8:
            reasons.append(f"Highly specialized in treating {risk_level} risk heart conditions")
        elif specialty_score >= 0.6:
            reasons.append(f"Well-qualified to handle {risk_level} risk cases")
        
        # Distance reasoning
        if distance_km and distance_km < 10:
            reasons.append("Located nearby for convenient access")
        elif distance_km and distance_km < 30:
            reasons.append("Reasonable distance for specialized care")
        
        # Rating reasoning
        if rating_score >= 0.8:
            reasons.append("Highly rated by patients")
        elif rating_score >= 0.6:
            reasons.append("Well-reviewed by patients")
        
        # Experience reasoning
        if doctor.years_experience and doctor.years_experience >= 15:
            reasons.append("Extensive clinical experience")
        elif doctor.years_experience and doctor.years_experience >= 5:
            reasons.append("Solid clinical background")
        
        return "; ".join(reasons) if reasons else "Available healthcare provider in your area"

# Initialize the recommendation engine
recommendation_engine = DoctorRecommendationEngine()
