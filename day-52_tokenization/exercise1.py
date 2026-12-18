from collections.abc import Callable

import pandas as pd

def word_tokenize(text:str) -> list[str]:
    return text.split()

def character_tokenize(text:str) -> list[str]:
    return list(text)
def build_vocabulary(
        documents: list[str],
        tokenizer: Callable[[str], list[str]],
        ) -> dict[str, int]:
    vocabulary = {}
    vocabulary["<PAD>"] = 0
    vocabulary["<UNK>"] = 1
    for document in documents:
        tokens = tokenizer(document)
        for token in tokens:
            if token not in vocabulary:
                vocabulary[token] = len(vocabulary)
    return vocabulary

def encode_text(text: str, vocabulary: dict[str, int], tokenizer: Callable[[str], list[str]]) -> list[int]:
    preprocessed_text = tokenizer(text)
    encoded_text = []
    for line in preprocessed_text:
        encoded_text.append(
            vocabulary.get(line, vocabulary["<UNK>"])
        )
    return encoded_text

documents = [
    "Investors are buying stocks.",
    "Investors are selling stocks.",
    "Investment requires patience.",
    "Investing involves risk.",
    "The market is rising.",
    "The market is falling.",
    "Successful investors manage risk.",
    "Long-term investments can grow.",
]

text = "Investors are buying stocks."

# Test  tokenizer functions

word_tokenized_text = word_tokenize(text)
print("word_tokenized_text:", word_tokenized_text)
print("token count:", len(word_tokenized_text))

character_tokenized_text = character_tokenize(text)
print("character_tokenized_text:", character_tokenized_text)
print("token count:", len(character_tokenized_text))

# Build both vocabularies

word_vocabulary = build_vocabulary(documents, word_tokenize)
word_vocabulary_length = len(word_vocabulary)
print("word vocabulary length:", word_vocabulary_length)

character_vocabulary = build_vocabulary(documents, character_tokenize)
character_vocabulary_length = len(character_vocabulary)
print("character vocabulary length:", character_vocabulary_length)

test_sentences = [
    "Investors are buying stocks.",
    "Investors are reinvesting.",
    "Investments involve risk.",
    "The market is unpredictable.",
]

for sentence in test_sentences:
    word_ids = encode_text(sentence, word_vocabulary, word_tokenize)
    character_ids = encode_text(sentence, character_vocabulary, character_tokenize)

    print(f"\nOriginal sentence: {sentence}")
    print("Word-level token IDs:", word_ids)
    print("Word token count:", len(word_ids))
    print("Unknown word token count:", word_ids.count(word_vocabulary["<UNK>"]))
    print("Character-level token IDs:", character_ids)
    print("Character token count:", len(character_ids))
    print("Unknown character token count:", character_ids.count(character_vocabulary["<UNK>"]))

word_total = sum(len(word_tokenize(doc)) for doc in documents)
character_total = sum(len(character_tokenize(doc)) for doc in documents)
word_lv_embedding_params = word_vocabulary_length * 128
character_lv_embedding_params = character_vocabulary_length * 128

comparison = pd.DataFrame({
    "Vocabulary size": [word_vocabulary_length, character_vocabulary_length],
    "Total tokens": [word_total, character_total],
    "Average tokens per document": [word_total / len(documents), character_total / len(documents)],
    "Embedding parameters": [word_lv_embedding_params, character_lv_embedding_params],
}, index=["Word vocabulary", "Character vocabulary"]).T
comparison.index.name = "Metric"
print(comparison.to_string(float_format="{:g}".format))




