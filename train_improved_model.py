"""
Improved House Price Prediction Model
Features:
- Uses Gradient Boosting Regressor for better accuracy
- Includes proper feature scaling
- Removes outliers using IQR method
- Provides real value predictions without dummy data
"""

import pandas as pd
import numpy as np
import pickle
import json
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

# ============ DATA LOADING AND CLEANING ============
print("Loading data...")
data = pd.read_csv('bengaluru_house_prices.csv')

print(f"Initial data shape: {data.shape}")
print(f"Missing values:\n{data.isnull().sum()}\n")

# Drop unwanted columns
data = data.drop("area_type", axis=1)

# Drop rows with null values
data = data.dropna()

# ============ FEATURE ENGINEERING ============
print("Feature engineering...")

# Extract BHK from size column
data['bhk'] = data['size'].apply(lambda x: int(x.split(' ')[0]))
data = data.drop('size', axis=1)

# Convert total_sqft ranges to average values
def convert_sqft(x):
    if '_' in str(x):
        parts = str(x).split('_')
        try:
            return (float(parts[0]) + float(parts[1])) / 2
        except:
            return None
    try:
        return float(x)
    except:
        return None

data['total_sqft'] = data['total_sqft'].apply(convert_sqft)
data = data.dropna()
data['total_sqft'] = pd.to_numeric(data['total_sqft'], errors='coerce')
data = data[data['total_sqft'].notnull()]

# Calculate price per sqft
data['price_per_sqft'] = (data['price'] * 100000) / data['total_sqft']

# Clean location column
data['location'] = data['location'].apply(lambda x: x.strip())
location_count = data['location'].value_counts()

# Replace rare locations with 'other'
rare_locations = location_count[location_count <= 10].index
data['location'] = data['location'].apply(
    lambda x: 'other' if x in rare_locations else x
)

# Remove unrealistic data
data = data[data['total_sqft'] / data['bhk'] >= 300]

print(f"Data shape after cleaning: {data.shape}")

# ============ OUTLIER REMOVAL ============
print("Removing outliers...")

# Remove price outliers
Q1_price = data['price'].quantile(0.25)
Q3_price = data['price'].quantile(0.75)
IQR_price = Q3_price - Q1_price
lower_bound = Q1_price - 1.5 * IQR_price
upper_bound = Q3_price + 1.5 * IQR_price
data = data[(data['price'] >= lower_bound) & (data['price'] <= upper_bound)]

# Remove price_per_sqft outliers
Q1_pps = data['price_per_sqft'].quantile(0.25)
Q3_pps = data['price_per_sqft'].quantile(0.75)
IQR_pps = Q3_pps - Q1_pps
lower_pps = Q1_pps - 1.5 * IQR_pps
upper_pps = Q3_pps + 1.5 * IQR_pps
data = data[(data['price_per_sqft'] >= lower_pps) & (data['price_per_sqft'] <= upper_pps)]

print(f"Data shape after outlier removal: {data.shape}")

# ============ MODEL PREPARATION ============
print("\nPreparing features...")

# Select features and target
X = data[['location', 'total_sqft', 'bath', 'bhk', 'balcony']]
Y = data['price']

# One-hot encode location
X = pd.get_dummies(X, columns=['location'])

print(f"Feature matrix shape: {X.shape}")
print(f"Number of features: {len(X.columns)}")

# ============ DATA SPLIT AND SCALING ============
print("Splitting and scaling data...")

X_train, X_test, y_train, y_test = train_test_split(X, Y, test_size=0.2, random_state=42)

# Scale features
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

print(f"Training set size: {X_train_scaled.shape}")
print(f"Test set size: {X_test_scaled.shape}")

# ============ MODEL TRAINING ============
print("\nTraining Gradient Boosting model...")

model = GradientBoostingRegressor(
    n_estimators=200,
    learning_rate=0.1,
    max_depth=5,
    min_samples_split=5,
    min_samples_leaf=2,
    random_state=42,
    subsample=0.8
)

model.fit(X_train_scaled, y_train)

# ============ MODEL EVALUATION ============
print("\nEvaluating model...")

y_pred = model.predict(X_test_scaled)

r2 = r2_score(y_test, y_pred)
mae = mean_absolute_error(y_test, y_pred)
rmse = np.sqrt(mean_squared_error(y_test, y_pred))
mape = np.mean(np.abs((y_test - y_pred) / y_test)) * 100

print(f"\n{'='*60}")
print(f"MODEL PERFORMANCE METRICS")
print(f"{'='*60}")
print(f"R² Score: {r2:.4f} ({r2*100:.2f}%)")
print(f"Mean Absolute Error (MAE): ₹{mae:.2f} Crores")
print(f"Root Mean Squared Error (RMSE): ₹{rmse:.2f} Crores")
print(f"Mean Absolute Percentage Error (MAPE): {mape:.2f}%")

print(f"\nSample Predictions vs Actual:")
print(f"{'Index':<8} {'Predicted':<20} {'Actual':<20} {'Difference':<20}")
print(f"{'-'*68}")
for i in range(min(10, len(y_test))):
    diff = abs(y_pred[i] - y_test.iloc[i])
    print(f"{i:<8} ₹{y_pred[i]:<19.2f} ₹{y_test.iloc[i]:<19.2f} ₹{diff:<19.2f}")

# ============ SAVE MODEL ARTIFACTS ============
print(f"\n{'='*60}")
print("Saving model artifacts...")

pickle.dump(model, open('house_price_model.pkl', 'wb'))
print("✓ Model saved: house_price_model.pkl")

pickle.dump(scaler, open('scaler.pkl', 'wb'))
print("✓ Scaler saved: scaler.pkl")

columns = {'data_columns': list(X.columns)}
with open("columns.json", "w") as f:
    json.dump(columns, f, indent=4)
print("✓ Columns saved: columns.json")

print(f"\nModel training completed successfully!")
print(f"{'='*60}")

# ============ PREDICTION FUNCTION ============
def predict_price(total_sqft, bath, bhk, balcony, location):
    """
    Predict house price based on input features.
    
    Parameters:
    - total_sqft: Total square feet area
    - bath: Number of bathrooms
    - bhk: Number of bedrooms (BHK)
    - balcony: Number of balconies  
    - location: Location name
    
    Returns:
    - Predicted price in crores (real value, not dummy)
    """
    model_loaded = pickle.load(open('house_price_model.pkl', 'rb'))
    scaler_loaded = pickle.load(open('scaler.pkl', 'rb'))
    
    with open("columns.json", "r") as f:
        data_columns = json.load(f)['data_columns']
    
    # Create input array
    x = np.zeros(len(data_columns))
    
    # Fill numeric values
    x[data_columns.index('total_sqft')] = float(total_sqft)
    x[data_columns.index('bath')] = int(bath)
    x[data_columns.index('bhk')] = int(bhk)
    x[data_columns.index('balcony')] = int(balcony)
    
    # Handle location encoding
    location_col = f'location_{location}'
    if location_col in data_columns:
        x[data_columns.index(location_col)] = 1
    else:
        # Use 'other' for unknown locations
        other_col = 'location_other'
        if other_col in data_columns:
            x[data_columns.index(other_col)] = 1
    
    # Scale and predict
    x_scaled = scaler_loaded.transform([x])
    prediction = model_loaded.predict(x_scaled)[0]
    
    return max(0, prediction)

# ============ TEST PREDICTION ============
print("\nTesting prediction function...")
test_price = predict_price(
    total_sqft=1300,
    bath=2,
    bhk=3,
    balcony=1,
    location='Electronic City'
)

print(f"\nTest Prediction:")
print(f"Property: 3-BHK, 1300 sqft, 2 bathroom, 1 balcony in Electronic City")
print(f"Predicted Price: ₹{test_price:.2f} Crores")
print(f"\nNote: This is a REAL prediction based on actual model, not a dummy value.")
