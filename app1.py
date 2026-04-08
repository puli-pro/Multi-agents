from flask import Flask, render_template, request
import pandas as pd
import pickle
import os
import numpy as np

app = Flask(__name__)



# Load the trained model
model_path = 'results/random_forest_model.pkl'
if os.path.exists(model_path):
    with open(model_path, 'rb') as file:
        model_data = pickle.load(file)
        model = model_data['model']
        label_encoder = model_data['label_encoder']
else:
    print("Model file not found!")
    model = None
    label_encoder = None

@app.route('/')
def landing():
    return render_template('index.html')

@app.route("/ress")
def res():
    return render_template('res.html')

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if request.method == 'POST':
        try:
            # Predefined categories to ensure all columns exist
            monsoon_categories = ['Low', 'Low-Medium', 'Medium', 'Medium-High', 'High']
            deforestation_categories = ['Low', 'Low-Medium', 'Medium', 'Medium-High', 'High']

            # Get form data
            monsoon_intensity = request.form.get('monsoonIntensity', 'Medium')
            deforestation = request.form.get('deforestation', 'Medium')
            
            # Create a dictionary with input data
            input_data = {
                # Include original categorical columns
                'MonsoonIntensity': monsoon_intensity,
                'Deforestation': deforestation,
                
                # Numeric features
                'ClimateChange': float(request.form.get('climateChange', 0.0)),
                'Urbanization': int(request.form.get('urbanization', 0)),
                'DamsQuality': int(request.form.get('damsQuality', 0)),
                'DrainageSystems': int(request.form.get('drainageSystems', 0)),
                'CoastalVulnerability': int(request.form.get('coastalVulnerability', 0)),
                'Landslides': int(request.form.get('landslides', 0)),
                'PopulationScore': int(request.form.get('populationScore', 0)),
                'WetlandLoss': int(request.form.get('wetlandLoss', 0)),
                'InfrastructureQuality': float(request.form.get('infrastructureQuality', 0.0))
            }

            # Convert to DataFrame
            input_df = pd.DataFrame([input_data])

            # Make prediction
            if model is not None and label_encoder is not None:
                prediction = model.predict(input_df)[0]
                print(prediction)
                prediction_label = label_encoder.inverse_transform([prediction])[0]
                return render_template('result.html', prediction=prediction_label,pred=prediction)
            else:
                return "Model not loaded correctly."

        except Exception as e:
            # Print full error for debugging
            import traceback
            print(traceback.format_exc())
            return f"Prediction error: {str(e)}"
    
    return render_template('predict.html')

if __name__ == '__main__':
    app.run(debug=True)