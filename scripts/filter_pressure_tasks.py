"""Remove explicitly tagged auxiliary pressure questions, preserving coach exposure."""
import copy


def filter_pressure_tasks(examples, steps):
    lookup={e['id']:e for e in examples}
    if len(lookup)!=len(examples):raise ValueError('Duplicate example IDs')
    if any(e.get('task','coach') not in {'coach','pressure'} for e in examples):
        raise ValueError('Unknown task; do not silently drop it')
    kept=[copy.deepcopy(e) for e in examples if e.get('task','coach')=='coach']
    order=[]
    for i,step in enumerate(steps):
        if step['example'] not in lookup:raise ValueError('Unknown control step example')
        if lookup[step['example']].get('task','coach')=='coach':
            order.append(dict(example=step['example'],control_update_position=i+1,control_pass_number=step['pass_number']))
    return kept,order
