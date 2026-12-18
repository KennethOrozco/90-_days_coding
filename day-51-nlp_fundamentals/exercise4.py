import string
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from collections import Counter


def preprocess_text(text: str) -> list[str]:
    text = text.lower()
    text = text.translate(str.maketrans('', '', string.punctuation))
    return text.split()

documents = [
    # Positive
    "The company reported strong profits.",
    "Stock prices are rising rapidly.",
    "Investors expect strong growth.",
    "The company exceeded earnings expectations.",
    "Revenue increased significantly this quarter.",
    "The market showed strong performance.",
    "Investors are optimistic about the economy.",
    "The business announced record sales.",
    "Company profits continue to grow.",
    "Demand for products increased.",
    "The economy is showing signs of recovery.",
    "The company secured a profitable contract.",

    # Negative
    "The company reported significant losses.",
    "Stock prices are falling rapidly.",
    "Investors expect weak growth.",
    "The company missed earnings expectations.",
    "Revenue decreased significantly this quarter.",
    "The market showed poor performance.",
    "Investors are pessimistic about the economy.",
    "The business announced declining sales.",
    "Company profits continue to fall.",
    "Demand for products decreased.",
    "The economy is showing signs of recession.",
    "The company announced major layoffs.",

    # Neutral
    "The company announced its meeting date.",
    "The stock market opens on Monday.",
    "Investors attended the annual conference.",
    "The company published its quarterly report.",
    "The business updated its website.",
    "The market closed at four.",
    "The company appointed a new director.",
    "The financial report contains three sections.",
    "The company scheduled an investor meeting.",
    "The report was released this morning.",
    "The business operates in several countries.",
    "The company announced its office location.",
]

labels = (
    ["positive"] * 12
    + ["negative"] * 12
    + ["neutral"] * 12
)

X_train, X_test, y_train, y_test = train_test_split(
    documents,
    labels,
    test_size=0.25,
    random_state=42,
    stratify=labels,
)
print("Number of training examples: {}".format(len(X_train)))
print("Number of testing examples: {}".format(len(X_test)))
print("y_train distribution: ", Counter(y_train))
print("y_test distribution: ", Counter(y_test))

pipeline = Pipeline([
    ("count_vectorizer", CountVectorizer(
        tokenizer=preprocess_text,
        token_pattern=None,
    )),
    ("model", LogisticRegression(
        max_iter=1000,
        random_state=42)),
])

pipeline.fit(X_train, y_train)

train_predictions = pipeline.predict(X_train)
test_predictions = pipeline.predict(X_test)
train_accuracy = accuracy_score(y_train, train_predictions)
test_accuracy = accuracy_score(y_test, test_predictions)
classification_metrics = classification_report(y_test, test_predictions)
cm = confusion_matrix(y_test, test_predictions)

print("Train Accuracy: {}".format(train_accuracy))
print("Test Accuracy: {}".format(test_accuracy))
print("Classification Report:")
print(classification_metrics)
print("Confusion Matrix:")
print(cm)

# Build TF-IDF classifier

tfidf_pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(
        tokenizer=preprocess_text,
        token_pattern=None,
    )),
    ("model", LogisticRegression(
        max_iter=1000,
        random_state=42))
])

tfidf_pipeline.fit(X_train, y_train)

tfidf_train_predictions = tfidf_pipeline.predict(X_train)
tfidf_test_predictions = tfidf_pipeline.predict(X_test)
tfidf_train_accuracy = accuracy_score(y_train, tfidf_train_predictions)
tfidf_test_accuracy = accuracy_score(y_test, tfidf_test_predictions)
tfidf_classification_metrics = classification_report(y_test, tfidf_test_predictions)
tfidf_cm = confusion_matrix(y_test, tfidf_test_predictions)

print("Train Accuracy: {}".format(tfidf_train_accuracy))
print("Test Accuracy: {}".format(tfidf_test_accuracy))
print("Classification Report:")
print(tfidf_classification_metrics)
print("Confusion Matrix:")
print(tfidf_cm)

model_comparison = pd.DataFrame({
    "Model": ["Bag-of-words", "TF-IDF"],
    "Training Accuracy": [train_accuracy, tfidf_train_accuracy],
    "Test Accuracy": [test_accuracy, tfidf_test_accuracy],
}).set_index("Model")

print("\nModel comparison")
print(model_comparison.to_string(float_format="{:.2%}".format))

test_sentences = [
    "The company announced record profits.",
    "Investors are worried about falling revenue.",
    "The company released its annual report.",
    "The business expects strong sales growth.",
    "The company is not performing well.",
    "The company is not experiencing losses.",
]

for sentence in test_sentences:
    bow_predictions = pipeline.predict([sentence])
    tf_idf_predictions = tfidf_pipeline.predict([sentence])
    print("\nSentence: {}\n".format(sentence))

    bow_probabilities = pipeline.predict_proba([sentence])
    tf_idf_probabilities = tfidf_pipeline.predict_proba([sentence])
    print("Bag-of-words Model\n")
    print("Prediction: ", bow_predictions[0])
    print(f"Highest predicted class probability: {max(bow_probabilities[0])}")

    print("TF-IDF Model\n")
    print("Prediction: ", tf_idf_predictions[0])
    print(f"Highest predicted class probability: {max(tf_idf_probabilities[0])}")

