"""
Does SpecMine's `task_done` depend on WHERE a path is written inside a checked task?
Compares each reference's task_done with the checkbox of the bullet that contains it:
  - path on the bullet's FIRST line  vs  path on a wrapped CONTINUATION line.
Then recomputes the completed-vs-incomplete existence gap with task status taken from the bullet.
Uses artifact content from the dataset (latest version of each file, an approximation of the anchor version).
Run from rq2/data_quality_validation:   python check_task_done_continuation.py [--data-dir PATH]
Writes results/task_done_continuation_summary.csv
"""
import argparse, pandas as pd, re
from pathlib import Path
ap=argparse.ArgumentParser(); ap.add_argument('--data-dir',default='../../specmine-official/data/'); a=ap.parse_args()
d=a.data_dir.rstrip('/')+'/'
Path('results').mkdir(exist_ok=True)
refs=pd.read_parquet(d+'openspec_code_refs.parquet')
art=pd.read_parquet(d+'openspec_artifact_files.parquet',columns=['repo_name','file_path','content'])
art=art.drop_duplicates(['repo_name','file_path'])
refs=refs[refs.task_done.isin([0,1])]
m=refs.merge(art,left_on=['repo_name','artifact_path'],right_on=['repo_name','file_path'],how='inner')
print('refs with content:',len(m),'of',len(refs))
cb=re.compile(r'^\s*[-*+]\s+\[([ xX])\]\s')
rows=[]
for (repo,ap),g in m.groupby(['repo_name','artifact_path']):
    lines=g.content.iloc[0].split('\n')
    # owner checkbox state per line: nearest preceding checkbox line; first-line flag
    owner=[None]*len(lines); first=[False]*len(lines); cur=None
    for i,l in enumerate(lines):
        mm=cb.match(l)
        if mm: cur=mm.group(1).lower()=='x'; first[i]=True
        elif re.match(r'^\s*[-*+]\s',l) or re.match(r'^\s*#',l) or not l.strip(): cur=None if (re.match(r'^\s*#',l) or not l.strip()) else cur
        owner[i]=cur
    for r in g.itertuples():
        tok='`'+r.code_path+'`'
        hits=[i for i,l in enumerate(lines) if tok in l]
        if not hits: continue
        i=hits[0]
        if owner[i] is None: continue
        rows.append((r.id,r.task_done,owner[i],first[i],r.repo_name))
df=pd.DataFrame(rows,columns=['id','task_done','owner_checked','on_first_line','repo'])
print('matched refs:',len(df))
df['place']=df.on_first_line.map({True:'first line of bullet',False:'continuation line'})
print(pd.crosstab([df.owner_checked.map({True:'bullet [x]',False:'bullet [ ]'}),df.place],df.task_done))
c=df[(df.owner_checked)&(~df.on_first_line)]
f=df[(df.owner_checked)&(df.on_first_line)]
print(f'\nbullet checked, path on FIRST line:  task_done=1 in {f.task_done.mean()*100:.1f}% (n={len(f)})')
print(f'bullet checked, path on CONTINUATION: task_done=1 in {c.task_done.mean()*100:.1f}% (n={len(c)})')
print('repos with continuation-mismatch:',c[c.task_done==0].repo.nunique())

# --- effect on the completed-vs-incomplete existence gap ---
k=refs[refs.exists_at_anchor.isin([0,1])].copy()
fix=df.set_index('id').owner_checked.astype(int)
k['done_fixed']=k.id.map(fix).fillna(k.task_done).astype(int)
def gap(col):
    g=k.groupby(col).exists_at_anchor.mean()*100
    n=k.groupby(col).size()
    return g[1],g[0],g[1]-g[0],n[1],n[0]
for name,col in [('SpecMine task_done','task_done'),('owner bullet checked (continuation lines fixed)','done_fixed')]:
    a,b,d,n1,n0=gap(col)
    print(f'{name}: completed {a:.2f}% (n={n1}) | incomplete {b:.2f}% (n={n0}) | gap {d:.2f} pp')
changed=(k.task_done!=k.done_fixed).sum()
print('refs whose status changes:',changed,f'({changed/len(k)*100:.1f}% of known refs)')

out=pd.DataFrame([
 {'group':'bullet checked, path on first line','n':len(f),'task_done_1_pct':round(f.task_done.mean()*100,1)},
 {'group':'bullet checked, path on continuation line','n':len(c),'task_done_1_pct':round(c.task_done.mean()*100,1)}])
out.to_csv('results/task_done_continuation_summary.csv',index=False)
