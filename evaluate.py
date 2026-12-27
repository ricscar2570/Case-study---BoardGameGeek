"""Independent synthetic linkage exercise, labels withheld from matcher."""
import json
from random import Random
from time import perf_counter
from catalog.resolve import Resolver


def evaluate(seed=720):
    rng = Random(seed)
    def word():
        return ''.join(rng.choices('abcdefghijklmnopqrstuvwxyz', k=7))
    agents = [(i, word()+' '+word(), i//10+1) for i in range(10000)]
    matcher = Resolver(agents)
    tp = fp = missed = rejected = 0
    start = perf_counter()
    for i, name, pub in agents:
        first, last = name.split()
        observed = [last+', '+first, name.upper(), first+' '+last[:-1],
                    first+' '+last, first[0]+' '+last if i%100 < 15 else name][i%5]
        predicted = matcher.match(observed, pub)[0]
        tp += predicted == i
        missed += predicted != i
        fp += predicted is not None and predicted != i
        outsider = matcher.match(word()+' '+word(), pub)[0]
        fp += outsider is not None
        rejected += outsider is None
    result = dict(seed=seed, queries=20000, correct_links=tp, wrong_links=fp,
                  missed=missed, rejected_negatives=rejected, precision=tp/max(1,tp+fp),
                  recall=tp/(tp+missed), seconds=round(perf_counter()-start,3))
    if result['precision'] < .99 or result['recall'] < .95:
        raise ValueError(result)
    return result


if __name__ == '__main__':
    print(json.dumps(evaluate()))
