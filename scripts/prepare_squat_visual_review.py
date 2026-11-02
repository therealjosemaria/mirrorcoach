"""Prepare body/foot evidence sheets; masking is an observability control."""
import argparse
import hashlib
import json
from pathlib import Path


def bounding_box(points,indices,width,height,*,padding=.15,fallback=None):
    selected=[points[i] for i in indices if len(points[i])==4 and points[i][3]>=.2 and 0<=points[i][0]<=1 and 0<=points[i][1]<=1]
    if len(selected)<2:
        if fallback is None:raise ValueError('Insufficient crop anchors')
        return fallback
    xs=[p[0]*width for p in selected];ys=[p[1]*height for p in selected]
    dx=max(12.,(max(xs)-min(xs))*padding);dy=max(12.,(max(ys)-min(ys))*padding)
    return (max(0,int(min(xs)-dx)),max(0,int(min(ys)-dy)),min(width,int(max(xs)+dx)+1),min(height,int(max(ys)+dy)+1))


def union_box(boxes):
    if not boxes:raise ValueError('Crop boxes required')
    return (min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('video','cache','cache-metadata','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--times',type=float,nargs=3,required=True);parser.add_argument('--mask-feet',action='store_true');args=parser.parse_args()
    import cv2
    import numpy as np
    metadata=json.loads(args.cache_metadata.read_text());video_hash=hashlib.sha256(args.video.read_bytes()).hexdigest()
    if metadata['contract']['video_sha256']!=video_hash or metadata['cache_sha256']!=hashlib.sha256(args.cache.read_bytes()).hexdigest():raise ValueError('Source/cache identity mismatch')
    with np.load(args.cache,allow_pickle=False) as cache:
        points=cache['image'];times=cache['seconds']
    sheet=np.full((730,1080,3),245,np.uint8);cap=cv2.VideoCapture(str(args.video));manifest=[];selected=[]
    for target in args.times:
        index=int(np.argmin(abs(times-target)));cap.set(cv2.CAP_PROP_POS_FRAMES,index);ok,frame=cap.read()
        if not ok:raise ValueError('Missing evidence frame')
        h,w=frame.shape[:2];feet=bounding_box(points[index],range(27,33),w,h,padding=.35,fallback=(0,int(h*.65),w,h))
        body=bounding_box(points[index],(0,11,12,13,14,15,16,23,24,25,26,27,28,29,30,31,32),w,h,padding=.12,fallback=(0,0,w,h))
        selected.append((index,frame,body,feet))
    body=union_box([x[2] for x in selected]);feet=union_box([x[3] for x in selected])
    for column,(index,frame,_,_) in enumerate(selected):
        if args.mask_feet:
            x1,y1,x2,y2=feet;frame[y1:y2,x1:x2]=80
        for box,y,maxh in ((body,65,430),(feet,535,165)):
            x1,y1,x2,y2=box;crop=frame[y1:y2,x1:x2];ratio=min(340/crop.shape[1],maxh/crop.shape[0]);resize=cv2.resize(crop,(max(1,round(crop.shape[1]*ratio)),max(1,round(crop.shape[0]*ratio))))
            rh,rw=resize.shape[:2];x=column*360+(360-rw)//2;sheet[y:y+rh,x:x+rw]=resize
        cv2.putText(sheet,f'FRAME {column+1} - {times[index]:.3f}s',(column*360+12,27),cv2.FONT_HERSHEY_SIMPLEX,.6,(20,20,20),1,cv2.LINE_AA)
        cv2.putText(sheet,'BODY VIEW',(column*360+12,52),cv2.FONT_HERSHEY_SIMPLEX,.45,(20,20,20),1,cv2.LINE_AA)
        cv2.putText(sheet,'FOOT DETAIL - same moment',(column*360+12,520),cv2.FONT_HERSHEY_SIMPLEX,.45,(20,20,20),1,cv2.LINE_AA)
        manifest.append({'frame_id':column+1,'source_frame_index':index,'seconds':float(times[index]),'body_crop_xyxy':body,'foot_crop_xyxy':feet})
    cap.release();args.output.parent.mkdir(parents=True,exist_ok=True);assert cv2.imwrite(str(args.output),sheet)
    assert cv2.imread(str(args.output)).shape==(730,1080,3)
    args.output.with_suffix('.json').write_text(json.dumps({'video_sha256':video_hash,'cache_sha256':metadata['cache_sha256'],'sheet_sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),'frames':manifest,'crop_policy':'Fixed source-space union across selected moments; offline batch preparation','foot_mask_control':args.mask_feet,'last_input_seconds':max(f['seconds'] for f in manifest),'limits':'Display crop anchors only; no contact/pressure or technique label inferred from landmark confidence.'},indent=2)+'\n')
    print(args.output.resolve())


if __name__=='__main__':main()
