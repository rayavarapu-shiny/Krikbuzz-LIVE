BLOCKED_WORDS = {
    "abuse",
    "bitch",
    "fuck",
    "hate",
    "kill",
    "shit",
    "spam",
}


def is_abusive_message(message: str):
    normalized = message.lower()

    return any(
        word in normalized
        for word in BLOCKED_WORDS
    )