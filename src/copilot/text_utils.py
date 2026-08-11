import re

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# Minimal English stopword list. Without this, BM25 lets ultra-common function words
# (how/do/i/an/...) dominate scores on short, small corpora like this one — verified by
# hand: "how do I generate an API key" matched FAQ docs full of "How do I ...?" headings
# ahead of the actual API Key Setup Guide until these were filtered out.
_STOPWORDS = frozenset(
    """
    a an the and or but if then so of to in on at by for from with as is are was were be
    been being do does did done have has had having i you he she it we they me him her us
    them my your his its our their this that these those what which who whom how when
    where why can could should would will shall not no nor
    """.split()
)


def tokenize(text: str) -> list[str]:
    return [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOPWORDS]
