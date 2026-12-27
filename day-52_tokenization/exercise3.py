import pandas as pd
import tiktoken

tokenizer = tiktoken.get_encoding("cl100k_base")

text = "Investing requires patience and discipline."

token_ids = tokenizer.encode(text)

print(token_ids)
print(tokenizer.decode(token_ids))
print(tokenizer.n_vocab)
for token_id in token_ids:
    print(tokenizer.decode_single_token_bytes(token_id))
print("Original text:", text)
print("Token count:", len(token_ids))
print("Round-trip match:", tokenizer.decode(token_ids) == text)

encoding_names = [
    "cl100k_base",
    "o200k_base",
]

texts = [
    "Investing requires patience and discipline.",
    "The market is unpredictable.",
    "Artificial intelligence is transforming technology.",
    "La inteligencia artificial está cambiando el mundo.",
    "print('Hello, world!')",
    "Hello 😊",
]

results = []
for name in encoding_names:
    active_tokenizer = tiktoken.get_encoding(name)
    for text in texts:
        token_ids = active_tokenizer.encode(text)
        character_count = len(text)
        token_count = len(token_ids)
        results.append({
            "encoding_name": name,
            "original_text": text,
            "character_count": character_count,
            "token_count": token_count,
            "characters_per_token": character_count / token_count if token_count else None,
            "round_trip_match": active_tokenizer.decode(token_ids) == text,
        })

df = pd.DataFrame(results)
print(df.to_string(index=False))

text = "Machine learning requires data."

tokenizer_cl = tiktoken.get_encoding("cl100k_base")
tokenizer_obj = tiktoken.get_encoding("o200k_base")

cl_token_ids = tokenizer_cl.encode(text)
obj_token_ids = tokenizer_obj.encode(text)

cl_decoded = tokenizer_cl.decode(cl_token_ids)
obj_decoded = tokenizer_obj.decode(obj_token_ids)

print(cl_decoded)
print(obj_decoded)

mismatched_decoded_a = tokenizer_obj.decode(cl_token_ids)
mismatched_decoded_b = tokenizer_cl.decode(obj_token_ids    )

print(mismatched_decoded_a)
print(mismatched_decoded_b)








