#!/usr/bin/env python3
"""Deterministic text noise for robustness experiments (standard library only).

Usage:
    python3 noise.py FILE --type char|word --level 0.2 --seed 42

char noise: picks round(level * #letters) letters and applies one of
            substitute / delete / duplicate / swap-with-next-letter.
word noise: picks round(level * #words) words and applies one of
            delete / duplicate / swap-with-next-word / replace-with-other-word.
Punctuation, digits and whitespace are never altered or moved.
Same input + same seed -> identical output.
"""
import argparse
import random
import re
import string
import sys

CHAR_OPS = ("substitute", "delete", "duplicate", "swap")
WORD_OPS = ("delete", "duplicate", "swap", "replace")
TOKEN_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*|\s+|.", re.UNICODE)


def _pick(rng, n, level):
    """Choose exactly round(level*n) distinct positions, in sorted order."""
    if not 0.0 <= level <= 1.0:
        raise ValueError("level must be between 0 and 1")
    k = round(level * n)
    return set(rng.sample(range(n), k)) if k else set()


def char_noise(text, level=0.2, seed=42):
    """Corrupt a fraction of the letters; punctuation/digits/spaces untouched."""
    rng = random.Random(seed)
    chars = list(text)
    letter_idx = [i for i, c in enumerate(chars) if c.isalpha()]
    targets = _pick(rng, len(letter_idx), level)
    out = chars[:]
    for j in sorted(targets):
        i = letter_idx[j]
        c = chars[i]
        op = rng.choice(CHAR_OPS)
        if op == "substitute":
            pool = string.ascii_uppercase if c.isupper() else string.ascii_lowercase
            out[i] = rng.choice([x for x in pool if x != c.lower() and x != c])
        elif op == "delete":
            out[i] = ""
        elif op == "duplicate":
            out[i] = c + c
        elif op == "swap":
            # swap only with the next char if it is also a letter (same word)
            if i + 1 < len(chars) and chars[i + 1].isalpha() and out[i + 1] == chars[i + 1]:
                out[i], out[i + 1] = chars[i + 1], c
            else:  # fall back to substitution so the edit still happens
                out[i] = rng.choice([x for x in string.ascii_lowercase if x != c.lower()])
    return "".join(out)


def word_noise(text, level=0.2, seed=42):
    """Corrupt a fraction of the words; punctuation tokens stay in place."""
    rng = random.Random(seed)
    tokens = TOKEN_RE.findall(text)
    word_pos = [i for i, t in enumerate(tokens) if t[0].isalpha()]
    vocab = [tokens[i] for i in word_pos]
    targets = _pick(rng, len(word_pos), level)
    out = tokens[:]
    for j in sorted(targets):
        i = word_pos[j]
        op = rng.choice(WORD_OPS)
        if op == "delete":
            out[i] = ""
        elif op == "duplicate":
            out[i] = tokens[i] + " " + tokens[i]
        elif op == "swap" and j + 1 < len(word_pos) and all(
                t.isspace() for t in tokens[i + 1:word_pos[j + 1]]):
            # swap only with the next word if just whitespace separates them,
            # so words never jump across punctuation (commas, sentence ends)
            k = word_pos[j + 1]
            out[i], out[k] = out[k], out[i]
        else:  # "replace" (or swap on the last word): random other word from text
            choices = [w for w in vocab if w.lower() != tokens[i].lower()] or vocab
            out[i] = rng.choice(choices)
    return _tidy("".join(out))


def _tidy(text):
    """Clean up spacing left by deleted words, without touching punctuation."""
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" +([,.;:!?)])", r"\1", text)
    text = re.sub(r"\( +", "(", text)
    return text.strip()


def punctuation_signature(text):
    """The sequence of punctuation characters (used to verify preservation)."""
    return [c for c in text if c in string.punctuation or c in "’“”"]


def main(argv=None):
    p = argparse.ArgumentParser(description="Add deterministic noise to a text file.")
    p.add_argument("file")
    p.add_argument("--type", choices=("char", "word"), required=True)
    p.add_argument("--level", type=float, default=0.2, help="fraction 0..1 (default 0.2)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--check", action="store_true", help="report punctuation preservation to stderr")
    args = p.parse_args(argv)
    try:
        with open(args.file, encoding="utf-8") as fh:
            text = fh.read().strip()
    except OSError as e:
        sys.exit(f"error: cannot read {args.file}: {e}")
    fn = char_noise if args.type == "char" else word_noise
    try:
        noisy = fn(text, args.level, args.seed)
    except ValueError as e:
        sys.exit(f"error: {e}")
    print(noisy)
    if args.check:
        ok = punctuation_signature(text) == punctuation_signature(noisy)
        print(f"[check] punctuation preserved: {ok}", file=sys.stderr)


if __name__ == "__main__":
    main()
