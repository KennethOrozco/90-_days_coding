import string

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

test_sentences = [
    "The market is rising!",
    "Investors are buying stocks.",
    "The market is unpredictable.",
    "I do not expect the market to rise.",
]

print("\nEncoding/decoding test\n")
for sentence in test_sentences:
    print("Original text: ", sentence)
    test_encoded_text = encode_text(sentence, vocabulary)
    print("Encoded text: ", test_encoded_text)
    test_decoded_text = decode_tokens(test_encoded_text, vocabulary)
    print("Decoded text: ", test_decoded_text)
    print("\n\n")

examples = [
    "The MARKET is rising!",
    "the market is rising.",
    "The market is unpredictable.",
    "The market is collapsing.",
]

print("\nInformation loss experiment\n")
for sentence in examples:
    print("Original text: ", sentence)
    example_encoded_text = encode_text(sentence, vocabulary)
    print("Encoded text: ", example_encoded_text)
    example_decoded_text = decode_tokens(example_encoded_text, vocabulary)
    print("Decoded text: ", example_decoded_text)
    print("\n\n")