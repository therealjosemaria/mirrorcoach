"""Fixed-choice endpoint relationship task; no clinical or timing judgement."""
import math

LETTERS = ('A', 'B', 'C', 'D')


def build_prompt(contract, order):
    if len(order) != 4 or set(order) != set(contract['classes']):
        raise ValueError('Exactly four distinct frozen semantic classes required')
    return contract['prompt_prefix'] + '\n' + '\n'.join(
        letter + '. ' + contract['classes'][semantic]
        for letter, semantic in zip(LETTERS, order)) + '\nAnswer:'


def rank_options(scores, order):
    if len(scores) != 4 or len(set(order)) != 4 or not all(math.isfinite(float(x)) for x in scores):
        raise ValueError('Four finite option scores and distinct classes required')
    maximum = max(scores)
    weights = [math.exp(float(x)-maximum) for x in scores]
    probabilities = [x/sum(weights) for x in weights]
    indices = sorted(range(4), key=lambda i: scores[i], reverse=True)
    margin = float(scores[indices[0]]-scores[indices[1]])
    winner = order[indices[0]] if margin > 1e-6 else 'tie'
    return dict(prediction=winner, margin=margin,
                restricted_probabilities={semantic: probability for semantic, probability in zip(order, probabilities)})
