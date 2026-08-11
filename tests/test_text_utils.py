from copilot.text_utils import tokenize


def test_tokenize_strips_stopwords():
    tokens = tokenize("how do I generate an API key")
    assert tokens == ["generate", "api", "key"]


def test_tokenize_lowercases_and_splits_on_punctuation():
    assert tokenize("Rate-Limits: 429!") == ["rate", "limits", "429"]
