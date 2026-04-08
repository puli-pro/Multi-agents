import pandas as pd
import numpy as np
import pickle
import random

# Load the saved model
def load_model(model_path='results/mymodel.pkl'):
    with open(model_path, 'rb') as file:
        model_data = pickle.load(file)
    return model_data['model'], model_data['label_encoder']

# Load the data
data = pd.read_csv('flood_crisis.csv')

# Load the saved model and label encoder
rf_pipeline, label_encoder = load_model()

# Separate features and target
X = data.drop('CrisisLevel', axis=1)
y = data['CrisisLevel']

# Randomly select 40 samples
random_indices = random.sample(range(len(X)), 400)
X_sample = X.iloc[random_indices]
y_sample = y.iloc[random_indices]

# Make predictions
predictions = rf_pipeline.predict(X_sample)
predicted_labels = label_encoder.inverse_transform(predictions)
true_labels = y_sample.values

# Create results DataFrame
results_df = pd.DataFrame({
    'True_Label': true_labels,
    'Predicted_Label': predicted_labels
})

# Add original features to results
results_df = pd.concat([X_sample.reset_index(drop=True), results_df], axis=1)

# Calculate accuracy
accuracy = np.mean(predictions == label_encoder.transform(y_sample))

# Print results
print("Prediction Results:")
print(results_df)
print(f"\nAccuracy: {accuracy:.2%}")

# Identify misclassified instances
misclassified = results_df[results_df['True_Label'] != results_df['Predicted_Label']]
print("\nMisclassified Instances:")
print(misclassified)

# Save full results to CSV
results_df.to_csv('random_predictions_results.csv', index=False)
print("\nFull results saved to random_predictions_results.csv")

# Detailed analysis of misclassifications
print("\nMisclassification Breakdown:")
misclass_counts = misclassified['True_Label'].value_counts()
total_true_counts = y_sample.value_counts()

print("\nMisclassification Rates by True Label:")
for label in total_true_counts.index:
    label_total = total_true_counts[label]
    label_misclass = misclass_counts.get(label, 0)
    misclass_rate = label_misclass / label_total
    print(f"{label}: {label_misclass}/{label_total} misclassified ({misclass_rate:.2%})")