import pandas as pd

def initialize_corpus(words: list[str]) -> list[list[str]]:
    corpus = []
    for word in words:
        corpus.append(list(word))
    return corpus

def count_pairs(
        corpus: list[list[str]]
) -> dict[tuple[str, str], int]:
    pairs = {}
    for tokens in corpus:
        for char1, char2 in zip(tokens, tokens[1:]):
            pairs[(char1, char2)] = pairs.get((char1, char2), 0) + 1
    return pairs

def merge_pair(
        tokens: list[str],
        pair: tuple[str, str]
) -> list[str]:
    result = []
    i = 0
    while i  < len(tokens):
        if i + 1 < len(tokens) and (tokens[i], tokens[i + 1]) == pair:
            result.append(tokens[i] + tokens[i+1])
            i += 2
        else:
            result.append(tokens[i])
            i += 1

    return result

def train_bpe(
        words: list[str],
        num_merges: int
) -> tuple[
    dict[str, int],
    list[tuple[str, str]],
]:
    corpus = initialize_corpus(words)
    vocabulary = {}
    vocabulary["<PAD>"] = 0
    vocabulary["<UNK>"] = 1
    for tokens in corpus:
        for token in tokens:
            if token not in vocabulary:
                vocabulary[token] = len(vocabulary)
    print("Initial vocabulary size:", len(vocabulary))
    pairs_values = []
    for i in range(num_merges):
        count_of_pairs = count_pairs(corpus)
        if not count_of_pairs:
            break
        max_pair = max(count_of_pairs, key=count_of_pairs.get)
        pairs_values.append(max_pair)
        corpus = [merge_pair(tokens, max_pair) for tokens in corpus]
        merged_token = max_pair[0] + max_pair[1]
        if merged_token not in vocabulary:
            vocabulary[merged_token] = len(vocabulary)
            print(f"Merge {i+1}: {max_pair} -> {merged_token}")
    print("Final vocabulary size:", len(vocabulary))
    return vocabulary, pairs_values

def bpe_tokenize(
    text: str,
    merges: list[tuple[str, str]],
) -> list[str]:
    words = initialize_corpus(text.split())

    for merge in merges:
        words = [merge_pair(word, merge) for word in words]

    token_values = []

    for word in words:
        token_values.extend(word)

    return token_values

def bpe_encode(
    text: str,
    vocabulary: dict[str, int],
    merges: list[tuple[str, str]],
) -> list[int]:
    preprocessed_tokens = bpe_tokenize(text, merges)
    encoded_tokens = []
    for line in preprocessed_tokens:
        encoded_tokens.append(vocabulary.get(line, vocabulary["<UNK>"]))
    return encoded_tokens




words = [
    "low",
    "low",
    "lower",
    "lowest",
    "new",
    "newer",
    "newest",
    "wide",
    "wider",
    "widest",
]


# Test function

corpus = [
    ["a", "b", "a", "b"],
    ["a", "b"]
]
pairs = count_pairs(corpus)

print(pairs)

print(merge_pair(
    ["l", "o", "w", "e", "r"],
    ("l", "o")
))

print(merge_pair(
    ["a", "b", "a", "b"],
    ("a", "b")
))

print(merge_pair(
    ["a", "a", "a"],
    ("a", "a")
))

vocabulary, merges = train_bpe(
    words,
    10
)

print(vocabulary)
print(merges)

test_sentences = [
    "lowest",
    "newest",
    "widest",
    "lower newest",
    "newly",
    "lowering",
    "wildest",
    "xyz",
]

for sentence in test_sentences:
    tokens = bpe_tokenize(sentence, merges)
    token_ids = bpe_encode(sentence, vocabulary, merges)
    character_count = sum(len(word) for word in sentence.split())

    print("Original text:", sentence)
    print("BPE tokens:", tokens)
    print("Token IDs:", token_ids)
    print("Character-level token count:", character_count)
    print("BPE token count:", len(tokens))
    print("Unknown token count:", token_ids.count(vocabulary["<UNK>"]))
    print()

merge_counts = [0, 5, 10]
training_text = " ".join(words)
original_character_count = sum(len(word) for word in words)
results = {}

for count in merge_counts:
    trained_vocabulary, trained_merges = train_bpe(words, count)
    bpe_token_count = len(bpe_tokenize(training_text, trained_merges))
    token_reduction = (1 - bpe_token_count / original_character_count) * 100
    results[count] = {
        "Vocabulary size": len(trained_vocabulary),
        "Actual merges performed": len(trained_merges),
        "Total training corpus tokens": bpe_token_count,
        "Average tokens per word": bpe_token_count / len(words),
        "Token reduction (%)": token_reduction,
    }

metrics_df = pd.DataFrame(results)
metrics_df.columns.name = "Requested merges"
print(metrics_df.round(2))

