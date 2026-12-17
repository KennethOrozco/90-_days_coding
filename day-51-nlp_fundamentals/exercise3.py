import string
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
import  math

def preprocess_text(text: str) -> list[str]:
    text = text.lower()
    text = text.translate(str.maketrans('', '', string.punctuation))
    return text.split()

def build_vocabulary( documents: list[str] ) -> dict[str , int]:
    vocabulary = {}
    vocabulary["<PAD>"] = 0
    vocabulary["<UNK>"] = 1
    for document in documents:
        tokens = preprocess_text(document)
        for token in tokens:
            if token not in vocabulary:
                vocabulary[token] = len(vocabulary)
    return vocabulary

def encode_text(text: str, vocabulary: dict[str, int]) -> list[int]:
    preprocessed_text = preprocess_text(text)
    encoded_text = []
    for text in preprocessed_text:
        encoded_text.append(
            vocabulary.get(text, vocabulary["<UNK>"])
        )
    return encoded_text


def decode_tokens(token_ids: list[int], vocabulary: dict[str, int]) -> list[str]:
    # 1. Create the reverse mapping once before your loop
    id_to_word = {idx: word for word, idx in vocabulary.items()}

    # 2. Inside your decoding loop:
    decoded_tokens = []
    for token_id in token_ids:
        word = id_to_word.get(token_id, "<UNK>")
        decoded_tokens.append(word)

    return decoded_tokens

def text_to_bow( text: str, vocabulary: dict[str, int]) -> np.ndarray:
    encoded_text = encode_text(text, vocabulary)
    bag_of_words = np.zeros(len(vocabulary), dtype=int)
    for token_id in encoded_text:
        bag_of_words[token_id] += 1
    return bag_of_words

def documents_to_bow(documents: list[str], vocabulary: dict[str, int]) -> np.ndarray:
    feature_matrix = []
    for document in documents:
        matrix = text_to_bow(document, vocabulary)
        feature_matrix.append(matrix)
    feature_matrix = np.array(feature_matrix)
    return feature_matrix

def calculate_idf(bow_matrix: np.ndarray) -> np.ndarray:
    number_of_documents = len(bow_matrix)
    document_frequency = {}
    for document in bow_matrix:
        for index, token in enumerate(document):
            document_frequency[index] = document_frequency.get(index, 0) + (1 if token > 0 else 0)
    idf_values = []
    for df in document_frequency.values():
        idf = math.log((1 + number_of_documents) / (1 + df)) + 1
        idf_values.append(idf)
    return np.array(idf_values)

def calculate_tfidf(bow_matrix: np.ndarray, idf: np.ndarray) -> np.ndarray:
    tfidf_values = bow_matrix * idf
    return np.array(tfidf_values)

def cosine_similarity(vector_a: np.ndarray, vector_b: np.ndarray) -> float:
    if np.linalg.norm(vector_a) == 0 or np.linalg.norm(vector_b) == 0:
        return 0.0
    similarity = np.dot(vector_a, vector_b) / (np.linalg.norm(vector_a) * np.linalg.norm(vector_b))
    return similarity

def search_documents(
        query: str,
        documents: list[str],
        vocabulary: dict[str, int],
        tfidf_matrix: np.ndarray,
        idf: np.ndarray,
        top_k: int = 3
        ) -> list[tuple[str, float]]:
    query_matrix = text_to_bow(query, vocabulary)
    query_tfidf = calculate_tfidf(query_matrix, idf)
    cosine_similarity_values = []
    for document, matrix in zip(documents, tfidf_matrix):
        similarity = cosine_similarity(query_tfidf, matrix)
        cosine_similarity_values.append((document, similarity))
    sorted_similarity = sorted(cosine_similarity_values, key=lambda x:x[1], reverse=True)
    return sorted_similarity[:top_k]



documents = [
    "The market is rising!",
    "The market is falling.",
    "Investors are buying stocks.",
    "Investors are selling stocks.",
    "The economy is growing.",
    "The economy is slowing.",
    "I expect the market to rise.",
    "I do not expect the market to rise.",
]

vocabulary = build_vocabulary(documents)

feature_matrix = documents_to_bow(documents, vocabulary)

idf = calculate_idf(feature_matrix)

print("\nToken IDF weights\n")
for token, idf_weight in zip(vocabulary, idf):
    print(f"{token}: {idf_weight}")

tfidf_weights = calculate_tfidf(feature_matrix, idf)

print("\nOriginal Matrix\n")
print(feature_matrix)

print("\nTF-IDF Matrix\n")
print(tfidf_weights.round(3))

a = np.array([1, 2, 3])
b = np.array([2, 4, 6])
c = np.array([0, 0, 0])
d = np.array([1, 0, 0])
e = np.array([0, 1, 0])

print(cosine_similarity(a, a))
print(cosine_similarity(a, b))
print(cosine_similarity(a, c))
print(cosine_similarity(d, e))

queries = [
    "market rising",
    "investors selling stocks",
    "economy growing",
    "market falling",
]

for query in queries:
    search = search_documents(query, documents, vocabulary, tfidf_weights, idf)
    print("\nQuery: ", query)
    print("\n")
    for index, (key, value) in enumerate(search, start=1):
        print(f"\n{index}.{key} - Similarity: {value}\n")

vectorizer = TfidfVectorizer(tokenizer=preprocess_text,
                             token_pattern=None,
                             lowercase=False,
                             norm=None)

vectorized_matrix = vectorizer.fit_transform(documents).toarray()

feature_names = vectorizer.get_feature_names_out()

column_indices = [vocabulary[word] for word in feature_names]
aligned_matrix = tfidf_weights[:, column_indices]

print(np.allclose(aligned_matrix, vectorized_matrix))




