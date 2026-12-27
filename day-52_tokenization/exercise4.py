import tiktoken
import pandas as pd

def calculate_token_budget(
        context_window: int,
        system_tokens: int,
        history_tokens: int,
        reserved_output_tokens: int,
) -> dict:
    allocated_tokens = system_tokens + history_tokens + reserved_output_tokens
    available_input_tokens = max(0, context_window - allocated_tokens)
    utilization = allocated_tokens / context_window * 100
    exceeded_limit = allocated_tokens > context_window
    return {
        "allocated_tokens": allocated_tokens,
        "available_input_tokens": available_input_tokens,
        "utilization": utilization,
        "exceeded_limit": exceeded_limit,
    }
def truncate_text(
        text: str,
        max_tokens: int,
        tokenizer: tiktoken.Encoding,
        keep: str = "start",
) -> str:
    if max_tokens <= 0:
        return ""
    token_ids = tokenizer.encode(text)
    if len(token_ids) <= max_tokens:
        return text
    elif keep == "start":
        return tokenizer.decode(token_ids[:max_tokens])
    elif keep == "end":
        return tokenizer.decode(token_ids[-max_tokens:])

def trim_conversation(
        messages: list[dict[str, str]],
        max_tokens: int,
        tokenizer: tiktoken.Encoding,
) -> dict:
    result = []
    original_token_count = 0
    total_token_count = 0
    for message in messages:
        token_ids = tokenizer.encode(message["content"])
        current_token_count = len(token_ids)
        original_token_count += current_token_count
        total_token_count += current_token_count
        result.append({**message, "token_count": current_token_count})
        while total_token_count > max_tokens:
            total_token_count -= result[0]["token_count"]
            result.pop(0)
    return {
        "token_budget": max_tokens,
        "original_token_count": original_token_count,
        "remaining_token_count": total_token_count,
        "original_message_count": len(messages),
        "remaining_message_count": len(result),
        "removed_message_count": len(messages) - len(result),
        "remaining_conversation": [
            {"role": message["role"], "content": message["content"]}
            for message in result
        ],
    }


configurations = [
    (8192, 500, 2000, 1000),
    (8192, 500, 6000, 1000),
    (8192, 500, 8000, 1000),
    (32768, 1000, 12000, 4000),
]

budget_df = pd.DataFrame([calculate_token_budget(*config) for config in configurations])
print(budget_df.to_string(index=False))

tokenizer = tiktoken.get_encoding("cl100k_base")

text = (
    "Successful investors understand that financial markets "
    "are unpredictable. Managing risk, maintaining discipline, "
    "and developing a long-term strategy are essential for "
    "achieving consistent results. Emotional decisions can "
    "lead to significant financial losses."
)

token_limits = [5, 15, 30, 100]

for token_limit in token_limits:
    print("token limit:", token_limit)
    print("truncation direction: start")
    result = truncate_text(text, token_limit, tokenizer)
    print("resulting text:", result)
    print("resulting token count:", len(tokenizer.encode(result)))
    print("\n")

for token_limit in token_limits:
    print("token limit:", token_limit)
    print("truncation direction: end")
    result = truncate_text(text, token_limit, tokenizer, keep="end")
    print("resulting text:", result)
    print("resulting token count:", len(tokenizer.encode(result)))
    print("\n")

messages = [
    {"role": "user", "content": "What is machine learning?"},
    {"role": "assistant", "content": "Machine learning allows computers to learn patterns from data."},
    {"role": "user", "content": "What is supervised learning?"},
    {"role": "assistant", "content": "Supervised learning uses labeled examples to train predictive models."},
    {"role": "user", "content": "What is overfitting?"},
    {"role": "assistant", "content": "Overfitting occurs when a model learns training data too closely and generalizes poorly."},
    {"role": "user", "content": "How can I prevent overfitting?"},
]

budgets = [15, 30, 50, 100]

df = pd.DataFrame([trim_conversation(messages, budget, tokenizer) for budget in budgets])
print(df.to_string(index=False))
