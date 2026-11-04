"""Deterministic speech queue for one explicitly bounded exercise bout.

This schedules already-grounded messages; it creates no coaching judgments.
Evidence arrives at evidence_time. Newer evidence replaces a queued message for
the same component. An utterance already started is never interrupted. Expiry
by maximum age is checked at delivery start; valid_until and exercise_end must
also accommodate the entire utterance. Equal-time evidence uses input order.
"""
from copy import deepcopy
import math
from numbers import Real


def _finite(value,name):
    if isinstance(value,bool) or not isinstance(value,Real) or not math.isfinite(value):
        raise ValueError(name+' must be finite numeric time')
    return float(value)


def schedule(events,exercise_start,exercise_end,pause_seconds=1.6,max_age_seconds=12):
    """Return scheduled/discarded messages and unmodified raw-event copies.

    Ready adjustments precede praise; ties within a priority use evidence time
    then input order. Exact (component,outcome,message) repeats are suppressed
    once started,while a changed outcome/message can still be delivered. This
    memory lasts for this call/bout only. A newer event first cancels any queued
    predecessor for its component,even when the newer message is a duplicate.
    """
    start=_finite(exercise_start,'exercise_start');end=_finite(exercise_end,'exercise_end')
    pause=_finite(pause_seconds,'pause_seconds');age=_finite(max_age_seconds,'max_age_seconds')
    if end<=start or pause<0 or age<0:raise ValueError('Positive bout and nonnegative pause/age required')
    try:raw=deepcopy(list(events))
    except TypeError as error:raise ValueError('Iterable events required') from error
    ordered=[];ids=set()
    for index,event in enumerate(raw):
        if not isinstance(event,dict):raise ValueError('Event mappings required')
        if not all(k in event for k in ('id','component','outcome','message','evidence_time','duration_seconds')):
            raise ValueError('Missing required event field')
        identity=event['id']
        if isinstance(identity,bool) or not isinstance(identity,(str,int)) or isinstance(identity,str) and not identity.strip():
            raise ValueError('Unique nonempty string/integer event ids required')
        if identity in ids:raise ValueError('Duplicate event id')
        ids.add(identity)
        for name in ('component','message'):
            if not isinstance(event[name],str) or not event[name].strip():raise ValueError('Nonempty '+name+' required')
        if event['outcome'] not in ('affirmation','adjustment'):raise ValueError('Unsupported outcome')
        evidence=_finite(event['evidence_time'],'evidence_time')
        duration=_finite(event['duration_seconds'],'duration_seconds')
        if duration<=0:raise ValueError('Positive utterance duration required')
        valid=event.get('valid_until')
        if valid is not None:
            valid=_finite(valid,'valid_until')
            if valid<evidence:raise ValueError('Context cannot expire before its evidence')
        key=(event['component'],event['outcome'],event['message'])
        ordered.append(dict(event=event,index=index,evidence=evidence,duration=duration,valid=valid,key=key))
    ordered.sort(key=lambda item:(item['evidence'],item['index']))
    pending={};started=set();scheduled=[];discarded=[]

    def discard(item,reason,at,**details):
        discarded.append({**deepcopy(item['event']),'reason':reason,'discarded_at':at,**details})

    def expire(at):
        for component,item in list(pending.items()):
            if item['valid'] is not None and at>=item['valid']:
                discard(item,'context_expired',at);del pending[component]
            elif at>item['evidence']+age:
                discard(item,'stale',at);del pending[component]

    eligible=[]
    for item in ordered:
        if not start<=item['evidence']<end:discard(item,'outside_exercise',item['evidence'])
        else:eligible.append(item)
    cursor=0;now=start
    while cursor<len(eligible) or pending:
        if not pending and cursor<len(eligible):now=max(now,eligible[cursor]['evidence'])
        while cursor<len(eligible) and eligible[cursor]['evidence']<=now:
            item=eligible[cursor];cursor+=1;expire(item['evidence'])
            component=item['event']['component'];previous=pending.pop(component,None)
            if previous is not None:
                discard(previous,'refreshed' if previous['key']==item['key'] else 'superseded',
                        item['evidence'],superseded_by=item['event']['id'])
            if item['key'] in started:discard(item,'duplicate',item['evidence'])
            else:pending[component]=item
        expire(now)
        if not pending:continue
        item=min(pending.values(),key=lambda value:(value['event']['outcome']!='adjustment',value['evidence'],value['index']))
        del pending[item['event']['component']]
        finish=now+item['duration']
        if finish>end:
            discard(item,'cannot_finish_before_exercise_end',now);continue
        if item['valid'] is not None and finish>item['valid']:
            discard(item,'cannot_finish_before_context_expiry',now);continue
        scheduled.append({**deepcopy(item['event']),'start':now,'end':finish})
        started.add(item['key']);now=finish+pause
    discarded.sort(key=lambda row:row['discarded_at'])
    return dict(scheduled=scheduled,discarded=discarded,raw_events=raw)
