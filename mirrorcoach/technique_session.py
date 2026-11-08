"""Chronological response history over admitted technique assessments.

Activity/person/view/attempt context is supplied; this is not an activity detector.
Policy timing/change floors are exploratory delivery settings, not pose accuracy.
"""
from copy import deepcopy
import math
from .technique_language import adjustment


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _departure(value, basis):
    """Measure a value against one explicit basis, never mix two moving bands."""
    if not _number(value):return None
    lower,upper,intervals=basis
    if intervals:
        return min(max(lo-value, value-hi, 0.) for lo,hi in intervals)
    if not _number(lower) or upper is not None and not _number(upper):return None
    return max(lower-value, value-upper if upper is not None else 0., 0.)


class TechniqueSession:
    def __init__(self, *, stable_samples=2, response_seconds=4., reminder_seconds=12.,
                 max_reminders=2, change_floors=None):
        if type(stable_samples) is not int or stable_samples < 1:
            raise ValueError('Positive stable sample count required')
        if (not _number(response_seconds) or not _number(reminder_seconds)
                or response_seconds < 0 or reminder_seconds < response_seconds
                or type(max_reminders) is not int or max_reminders < 0):
            raise ValueError('Ordered nonnegative response/reminder settings required')
        self.stable = stable_samples
        self.response = response_seconds
        self.reminder = reminder_seconds
        self.max_reminders = max_reminders
        self.floors = {'stance':.02, 'hips':2., 'torso':1.}
        if change_floors:
            if any(k not in self.floors or not _number(v) or v < 0 for k,v in change_floors.items()):
                raise ValueError('Known component and nonnegative change floor required')
            self.floors.update(change_floors)
        self.context = None
        self.previous = None
        self.blocked = False
        self.activity = 'active'
        self.history = {}
        self.ids = 0
        self.offered = {}
        self.acknowledged = set()
        self.latest_playback = None

    def _revoke(self, component=None):
        for identity, event in list(self.offered.items()):
            if component is None or event["component"] == component:
                del self.offered[identity]

    def observe(self, timestamp, *, context_id, assessments=(), activity='active', attempt_id=None):
        if not _number(timestamp) or self.previous is not None and timestamp <= self.previous:
            raise ValueError('Strictly increasing finite times required')
        if not isinstance(context_id,str) or not context_id:
            raise ValueError('Explicit person/view/exercise context required')
        if activity not in ('active','missing','paused','off_task','ended'):
            raise ValueError('Known supplied activity status required')
        if attempt_id is not None and (type(attempt_id) not in (str,int) or not str(attempt_id)):
            raise ValueError('Optional attempt identity must be nonempty string/integer')
        rows = deepcopy(list(assessments))
        seen=set()
        for row in rows:
            component=row.get('component');relation=row.get('relation')
            if component not in self.floors or component in seen:
                raise ValueError('One assessment per known component per observation')
            seen.add(component)
            if relation not in ('below','inside','above','unavailable'):
                raise ValueError('Known assessment relation required')
            if relation != 'unavailable':
                if (not _number(row.get('distance')) or row['distance'] < 0
                        or not isinstance(row.get('reference_id'),str) or not row['reference_id']
                        or not isinstance(row.get('evidence_id'),str) or not row['evidence_id']):
                    raise ValueError('Admitted evidence/reference and finite distance required')
                if relation=='inside' and row['distance']!=0:
                    raise ValueError('Inside must have zero departure')
                for key in ('correction','affirmation'):
                    if row.get(key) is not None and (not isinstance(row[key],str) or not row[key].strip()):
                        raise ValueError('Optional cue text must be nonempty')
        reset=context_id!=self.context
        if reset:
            self.context=context_id;self.history={};self.blocked=False;self.offered={}
        self.previous=timestamp
        self.activity=activity
        packet={'events':[],'states':{},'invalidate_all':reset or activity!='active',
                'invalidate_components':[],'context_id':context_id,'activity':activity,
                'activity_origin':'supplied_by_caller_not_detected_here'}
        if activity in ('off_task','ended'):
            self.blocked=True;self.history={};self.offered={}
        if activity!='active' or self.blocked:
            self._revoke()
            for h in self.history.values():
                h['run']=0;h['candidate']=None
            packet['invalidate_all']=True
            packet['coaching_status']='new_context_required' if self.blocked else 'paused'
            return packet
        packet['coaching_status']='active'
        for row in rows:
            component=row['component'];relation=row['relation']
            h=self.history.get(component)
            if relation=='unavailable':
                packet['invalidate_components'].append(component)
                self._revoke(component)
                if h:h['run']=0;h['candidate']=None
                packet['states'][component]={'state':'unavailable','retained_relation':h.get('confirmed') if h else None}
                continue
            if h is None or h['reference']!=row['reference_id']:
                packet['invalidate_components'].append(component)
                h={'reference':row['reference_id'],'candidate':None,'run':0,'confirmed':None,
                   'last_cue':None,'last_attempt':None,'distance':None,'reminders':0,'evidence':set(),
                   'last_relation':None,'delivered':None}
                self._revoke(component)
                self.history[component]=h
            if row['evidence_id'] in h['evidence']:
                packet['states'][component]={'state':'duplicate_evidence'}
                continue
            h['evidence'].add(row['evidence_id'])
            # A moving neighbour region is not evidence that the trainee moved.
            basis=(row.get('lower'),row.get('upper'),
                   tuple(tuple(x) for x in row.get('accepted_intervals',())))
            changed_basis='basis' in h and basis!=h['basis']
            if changed_basis:
                self._revoke(component)
                packet['invalidate_components'].append(component)
                # Cancel pending old-basis text, but never erase what was played.
                h['distance']=None
                h['basis_changed_pending']=True
            h['basis']=basis
            changed_basis=h.get('basis_changed_pending',False)
            if relation != h['last_relation']:
                self._revoke(component)
                packet['invalidate_components'].append(component)
            h['last_relation']=relation
            h['run']=h['run']+1 if relation==h['candidate'] else 1
            h['candidate']=relation
            if h['run']<self.stable:
                packet['states'][component]={'state':'awaiting_confirmation','relation':relation}
                continue
            old=h['confirmed'];distance=row['distance'];text=None;outcome=None
            reference_only_change=(changed_basis and old is not None and
                _number(h.get('confirmed_value')) and _number(row.get('value')) and
                abs(row['value']-h['confirmed_value'])<=self.floors[component])
            delivered=h['delivered']
            last_cue=h['last_cue'];elapsed=math.inf if delivered is None else timestamp-delivered['time']
            if relation=='inside':
                state='accepted_reference_update' if changed_basis and old in ('below','above') else 'corrected' if old in ('below','above') else 'maintained' if old=='inside' else 'accepted'
                if old!='inside' and row.get('affirmation'):
                    text=row['affirmation'];outcome='affirmation'
                    if state=='corrected' and delivered and delivered['outcome']=='adjustment':
                        text={'stance':"That's it. Keep your feet there.",
                              'hips':"That's it, hips back.",
                              'torso':"That's it, keep your chest up."}[component]
                if not reference_only_change:h['reminders']=0
            else:
                changed=old is not None and relation!=old
                overshoot=old in ('below','above') and changed and not changed_basis
                same_direction=delivered and delivered['relation']==relation
                previous_distance=delivered['distance'] if same_direction else h['distance']
                comparable_on_played_basis=True
                if same_direction and delivered['basis']!=basis:
                    # Compare BOTH observations on the current target, and require
                    # progress toward the played target too. Bound shifts alone
                    # cannot produce "Better" or erase actual delivery history.
                    previous_distance=_departure(delivered['value'],basis)
                    on_played_basis=_departure(row.get('value'),delivered['basis'])
                    comparable_on_played_basis=(on_played_basis is not None and
                        delivered['distance']-on_played_basis>=max(self.floors[component],.2*delivered['distance']))
                meaningful=(previous_distance is not None and comparable_on_played_basis and
                            previous_distance-distance>=max(self.floors[component],.2*previous_distance))
                if not row.get('correction'):
                    state='overcorrected_unsupported_direction' if overshoot else 'unsupported_direction'
                elif old is None or changed and not reference_only_change:
                    state='overcorrected' if overshoot else 'recurred' if old=='inside' and not changed_basis else 'needs_adjustment'
                    text=row['correction'];outcome='adjustment';h['reminders']=0
                elif meaningful:
                    state='improving_still_outside'
                    since_offer=math.inf if last_cue is None else timestamp-last_cue
                    if (delivered and delivered['outcome']=='adjustment' and elapsed>=self.response
                            and since_offer>=self.response):
                        text=row['correction'];outcome='adjustment'
                    elif delivered is None and since_offer>=self.reminder:
                        state='unheard_adjustment_retry';text=row['correction'];outcome='adjustment'
                elif previous_distance is not None and distance>previous_distance+self.floors[component]:
                    state='moving_away'
                    if delivered and elapsed>=self.reminder and h['reminders']<self.max_reminders:
                        text=row['correction'];outcome='adjustment'
                else:
                    state='unchanged'
                    new_attempt=attempt_id is not None and attempt_id!=h['last_attempt']
                    if delivered and elapsed>=self.reminder and new_attempt and h['reminders']<self.max_reminders:
                        state='reminder';text=row['correction'];outcome='adjustment'
                    elif delivered is None and last_cue is not None and timestamp-last_cue>=self.reminder:
                        state='unheard_adjustment_retry';text=row['correction'];outcome='adjustment'
            h['confirmed']=relation
            h['confirmed_value']=row.get('value')
            h['basis_changed_pending']=False
            # Keep distance at last voiced cue for cumulative progress; initialization still anchors it.
            if text or h['distance'] is None or old!=relation:h['distance']=distance
            if text:
                if outcome=='adjustment':
                    text=adjustment(component,relation,state,text,reminders_delivered=h['reminders'])
                self._revoke(component)
                self.ids+=1;h['last_cue']=timestamp;h['last_attempt']=attempt_id
                packet['events'].append({'id':f'technique-{self.ids}','component':component,
                    'message':text,'outcome':outcome,'evidence_time':timestamp,'context_id':context_id,
                    'response_state':state,'reference_id':row['reference_id'],'attempt_id':attempt_id,
                    'evidence':deepcopy(row)})
                self.offered[f'technique-{self.ids}']=deepcopy(packet['events'][-1])
            packet['states'][component]={'state':state,'relation':relation,'distance':distance,
                                         'reminders':h['reminders']}
        packet['events'].sort(key=lambda e:e['outcome']!='adjustment')
        return packet

    def acknowledge(self,event_id,*,started_at):
        """Record actual playback start; offering a cue does not mean it was heard."""
        if event_id not in self.offered or event_id in self.acknowledged:return False
        e=self.offered[event_id];h=self.history.get(e['component'])
        if not _number(started_at) or started_at<e['evidence_time']:
            raise ValueError('Playback cannot precede evidence')
        if (self.latest_playback is not None and started_at<self.latest_playback):return False
        if (self.blocked or self.activity!='active' or e['context_id']!=self.context or h is None
                or h['candidate'] is None
                or h['reference']!=e['reference_id'] or h['last_relation']!=e['evidence']['relation']):
            return False
        h['delivered']={'time':started_at,'outcome':e['outcome'],
                        'relation':e['evidence']['relation'],'distance':e['evidence']['distance'],
                        'value':e['evidence'].get('value'),
                        'basis':(e['evidence'].get('lower'),e['evidence'].get('upper'),
                                 tuple(tuple(x) for x in e['evidence'].get('accepted_intervals',())))}
        h['last_attempt']=e['attempt_id']
        if e['response_state'] in ('reminder','moving_away'):h['reminders']+=1
        self.latest_playback=started_at
        self.acknowledged.add(event_id)
        return True


class LiveCueQueue:
    """Causal queue: consumes only observations already received by the caller."""
    def __init__(self, *, pause_seconds=1.2, maximum_age=12.):
        if not _number(pause_seconds) or not _number(maximum_age) or min(pause_seconds,maximum_age)<0:
            raise ValueError('Nonnegative finite queue settings required')
        self.pause=pause_seconds;self.age=maximum_age;self.available=-math.inf
        self.pending={};self.discarded=[];self.last_poll=None
        self.seen_ids=set()

    def invalidate(self, *, component=None, reason='context_changed'):
        for key in list(self.pending):
            if component is None or component==key:
                self.discarded.append(dict(self.pending.pop(key),discard_reason=reason))

    def offer(self,event,*,duration_seconds):
        if (not _number(duration_seconds) or duration_seconds<=0
                or not _number(event.get('evidence_time')) or event.get('outcome') not in ('adjustment','affirmation')
                or not all(isinstance(event.get(k),str) and event[k] for k in ('id','message','component','context_id'))):
            raise ValueError('Valid grounded event and positive audio duration required')
        if event['id'] in self.seen_ids:return False
        key=event['component']
        if key in self.pending:
            previous=self.pending[key]
            if event['evidence_time']<previous['evidence_time']:raise ValueError('Cannot replace newer evidence with older')
            self.invalidate(component=key,reason='superseded')
        self.pending[key]=dict(deepcopy(event),duration_seconds=duration_seconds)
        self.seen_ids.add(event['id'])
        return True

    def poll(self,now,*,context_id,active=True):
        if not _number(now) or self.last_poll is not None and now<self.last_poll:
            raise ValueError('Finite nondecreasing playback time required')
        if type(active) is not bool or not isinstance(context_id,str) or not context_id:
            raise ValueError('Explicit context and active boolean required')
        self.last_poll=now
        if not active:
            self.invalidate(reason='inactive');return None
        for component,e in list(self.pending.items()):
            if e['context_id']!=context_id or now-e['evidence_time']>self.age:
                self.invalidate(component=component,reason='expired_or_context_changed')
        if now<self.available:return None
        ready=[e for e in self.pending.values() if e['evidence_time']<=now]
        if not ready:return None
        event=min(ready,key=lambda e:(e['outcome']!='adjustment',e['evidence_time'],e['id']))
        del self.pending[event['component']]
        result=dict(event,start=now,end=now+event['duration_seconds'])
        self.available=result['end']+self.pause
        return result
