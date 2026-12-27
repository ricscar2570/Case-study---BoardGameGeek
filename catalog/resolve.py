"""Conservative linkage to curated authority IDs, never merge on name alone."""
from collections import defaultdict
from difflib import SequenceMatcher
from unicodedata import normalize, combining
import re


def key(name):
    plain = ''.join(c for c in normalize('NFKD', name.casefold()) if not combining(c))
    return ' '.join(sorted(re.findall(r'[^\W_]+', plain)))


class Resolver:
    def __init__(self, agents):
        self.blocks = defaultdict(list)
        for ident, name, publisher in agents:
            self.blocks[publisher].append((ident, key(name)))

    def match(self, name, publisher):
        candidate = key(name)
        scores = sorted(((SequenceMatcher(None, candidate, label, autojunk=False).ratio(), ident)
                         for ident, label in self.blocks.get(publisher, [])), reverse=True)
        best, ident = scores[0] if scores else (0, None)
        gap = best - (scores[1][0] if len(scores) > 1 else 0)
        if best < .90 or gap < .06 or len(candidate.split()) < 2 or any(len(t) == 1 for t in candidate.split()):
            return None, 'review', best
        return ident, 'exact' if best == 1 else 'fuzzy', best
