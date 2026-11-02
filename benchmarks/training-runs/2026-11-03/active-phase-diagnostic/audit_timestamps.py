from pathlib import Path
import json
D=Path('/Users/josemosciaro/Documents/Codex/2026-11-01/task-3/active_phase_2026-11-03')
s=(D/'run.py').read_text().split('\ntry:\n results=[]')[0].replace('OUT.mkdir(exist_ok=False)','OUT.mkdir(exist_ok=True)')
s=s.replace("toks=p.tokenizer.decode(batch['input_ids'].tolist()[0])","toks=p.tokenizer.decode(batch['input_ids'].tolist()[0],skip_special_tokens=False)")
s=s.replace("re.findall(r'<[0-9]+[.][0-9]+ seconds>',toks)","re.findall(r'<([0-9.]+) seconds>',toks)")
g={'__file__':str(D/'run.py'),'__name__':'audit_only'};exec(compile(s,str(D/'run.py'),'exec'),g)
m,p=g['get_model']();rows=[]
for item in g['PANEL']:
 for condition in ['full_interval','active_subinterval']:
  batch,a=g['phase_batch'](p,item,condition);a['expected_timestamps']=[f'{sum(a["actual_section_pts"][i:i+2])/2:.1f}' for i in range(0,8,2)];a['exact']=a['timestamp_text']==a['expected_timestamps'];rows.append(a)
(D/'timestamp-audit.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps({'cases':len(rows),'timestamp_exact':sum(x['exact'] for x in rows),'sample':rows[0]},indent=2))
assert all(x['exact'] for x in rows)
