"""Exact decision-value masks for a bounded MLX completion-loss experiment."""
import json
import re


def decision_spans(target):
    pairs = json.loads(target, object_pairs_hook=lambda pairs: pairs)
    if not isinstance(pairs, list) or len(pairs) != 4:
        raise ValueError('Four-field flat JSON target required')
    values = dict(pairs)
    if len(values) != 4 or set(values) != {'activity', 'cue', 'correction', 'unknown'}:
        raise ValueError('Unique activity/cue/correction/unknown fields required')
    if not isinstance(values['activity'], str) or not values['activity']:
        raise ValueError('Activity decision required')
    if values['cue'] is not None and (not isinstance(values['cue'], str) or not values['cue']):
        raise ValueError('Cue must be nonempty text or null')
    spans = {}
    for field in ('activity', 'cue'):
        matches = list(re.finditer(r'(?:^|,)\s*"' + field + r'"\s*:\s*', target[1:]))
        if len(matches) != 1:
            raise ValueError('Exactly one decision key required')
        start = matches[0].end() + 1
        value, end = json.JSONDecoder().raw_decode(target, start)
        # String content only; delimiters/JSON syntax get no deliberate loss.
        spans[field] = (start + 1, end - 1) if isinstance(value, str) else (start, end)
    return spans


def decision_masks(target, decoded_prefixes, prompt_tokens=0):
    """Map value characters to actual completion tokens; reject ambiguous merges.

    Prefixes are tokenizer.decode(completion_ids[:i]), including i=0. Special
    assistant endings are outside the target. Prompt and nondecision positions
    receive zero weight. Masks align to unshifted input_ids.
    """
    if type(prompt_tokens) is not int or prompt_tokens < 0:
        raise ValueError('Nonnegative prompt length required')
    if not decoded_prefixes or decoded_prefixes[0] != '' or not decoded_prefixes[-1].startswith(target):
        raise ValueError('Decoded completion must begin with the exact target')
    spans = decision_spans(target)
    masks = {key: [0] * prompt_tokens for key in spans}
    for before, after in zip(decoded_prefixes, decoded_prefixes[1:]):
        if not after.startswith(before):
            raise ValueError('Nonmonotonic token decoding; no guessed offsets')
        assigned = []
        for key, (start, end) in spans.items():
            hit = int(max(len(before), start) < min(len(after), end))
            masks[key].append(hit)
            if hit:
                assigned.append(key)
        if len(assigned) > 1:
            raise ValueError('One token overlaps two decision fields')
    if any(sum(mask) == 0 for mask in masks.values()):
        raise ValueError('Both decision fields require supervised tokens')
    return masks


def balanced_mean(token_losses, masks):
    """Small backend-independent arithmetic oracle, not a training runtime."""
    if any(len(mask) != len(token_losses) or not sum(mask) for mask in masks.values()):
        raise ValueError('Aligned nonempty masks required')
    return .5 * sum(sum(x * w for x, w in zip(token_losses, masks[key])) / sum(masks[key])
                    for key in ('activity', 'cue'))
