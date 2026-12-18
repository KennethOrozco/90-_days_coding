import string
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer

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
    print("Feature matrix:\n ", feature_matrix)
    print("matrix shape: ", feature_matrix.shape)
    print("Vocabulary size: ", len(vocabulary))
    print("Number of documents: ", len(documents))
    return feature_matrix

vocabulary = {
    "<PAD>": 0,
    "<UNK>": 1,
    "market": 2,
    "is": 3,
    "rising": 4,
}

print(text_to_bow("market market is rising", vocabulary))

print(text_to_bow("market is unpredictable", vocabulary))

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

og_vocabulary = build_vocabulary(documents)

my_matrix = documents_to_bow(documents, og_vocabulary)

order_documents = [
    "The dog chased the cat.",
    "The cat chased the dog.",
    "The dog chased the dog.",
]

order_vocabulary = build_vocabulary(order_documents)
sentence_matrix = []
for document in order_documents:
    matrix = text_to_bow(document, order_vocabulary)
    sentence_matrix.append(matrix)
sentence_matrix = np.array(sentence_matrix)
print("Sentence 1: ", sentence_matrix[0])
print("Sentence 2: ", sentence_matrix[1])
print("Identical representation: ", np.array_equal(sentence_matrix[0], sentence_matrix[1]))

print("Sentence 1: ", sentence_matrix[0])
print("Sentence 3: ", sentence_matrix[2])
print("Identical representation: ", np.array_equal(sentence_matrix[0], sentence_matrix[2]))

model = CountVectorizer(
    tokenizer=preprocess_text,
    token_pattern=None,
    lowercase=True,
)
X = model.fit_transform(documents)
print("Matrix shape = ", X.shape)
print(model.vocabulary_)
feature_names = model.get_feature_names_out()
print("feature_names: ", feature_names)
print("Dense matrix:\n", X.toarray())

# Match CountVectorizer's column order, leaving out <PAD> and <UNK>.
column_indices = [og_vocabulary[word] for word in feature_names]
aligned_matrix = my_matrix[:, column_indices]

print("\nCustom bag of words vs CountVectorizer")
print("Original shapes:", my_matrix.shape, "vs", X.shape)
print("Same vocabulary without special tokens:",
      set(og_vocabulary) - {"<PAD>", "<UNK>"} == set(feature_names))
print("Total word counts:", int(my_matrix.sum()), "vs", X.sum())
print("Same counts for every document:", np.array_equal(aligned_matrix, X.toarray()))



