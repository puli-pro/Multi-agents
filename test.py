import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
import pickle

# Load the data
data = pd.read_csv('flood_crisis.csv')
# Separate features and target
X = data.drop('CrisisLevel', axis=1)
y = data['CrisisLevel']

# Preprocessing
categorical_features = ['MonsoonIntensity', 'Deforestation']
numeric_features = ['ClimateChange', 'Urbanization', 'DamsQuality', 
                    'DrainageSystems', 'CoastalVulnerability', 
                    'Landslides', 'PopulationScore', 'WetlandLoss', 
                    'InfrastructureQuality']

# Preprocessing for categorical and numeric data
preprocessor = ColumnTransformer(
    transformers=[
        ('cat', OneHotEncoder(handle_unknown='ignore'), categorical_features),
        ('num', 'passthrough', numeric_features)
    ])

# Encode target variable
le = LabelEncoder()
y_encoded = le.fit_transform(y)

# Create a pipeline
rf_pipeline = Pipeline([
    ('preprocessor', preprocessor),
    ('classifier', RandomForestClassifier(n_estimators=100, random_state=42))
])

# Split the data
X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2, random_state=42)

# Train the model
rf_pipeline.fit(X_train, y_train)

# Evaluate the model
y_pred = rf_pipeline.predict(X_test)
print(classification_report(y_test, y_pred, target_names=le.classes_))

# Save the model and label encoder
with open('results/mymodel.pkl', 'wb') as model_file:
    pickle.dump({
        'model': rf_pipeline,
        'label_encoder': le
    }, model_file)

print("Model saved successfully!")