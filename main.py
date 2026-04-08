import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.metrics import confusion_matrix, classification_report
from sklearn.ensemble import GradientBoostingClassifier, AdaBoostClassifier, HistGradientBoostingClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier
import pickle
import os
import warnings
warnings.filterwarnings('ignore')

# Create a results directory if it doesn't exist
if not os.path.exists('results'):
    os.makedirs('results')

# Load the data
df = pd.read_csv("flood_crisis.csv")

# Display basic information
print("Dataset Shape:", df.shape)
print("\nClass Distribution:")
print(df['CrisisLevel'].value_counts())
print("\nDataset Sample:")
print(df.head())

# Separate features and target
X = df.drop('CrisisLevel', axis=1)
y = df['CrisisLevel']

# Identify categorical columns
cat_cols = X.select_dtypes(include=['object']).columns.tolist()
num_cols = X.select_dtypes(exclude=['object']).columns.tolist()

# One-hot encode categorical columns
encoder = OneHotEncoder(drop='first', sparse_output=False)
encoded_cats = encoder.fit_transform(X[cat_cols])

# Get column names for encoded features
encoded_feature_names = []
for i, col in enumerate(cat_cols):
    categories = encoder.categories_[i][1:]  # Skip the first category (dropped)
    for cat in categories:
        encoded_feature_names.append(f'{col}_{cat}')

# Create a DataFrame with encoded features
encoded_df = pd.DataFrame(encoded_cats, columns=encoded_feature_names)

# Combine with numerical columns
X_processed = pd.concat([encoded_df.reset_index(drop=True), X[num_cols].reset_index(drop=True)], axis=1)

print("\nProcessed Features:")
print(X_processed.head())

# Split data into training and testing sets
X_train, X_test, y_train, y_test = train_test_split(X_processed, y, test_size=0.25, random_state=42, stratify=y)

# Initialize all boosting algorithms
models = {
    'GradientBoosting': GradientBoostingClassifier(random_state=42),
    'AdaBoost': AdaBoostClassifier(random_state=42),
    'HistGradientBoosting': HistGradientBoostingClassifier(random_state=42),
    'LightGBM': LGBMClassifier(random_state=42),
    'CatBoost': CatBoostClassifier(random_state=42, verbose=0)
}

# Function to evaluate and store results
def evaluate_model(model, X_train, X_test, y_train, y_test):
    # Train the model
    model.fit(X_train, y_train)
    
    # Predictions
    y_pred = model.predict(X_test)
    
    # Calculate metrics
    accuracy = accuracy_score(y_test, y_pred)
    precision_macro = precision_score(y_test, y_pred, average='macro')
    recall_macro = recall_score(y_test, y_pred, average='macro')
    f1_macro = f1_score(y_test, y_pred, average='macro')
    
    # Per-class metrics for individual graphing
    precision_per_class = precision_score(y_test, y_pred, average=None)
    recall_per_class = recall_score(y_test, y_pred, average=None)
    f1_per_class = f1_score(y_test, y_pred, average=None)
    
    # Create confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    
    # Get classification report
    report = classification_report(y_test, y_pred, output_dict=True)
    
    return {
        'accuracy': accuracy,
        'precision_macro': precision_macro,
        'recall_macro': recall_macro,
        'f1_macro': f1_macro,
        'precision_per_class': precision_per_class,
        'recall_per_class': recall_per_class,
        'f1_per_class': f1_per_class,
        'confusion_matrix': cm,
        'classification_report': report,
        'y_pred': y_pred
    }

# Train and evaluate all models
results = {}
for name, model in models.items():
    print(f"\nEvaluating {name}...")
    results[name] = evaluate_model(model, X_train, X_test, y_train, y_test)
    
    # Save the model in the results folder
    with open(f'results/{name}_model.pkl', 'wb') as f:
        pickle.dump(model, f)
    print(f"{name} model saved as results/{name}_model.pkl")

# Create a comparison dataframe for the main metrics
metrics_df = pd.DataFrame({
    'Model': list(results.keys()),
    'Accuracy': [results[model]['accuracy'] for model in results],
    'Precision (Macro)': [results[model]['precision_macro'] for model in results],
    'Recall (Macro)': [results[model]['recall_macro'] for model in results],
    'F1 Score (Macro)': [results[model]['f1_macro'] for model in results]
})

print("\n--- MODEL COMPARISON ---")
print(metrics_df.sort_values('Accuracy', ascending=False))

# Function to plot individual confusion matrices for each model
def plot_individual_confusion_matrices(results, y_test):
    # Define class labels
    class_labels = sorted(y_test.unique())
    
    for name, result in results.items():
        plt.figure(figsize=(8, 6))
        cm = result['confusion_matrix']
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                   xticklabels=class_labels, yticklabels=class_labels)
        plt.title(f'{name} Confusion Matrix')
        plt.ylabel('True Label')
        plt.xlabel('Predicted Label')
        plt.tight_layout()
        plt.savefig(f'results/{name}_confusion_matrix.png')
        plt.close()
    
    print("Individual confusion matrices saved in results folder")

# Function to also plot all confusion matrices in one figure
def plot_all_confusion_matrices(results, y_test):
    fig, axes = plt.subplots(2, 3, figsize=(18, 12))
    axes = axes.flatten()
    
    # Define class labels
    class_labels = sorted(y_test.unique())
    
    for i, (name, result) in enumerate(results.items()):
        if i >= len(axes):
            break
            
        cm = result['confusion_matrix']
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=axes[i],
                    xticklabels=class_labels, yticklabels=class_labels)
        axes[i].set_title(f'{name} Confusion Matrix')
        axes[i].set_ylabel('True Label')
        axes[i].set_xlabel('Predicted Label')
    
    # Remove any unused subplots
    for j in range(i+1, len(axes)):
        fig.delaxes(axes[j])
        
    plt.tight_layout()
    plt.savefig('results/all_confusion_matrices.png')
    print("Combined confusion matrices saved as 'results/all_confusion_matrices.png'")

# Plot individual and combined confusion matrices
plot_individual_confusion_matrices(results, y_test)
plot_all_confusion_matrices(results, y_test)

# Function to plot individual metrics for all models
def plot_metrics_comparison(metrics_df):
    # 1. Accuracy comparison
    plt.figure(figsize=(12, 6))
    ax = sns.barplot(x='Model', y='Accuracy', data=metrics_df.sort_values('Accuracy', ascending=False))
    plt.title('Accuracy Comparison Across Models')
    plt.xticks(rotation=45)
    plt.ylim(0, 1.0)
    for i, v in enumerate(metrics_df.sort_values('Accuracy', ascending=False)['Accuracy']):
        ax.text(i, v + 0.01, f"{v:.4f}", ha='center')
    plt.tight_layout()
    plt.savefig('results/accuracy_comparison.png')
    plt.close()
    
    # 2. Precision comparison
    plt.figure(figsize=(12, 6))
    ax = sns.barplot(x='Model', y='Precision (Macro)', data=metrics_df.sort_values('Precision (Macro)', ascending=False))
    plt.title('Precision Comparison Across Models')
    plt.xticks(rotation=45)
    plt.ylim(0, 1.0)
    for i, v in enumerate(metrics_df.sort_values('Precision (Macro)', ascending=False)['Precision (Macro)']):
        ax.text(i, v + 0.01, f"{v:.4f}", ha='center')
    plt.tight_layout()
    plt.savefig('results/precision_comparison.png')
    plt.close()
    
    # 3. Recall comparison
    plt.figure(figsize=(12, 6))
    ax = sns.barplot(x='Model', y='Recall (Macro)', data=metrics_df.sort_values('Recall (Macro)', ascending=False))
    plt.title('Recall Comparison Across Models')
    plt.xticks(rotation=45)
    plt.ylim(0, 1.0)
    for i, v in enumerate(metrics_df.sort_values('Recall (Macro)', ascending=False)['Recall (Macro)']):
        ax.text(i, v + 0.01, f"{v:.4f}", ha='center')
    plt.tight_layout()
    plt.savefig('results/recall_comparison.png')
    plt.close()
    
    # 4. F1 Score comparison
    plt.figure(figsize=(12, 6))
    ax = sns.barplot(x='Model', y='F1 Score (Macro)', data=metrics_df.sort_values('F1 Score (Macro)', ascending=False))
    plt.title('F1 Score Comparison Across Models')
    plt.xticks(rotation=45)
    plt.ylim(0, 1.0)
    for i, v in enumerate(metrics_df.sort_values('F1 Score (Macro)', ascending=False)['F1 Score (Macro)']):
        ax.text(i, v + 0.01, f"{v:.4f}", ha='center')
    plt.tight_layout()
    plt.savefig('results/f1_score_comparison.png')
    plt.close()
    
    # 5. All metrics together
    metrics_long = pd.melt(metrics_df, id_vars=['Model'], 
                          value_vars=['Accuracy', 'Precision (Macro)', 'Recall (Macro)', 'F1 Score (Macro)'],
                          var_name='Metric', value_name='Value')
    
    plt.figure(figsize=(14, 8))
    sns.barplot(x='Model', y='Value', hue='Metric', data=metrics_long)
    plt.title('All Metrics Comparison Across Models')
    plt.xticks(rotation=45)
    plt.ylim(0, 1.0)
    plt.tight_layout()
    plt.savefig('results/all_metrics_comparison.png')
    plt.close()
    
    print("Metrics comparison graphs saved in results folder")

# Function to plot per-class metrics for each model
def plot_per_class_metrics(results, y_test):
    class_labels = sorted(y_test.unique())
    
    for name, result in results.items():
        # Create a DataFrame for this model's class-wise metrics
        class_metrics = pd.DataFrame({
            'Class': class_labels,
            'Precision': result['precision_per_class'],
            'Recall': result['recall_per_class'],
            'F1 Score': result['f1_per_class']
        })
        
        # Melt for easier plotting
        class_metrics_long = pd.melt(class_metrics, id_vars=['Class'],
                                    value_vars=['Precision', 'Recall', 'F1 Score'],
                                    var_name='Metric', value_name='Value')
        
        # Plot
        plt.figure(figsize=(12, 6))
        sns.barplot(x='Class', y='Value', hue='Metric', data=class_metrics_long)
        plt.title(f'{name} - Per-Class Performance Metrics')
        plt.ylim(0, 1.0)
        plt.tight_layout()
        plt.savefig(f'results/{name}_per_class_metrics.png')
        plt.close()
    
    print("Per-class metrics graphs saved in results folder")

# Feature importance comparison (for supported models)
def plot_feature_importance(models, X_processed):
    features = X_processed.columns
    
    # Initialize a DataFrame to store feature importances for each model
    importance_df = pd.DataFrame({'Feature': features})
    
    for name, model in models.items():
        try:
            # Extract feature importance (different methods for different models)
            if name == 'HistGradientBoosting':
                # Check if permutation_importance should be used instead
                # Some models in scikit-learn use feature_importances_ property
                if hasattr(model, 'feature_importances_'):
                    importance = model.feature_importances_
                else:
                    continue
            elif name == 'LightGBM':
                importance = model.feature_importances_
            elif name == 'CatBoost':
                importance = model.feature_importances_
            elif name == 'GradientBoosting':
                importance = model.feature_importances_
            elif name == 'AdaBoost':
                importance = model.feature_importances_
            else:
                continue
                
            # Add to DataFrame
            importance_df[name] = importance
            
            # Individual feature importance plot for each model
            plt.figure(figsize=(12, 8))
            feature_importance = pd.DataFrame({
                'Feature': features,
                'Importance': importance
            }).sort_values('Importance', ascending=False)
            
            sns.barplot(x='Importance', y='Feature', data=feature_importance.head(20))  # Top 20 features
            plt.title(f'{name} - Feature Importance')
            plt.tight_layout()
            plt.savefig(f'results/{name}_feature_importance.png')
            plt.close()
            
        except Exception as e:
            print(f"Could not extract feature importance for {name}: {str(e)}")
    
    # Melt the DataFrame for easier plotting
    melted_df = pd.melt(importance_df, id_vars=['Feature'], 
                         var_name='Model', value_name='Importance')
    
    # Plot feature importances (combined)
    plt.figure(figsize=(14, 10))
    sns.barplot(x='Feature', y='Importance', hue='Model', data=melted_df)
    plt.xticks(rotation=90)
    plt.title('Feature Importance Comparison Across Models')
    plt.tight_layout()
    plt.savefig('results/feature_importance_comparison.png')
    print("Feature importance comparisons saved in results folder")

# Generate ROC curves for each model (if applicable)
def plot_roc_curves(models, X_test, y_test):
    try:
        from sklearn.metrics import roc_curve, auc
        from sklearn.preprocessing import label_binarize
        import itertools
        
        # Check if multiclass or binary
        classes = sorted(np.unique(y_test))
        n_classes = len(classes)
        
        # Binarize the labels for multiclass ROC
        y_test_bin = label_binarize(y_test, classes=classes)
        
        plt.figure(figsize=(10, 8))
        
        for name, model in models.items():
            # For models that support predict_proba
            try:
                # Get probability predictions
                if hasattr(model, 'predict_proba'):
                    y_score = model.predict_proba(X_test)
                    
                    # If binary classification
                    if n_classes == 2:
                        fpr, tpr, _ = roc_curve(y_test, y_score[:, 1])
                        roc_auc = auc(fpr, tpr)
                        plt.plot(fpr, tpr, lw=2, label=f'{name} (AUC = {roc_auc:.3f})')
                    
                    # If multiclass classification
                    else:
                        # Compute ROC curve and ROC area for each class
                        fpr = dict()
                        tpr = dict()
                        roc_auc = dict()
                        
                        for i in range(n_classes):
                            fpr[i], tpr[i], _ = roc_curve(y_test_bin[:, i], y_score[:, i])
                            roc_auc[i] = auc(fpr[i], tpr[i])
                        
                        # Compute micro-average ROC curve and ROC area
                        fpr["micro"], tpr["micro"], _ = roc_curve(y_test_bin.ravel(), y_score.ravel())
                        roc_auc["micro"] = auc(fpr["micro"], tpr["micro"])
                        
                        plt.plot(fpr["micro"], tpr["micro"], lw=2, 
                                label=f'{name} (AUC = {roc_auc["micro"]:.3f})')
            except Exception as e:
                print(f"Could not generate ROC curve for {name}: {str(e)}")
        
        # Plot diagonal line for reference
        plt.plot([0, 1], [0, 1], 'k--', lw=2)
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title('Receiver Operating Characteristic (ROC) Curves')
        plt.legend(loc="lower right")
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.tight_layout()
        plt.savefig('results/roc_curves.png')
        plt.close()
        print("ROC curves saved as 'results/roc_curves.png'")
    except Exception as e:
        print(f"Could not generate ROC curves: {str(e)}")

# Plot all metrics
plot_metrics_comparison(metrics_df)

# Plot per-class metrics for each model
plot_per_class_metrics(results, y_test)

# Plot feature importance for applicable models
plot_feature_importance(models, X_processed)

# Plot ROC curves
plot_roc_curves(models, X_test, y_test)

# Create a detailed report for each model
def generate_detailed_report(results):
    with open('results/model_evaluation_report.txt', 'w') as f:
        f.write("FLOOD CRISIS PREDICTION MODEL EVALUATION\n")
        f.write("======================================\n\n")
        
        f.write("OVERALL METRICS COMPARISON\n")
        f.write("--------------------------\n")
        f.write(metrics_df.sort_values('Accuracy', ascending=False).to_string(index=False))
        f.write("\n\n")
        
        for name, result in results.items():
            f.write(f"MODEL: {name}\n")
            f.write("-" * (len(name) + 7) + "\n")
            
            f.write(f"Accuracy: {result['accuracy']:.4f}\n")
            f.write(f"Precision (Macro): {result['precision_macro']:.4f}\n")
            f.write(f"Recall (Macro): {result['recall_macro']:.4f}\n")
            f.write(f"F1 Score (Macro): {result['f1_macro']:.4f}\n\n")
            
            f.write("Classification Report:\n")
            report = result['classification_report']
            for label in sorted(report.keys()):
                if label in ['accuracy', 'macro avg', 'weighted avg']:
                    continue
                    
                f.write(f"  Class '{label}':\n")
                f.write(f"    Precision: {report[label]['precision']:.4f}\n")
                f.write(f"    Recall: {report[label]['recall']:.4f}\n")
                f.write(f"    F1-Score: {report[label]['f1-score']:.4f}\n")
                f.write(f"    Support: {report[label]['support']}\n\n")
            
            f.write(f"  Macro Average:\n")
            f.write(f"    Precision: {report['macro avg']['precision']:.4f}\n")
            f.write(f"    Recall: {report['macro avg']['recall']:.4f}\n")
            f.write(f"    F1-Score: {report['macro avg']['f1-score']:.4f}\n\n")
            
            f.write("\n" + "=" * 50 + "\n\n")
            
    print("Detailed evaluation report saved as 'results/model_evaluation_report.txt'")

# Generate a detailed report
generate_detailed_report(results)

# 5-fold cross-validation for all models
def perform_cross_validation(models, X, y):
    cv_results = {}
    
    print("\n--- 5-FOLD CROSS-VALIDATION RESULTS ---")
    for name, model in models.items():
        scores = cross_val_score(model, X, y, cv=5, scoring='accuracy')
        cv_results[name] = {
            'mean_accuracy': scores.mean(),
            'std_accuracy': scores.std(),
            'all_scores': scores
        }
        print(f"{name}: Mean Accuracy = {scores.mean():.4f} (+/- {scores.std():.4f})")
        
    return cv_results

# Perform cross-validation
cv_results = perform_cross_validation(models, X_processed, y)

# Save cross-validation results
cv_df = pd.DataFrame({
    'Model': list(cv_results.keys()),
    'Mean CV Accuracy': [cv_results[model]['mean_accuracy'] for model in cv_results],
    'Std CV Accuracy': [cv_results[model]['std_accuracy'] for model in cv_results]
})

# Plot cross-validation results
plt.figure(figsize=(12, 6))
ax = sns.barplot(x='Model', y='Mean CV Accuracy', data=cv_df.sort_values('Mean CV Accuracy', ascending=False))
plt.errorbar(x=range(len(cv_df)), 
             y=cv_df.sort_values('Mean CV Accuracy', ascending=False)['Mean CV Accuracy'],
             yerr=cv_df.sort_values('Mean CV Accuracy', ascending=False)['Std CV Accuracy'],
             fmt='none', color='black', capsize=5)
plt.title('5-Fold Cross-Validation Results')
plt.xticks(rotation=45)
plt.ylim(0, 1.0)
for i, v in enumerate(cv_df.sort_values('Mean CV Accuracy', ascending=False)['Mean CV Accuracy']):
    ax.text(i, v + 0.01, f"{v:.4f}", ha='center')
plt.tight_layout()
plt.savefig('results/cross_validation_results.png')
plt.close()

print("\nCross-Validation Summary:")
print(cv_df.sort_values('Mean CV Accuracy', ascending=False))
cv_df.sort_values('Mean CV Accuracy', ascending=False).to_csv('results/cross_validation_results.csv', index=False)

# Final summary
best_model = metrics_df.sort_values('Accuracy', ascending=False).iloc[0]['Model']
best_accuracy = metrics_df.sort_values('Accuracy', ascending=False).iloc[0]['Accuracy']

print("\n===== SUMMARY =====")
print(f"Best performing model: {best_model}")
print(f"Best accuracy score: {best_accuracy:.4f}")
print(f"All models and evaluation results saved in the 'results' folder")

# Save a combined metrics summary
combined_metrics = metrics_df.merge(cv_df, on='Model')
combined_metrics.sort_values('Accuracy', ascending=False).to_csv('results/combined_metrics_summary.csv', index=False)
print("Combined metrics summary saved as 'results/combined_metrics_summary.csv'")