"""Small reference alignment primitives shared by offline and past-only adapters."""
import math

WEIGHTS=(2.,2.,1.,1.)


def distance(a,b):
    return sum(w*(x-y)**2 for w,x,y in zip(WEIGHTS,a,b))/sum(WEIGHTS)


def align(template,query,penalty=.001,partial=False,min_prefix=1):
    if not template or not query:raise ValueError('Nonempty alignment required')
    n,m=len(template),len(query)
    costs=[[math.inf]*(m+1) for _ in range(n+1)];costs[0]=[0.]*(m+1);previous={}
    for i in range(1,n+1):
        for j in range(1,m+1):
            options=((costs[i-1][j-1],i-1,j-1),(costs[i-1][j]+penalty,i-1,j),(costs[i][j-1]+penalty,i,j-1))
            value,pi,pj=min(options,key=lambda p:p[0])
            costs[i][j]=distance(template[i-1],query[j-1])+value;previous[i,j]=(pi,pj)
    if partial:i,j=min(((i,m) for i in range(min_prefix,n+1)),key=lambda p:costs[p[0]][p[1]]/p[0])
    else:i,j=min(((n,j) for j in range(1,m+1)),key=lambda p:costs[p[0]][p[1]])
    score=costs[i][j]/max(i,1);path=[]
    while i>0 and j>0:
        path.append((i-1,j-1));i,j=previous[i,j]
    return list(reversed(path)),score


def mapped_boundaries(reference,query_times,path,*,include_start=True,include_standing=True):
    marks={}
    for event,t in reference['boundaries'].items():
        if event=='standing_reached' and not include_standing or event=='descent_start' and not include_start:
            marks[event]=None;continue
        index=min(range(len(reference['times'])),key=lambda i:abs(reference['times'][i]-t))
        matches=[query_times[j] for i,j in path if i==index]
        choose=min if event in ('bottom_reached','standing_reached') else max
        marks[event]=choose(matches) if matches else None
    return marks


def durations(marks):
    result={}
    for name,start,end in (('descent','descent_start','bottom_reached'),('bottom_hold','bottom_reached','ascent_start'),('ascent','ascent_start','standing_reached'),('total','descent_start','standing_reached')):
        result[name]=None if marks[start] is None or marks[end] is None else marks[end]-marks[start]
    return result
