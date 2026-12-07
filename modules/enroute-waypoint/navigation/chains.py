"""Known-chain detection.

A name that matches the list is a known chain. A name that does not match is only "not a known
chain": it may still be a chain we did not list, so never call it verified independent.
Extend the list without code changes by pointing KNOWN_CHAINS_FILE at a text file with one
name per line.
"""
import os
import re
import unicodedata

DEFAULT_KNOWN_CHAINS = (
    "starbucks", "dunkin", "mcdonalds", "burger king", "wendys", "subway", "chipotle", "dominos",
    "pizza hut", "papa johns", "little caesars", "kfc", "popeyes", "taco bell", "shake shack",
    "sweetgreen", "panera bread", "pret a manger", "chick fil a", "five guys", "dig", "just salad",
    "cava", "chopt", "fresh co", "dig inn", "le pain quotidien", "joe and the juice", "blue bottle coffee",
    "tim hortons", "white castle", "panda express", "qdoba", "jamba", "smoothie king", "the halal guys",
    "insomnia cookies", "krispy kreme", "baskin robbins", "dairy queen", "carvel", "applebees",
    "olive garden", "red lobster", "ihop", "dennys", "buffalo wild wings", "cheesecake factory",
    "pinkberry", "16 handles", "chick-fil-a", "7 eleven", "duane reade", "walgreens", "cvs",
    "barnes noble", "urban outfitters", "uniqlo", "h m", "zara", "gap", "target", "whole foods market",
    "trader joes", "burlington",
)


def normalize_name(name):
    """Lowercase, drop accents, apostrophes, punctuation, store numbers and filler words."""
    text = unicodedata.normalize("NFKD", name or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).casefold()
    text = text.replace("'", "").replace("’", "").replace("&", " ")
    text = re.sub(r"#\s*\d+|\bno\.?\s*\d+\b|\bstore\s*\d+\b", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    words = [w for w in text.split() if w not in ("the", "and", "inc", "llc", "corp", "co")]
    return " ".join(words)


def _load_chains():
    names = {normalize_name(n) for n in DEFAULT_KNOWN_CHAINS}
    path = os.environ.get("KNOWN_CHAINS_FILE")
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            names |= {normalize_name(line) for line in f if line.strip() and not line.startswith("#")}
    names.discard("")
    return frozenset(names)


KNOWN_CHAINS = _load_chains()

# Chains named with everyday words. These count only on their own or followed by store words, so
# "Subway Inn", "Target Practice Bar" and "Cava Wine Bar" are not flagged. ("Fresh&Co" normalizes to "fresh".)
AMBIGUOUS_CHAINS = frozenset({"subway", "target", "gap", "dig", "cava", "fresh", "burlington", "zara", "h m"})
CHAIN_SUFFIXES = frozenset({"restaurant", "restaurants", "sandwiches", "store", "stores", "express", "outlet",
                            "factory", "kids", "pharmacy", "grill"})


def _matches(norm, chain):
    if norm == chain:
        return True
    if not norm.startswith(chain + " "):
        return False
    if chain not in AMBIGUOUS_CHAINS:
        return True   # "Starbucks Reserve", "Chipotle Mexican Grill", "Shake Shack Madison Square Park"
    return all(word in CHAIN_SUFFIXES or word.isdigit() for word in norm[len(chain) + 1:].split())


def is_known_chain(name, chains=None):
    """True when the name starts with a known chain's words ("Starbucks Coffee #123" -> starbucks).
    Chains named with everyday words need the name alone or with store words (AMBIGUOUS_CHAINS)."""
    chains = KNOWN_CHAINS if chains is None else frozenset(normalize_name(c) for c in chains)
    norm = normalize_name(name)
    if not norm:
        return False
    return any(_matches(norm, c) for c in chains)
