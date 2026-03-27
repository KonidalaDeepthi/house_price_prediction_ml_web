"""
Views for House Price Prediction Application
Handles model loading and price prediction with proper validation
"""

import json
import pickle
import numpy as np
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render
import os
import logging

# Setup logging for debugging
logger = logging.getLogger(__name__)

# Get the base directory path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Global variables to store model, scaler, and columns (loaded once)
model = None
scaler = None
columns = None

def load_model_artifacts():
    """Load the trained model, scaler, and columns from pickle files"""
    global model, scaler, columns
    
    if model is None or scaler is None or columns is None:
        try:
            # Try to load the XGBoost model
            model_path = os.path.join(BASE_DIR, 'house_price_model.pkl')
            if not os.path.exists(model_path):
                # Fallback to house_model.pkl if house_price_model.pkl doesn't exist
                model_path = os.path.join(BASE_DIR, 'house_model.pkl')
            
            model = pickle.load(open(model_path, 'rb'))
            
            # Load scaler
            scaler_path = os.path.join(BASE_DIR, 'scaler.pkl')
            scaler = pickle.load(open(scaler_path, 'rb'))
            
            # Load columns
            columns_path = os.path.join(BASE_DIR, 'columns.json')
            with open(columns_path, 'r') as f:
                columns = json.load(f)['data_columns']
            
            logger.info(f"✓ Model loaded successfully from {model_path}")
            logger.info(f"✓ Total features: {len(columns)}")
            print(f"✓ Model loaded successfully from {model_path}")
            print(f"✓ Total features: {len(columns)}")
            
        except Exception as e:
            logger.error(f"✗ Error loading model: {str(e)}")
            print(f"✗ Error loading model: {str(e)}")
            raise

def validate_inputs(total_sqft, bhk, bath, balcony):
    """
    Validate input values are realistic for Bengaluru apartments
    
    Returns: (is_valid, error_message)
    """
    # Validate total_sqft (reasonable range: 300-5000 sqft)
    if total_sqft < 300:
        return False, "⚠️ Area too small. Minimum 300 sqft required."
    if total_sqft > 5000:
        return False, "⚠️ Area too large. Maximum 5000 sqft allowed."
    
    # Validate BHK (1-6)
    if bhk < 1 or bhk > 6:
        return False, "⚠️ Invalid BHK. Must be between 1 and 6."
    
    # Validate bathrooms (1-5)
    if bath < 1 or bath > 5:
        return False, "⚠️ Invalid bathrooms. Must be between 1 and 5."
    
    # Validate balconies (0-4)
    if balcony < 0 or balcony > 4:
        return False, "⚠️ Invalid balconies. Must be between 0 and 4."
    
    # Validate sqft per room ratio (at least 250 sqft per room)
    sqft_per_room = total_sqft / bhk
    if sqft_per_room < 250:
        return False, f"⚠️ Area too small for {bhk} BHK. Minimum 250 sqft per room."
    
    return True, None

def predict_price(total_sqft, bath, bhk, balcony, location):
    """
    Predict house price based on input features using trained XGBoost model
    
    Parameters:
    - total_sqft: Total square feet (float)
    - bath: Number of bathrooms (int)
    - bhk: Number of bedrooms (int)
    - balcony: Number of balconies (int)
    - location: Location name (string)
    
    Returns:
    - Predicted price in Lakhs (float)
    - location_used: Actual location used in prediction
    
    Note: Model predicts directly in Lakhs.
    """
    
    global model, scaler, columns
    
    # Ensure model is loaded
    if model is None or scaler is None or columns is None:
        load_model_artifacts()
    
    try:
        # DEBUG: Print input values
        print("Input:", total_sqft, bath, bhk, location)
        print(f"  balcony: {balcony} (type: {type(balcony).__name__})")
        print(f"  location: {location}")
        print(f"  total_sqft: {total_sqft} (type: {type(total_sqft).__name__})")
        print(f"  bath: {bath} (type: {type(bath).__name__})")
        print(f"  bhk: {bhk} (type: {type(bhk).__name__})")
        
        # Create input array with all features (must match training features exactly)
        x = np.zeros(len(columns))
        
        # Fill numeric features in correct order: total_sqft, bath, bhk, balcony, price_per_sqft
        x[columns.index('total_sqft')] = float(total_sqft)
        x[columns.index('bath')] = int(bath)
        x[columns.index('bhk')] = int(bhk)
        x[columns.index('balcony')] = int(balcony)
        
        # Calculate price_per_sqft using estimated average price in CRORES
        # Based on training data, average price is around 40-50 Crores for typical properties
        # This is a feature used during training, so we need a reasonable estimate
        estimated_avg_price_crores = 40  # Using 40 Crores as baseline
        price_per_sqft = (estimated_avg_price_crores * 100000) / float(total_sqft)
        x[columns.index('price_per_sqft')] = price_per_sqft
        
        print(f"  Estimated price_per_sqft: {price_per_sqft:.2f} (for calculation)")
        
        # Initialize all location features to 0 (they're one-hot encoded)
        for col in columns:
            if col.startswith('location_'):
                col_idx = columns.index(col)
                x[col_idx] = 0
        
        # Handle location encoding - set selected location to 1
        location_col = f'location_{location}'
        location_used = location
        
        if location_col in columns:
            # Known location - set it to 1
            x[columns.index(location_col)] = 1
            print(f"  Location: {location} (KNOWN - found in training data)")
        else:
            # Unknown location - map to 'other'
            other_col = 'location_other'
            if other_col in columns:
                x[columns.index(other_col)] = 1
                location_used = 'other'
                print(f"  Location: {location} → MAPPED TO 'other' (unknown location)")
            else:
                # Fallback: use first location if 'other' doesn't exist (shouldn't happen)
                first_location_col = [c for c in columns if c.startswith('location_')][0]
                x[columns.index(first_location_col)] = 1
                location_used = first_location_col.replace('location_', '')
                print(f"  Location: FALLBACK to {location_used}")
        
        print(f"  Feature vector shape: {x.shape}")
        print(f"  Non-zero features: {np.count_nonzero(x)}")
        
        # Scale features using loaded scaler (CRITICAL: scaler was fit on training data)
        x_scaled = scaler.transform([x])
        
        # Make prediction using XGBoost model
        # Model outputs PRICE IN LAKHS directly
        prediction_raw = model.predict(x_scaled)[0]
        predicted_price_lakhs = float(prediction_raw)

        print("Raw Prediction:", predicted_price_lakhs)
        print(f"[DEBUG] Raw prediction (Lakhs): {predicted_price_lakhs:.4f}")
        
        # Ensure non-negative price
        if predicted_price_lakhs < 0:
            print(f"[WARNING] Negative prediction {predicted_price_lakhs:.4f}, setting to 0")
            predicted_price_lakhs = 0
        
        print(f"  Final prediction (Lakhs): {predicted_price_lakhs:.2f}")
        
        return predicted_price_lakhs, location_used
        
    except Exception as e:
        logger.error(f"Error in prediction: {str(e)}")
        print(f"[ERROR] Prediction error: {str(e)}")
        raise

def home(request):
    """Render the home page with prediction form"""
    return render(request, 'index.html')

@csrf_exempt
@require_http_methods(["POST"])
def predict(request):
    """
    API endpoint for house price prediction
    Accepts POST request with JSON data containing:
    - total_sqft: Total area in square feet (300-5000)
    - bhk: Number of bedrooms (1-6)
    - bath: Number of bathrooms (1-5)
    - balcony: Number of balconies (0-4)
    - location: Location name
    
    Returns JSON with predicted price in Lakhs
    """
    try:
        # Parse JSON request data
        data = json.loads(request.body)
        
        # Extract input values
        total_sqft_raw = data.get('total_sqft', 0)
        bhk_raw = data.get('bhk', 0)
        bath_raw = data.get('bath', 0)
        balcony_raw = data.get('balcony', 0)
        location_raw = data.get('location', 'other')
        
        print(f"\n[API REQUEST] Raw values received:")
        print(f"  total_sqft: {total_sqft_raw}")
        print(f"  bhk: {bhk_raw}")
        print(f"  bath: {bath_raw}")
        print(f"  balcony: {balcony_raw}")
        print(f"  location: {location_raw}")
        
        # Convert to correct numeric types
        try:
            total_sqft = float(total_sqft_raw)
            bhk = int(bhk_raw)
            bath = int(bath_raw)
            balcony = int(balcony_raw)
            location = str(location_raw).strip()
        except (ValueError, TypeError) as e:
            return JsonResponse({
                'success': False,
                'error': f'Invalid input format. Please enter valid numbers for area, BHK, bathrooms, and balconies.'
            }, status=400)
        
        # Validate inputs are realistic
        is_valid, error_msg = validate_inputs(total_sqft, bhk, bath, balcony)
        if not is_valid:
            return JsonResponse({
                'success': False,
                'error': error_msg
            }, status=400)
        
        print(f"[VALIDATION] All inputs are valid ✓")
        
        # Make prediction
        predicted_price_lakhs, location_used = predict_price(
            total_sqft=total_sqft,
            bath=bath,
            bhk=bhk,
            balcony=balcony,
            location=location
        )
        
        print(f"\n[PREDICTION RESULT]")
        print(f"  Estimated Price (Lakhs): {predicted_price_lakhs:.2f}")
        
        # Sanity check: price should be reasonable
        if predicted_price_lakhs < 10 or predicted_price_lakhs > 500:
            logger.warning(f"[SANITY CHECK] Prediction seems unusual: {predicted_price_lakhs:.2f} Lakhs")
            print(f"[WARNING] Prediction seems unusual: ₹{predicted_price_lakhs:.2f} Lakhs")

        price_per_sqft = (predicted_price_lakhs * 100000) / total_sqft  # convert Lakhs to rupees once

        print(f"  Price per sqft: ₹{price_per_sqft:.0f}")
        print(f"  Location used: {location_used}\n")

        # Additional validation for unrealistic per sqft values
        if price_per_sqft > 20000:
            logger.error("[VALIDATION] Unrealistic prediction – check input or scaling")
            return JsonResponse({
                'success': False,
                'error': 'Unrealistic prediction – check input or scaling'
            }, status=400)
        
        # Prepare successful response
        return JsonResponse({
            'success': True,
            'predicted_price_lakhs': round(predicted_price_lakhs, 2),
            'predicted_price_crores': round(predicted_price_lakhs / 100, 2),
            'price_per_sqft': round(price_per_sqft, 0),
            'location_used': location_used,
            'location_mapped': location.lower() != location_used.lower(),
            'message': f'Estimated Price: ₹{predicted_price_lakhs:.2f} Lakhs',
            'formatted': {
                'estimated_price': f'Estimated Price: ₹{predicted_price_lakhs:.2f} Lakhs',
                'price_per_sqft': f'Price per sqft: ₹{round(price_per_sqft,0)} / sqft'
            }
        }, status=200)
        
    except json.JSONDecodeError:
        logger.error("Invalid JSON format received")
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON format'
        }, status=400)
    except Exception as e:
        logger.error(f"Error during prediction: {str(e)}")
        print(f"[ERROR] Prediction failed: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': f'An error occurred during prediction: {str(e)}'
        }, status=500)

# Load model artifacts when Django app starts
load_model_artifacts()

