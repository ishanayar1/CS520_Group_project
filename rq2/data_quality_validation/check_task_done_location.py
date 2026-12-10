"""
Where in tasks.md is each reference written, and how does that relate to SpecMine's task_done?
Classifies each reference by the first line of tasks.md that contains it in backticks:
checkbox line / wrapped continuation / heading / plain bullet / prose / not found.
Then compares the completed-vs-incomplete existence gap (a) with SpecMine's task_done and
(b) using only references written on a checkbox line (a real checked vs unchecked task).
Approximation: uses the dataset's stored file content (latest version), simple line rules.
Run from rq2/data_quality_validation:   python check_task_done_location.py [--data-dir PATH]
Writes results/task_done_location_summary.csv
"""
import argparse, pandas as pd, re
from pathlib import Path
ap=argparse.ArgumentParser(); ap.add_argument('--data-dir',default='../../specmine-official/data/'); a=ap.parse_args()
d=a.data_dir.rstrip('/')+'/'
Path('results').mkdir(exist_ok=True)
refs=pd.read_parquet(d+'openspec_code_refs.parquet')
art=pd.read_parquet(d+'openspec_artifact_files.parquet',columns=['repo_name','file_path','content']).drop_duplicates(['repo_name','file_path'])
refs=refs[refs.task_done.isin([0,1])]
m=refs.merge(art,left_on=['repo_name','artifact_path'],right_on=['repo_name','file_path'])
cb=re.compile(r'^\s*[-*+]\s+\[([ xX])\]\s')
cat=[]
for (repo,ap),g in m.groupby(['repo_name','artifact_path']):
    lines=g.content.iloc[0].split('\n')
    state=[None]*len(lines); kind=['none']*len(lines); cur=None
    for i,l in enumerate(lines):
        if cb.match(l): cur=cb.match(l).group(1).lower()=='x'; kind[i]='checkbox'
        elif re.match(r'^\s*#',l): cur=None; kind[i]='heading'
        elif not l.strip(): cur=None
        elif re.match(r'^\s*[-*+]\s',l): cur=None; kind[i]='plain bullet'
        else: kind[i]='continuation' if cur is not None else 'prose'
        state[i]=cur
    for r in g.itertuples():
        tok='`'+r.code_path+'`'
        h=[i for i,l in enumerate(lines) if tok in l]
        if not h: cat.append((r.id,'not found in backticks',r.task_done,r.exists_at_anchor)); continue
        cat.append((r.id,kind[h[0]],r.task_done,r.exists_at_anchor))
df=pd.DataFrame(cat,columns=['id','where','task_done','exists'])
print(pd.crosstab(df['where'],df.task_done,margins=True))
k=df[df.exists.isin([0,1])]
print('\nknown-label refs:',len(k))
print(pd.crosstab(k['where'],k.task_done))

mm=df[df.exists.isin([0,1])]
for name,sub in [('all known refs',mm),('refs on a checkbox line only',mm[mm['where']=='checkbox'])]:
    g=sub.groupby('task_done').exists.agg(['mean','size'])
    print(f"{name}: completed {g.loc[1,'mean']*100:.2f}% (n={g.loc[1,'size']}) | incomplete {g.loc[0,'mean']*100:.2f}% (n={g.loc[0,'size']}) | gap {(g.loc[1,'mean']-g.loc[0,'mean'])*100:.2f} pp")

pd.crosstab(k['where'],k.task_done).to_csv('results/task_done_location_summary.csv')
