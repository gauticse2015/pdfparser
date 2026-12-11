import json,sys,re,collections,itertools
sys.path.insert(0,'benchmark/scripts')
from metriclib.tables import _align_and_cell_f1,_gold_tables_normalized,_cell_match,_pad_grid,_shape
from metriclib.text import normalize_cell
from run_real_structure import resolve_gold,resolve_pdf,extract_tables_payload,collect_root_tables,filter_preds_to_gold_pages,tables_to_grids
from pathlib import Path
BIN=Path(sys.argv[1]);m=json.load(open('benchmark/real_track/manifests/real_structure_v0.json'))
EXCLUDE=set('R016_tabula_12s0324 R017_tabula_argentina R019_camelot_foo R021_camelot_left_twocol R022_camelot_superscript R008_cdc_mmwr_sample R009_sec_10q_sample R005_census_acs_sample'.split())
sq=lambda s:re.sub(r'\s+','',str(s or '')).lower()
tot=collections.Counter();per={}
for d in m['documents']:
    if d['id'] in EXCLUDE: continue
    g=json.load(open(resolve_gold(d)));pl,_,_=extract_tables_payload(BIN,resolve_pdf(d['pdf']),'auto');t,_=filter_preds_to_gold_pages(collect_root_tables(pl),g);P=tables_to_grids(t)
    G=_gold_tables_normalized(g['expected_tables'])
    best=None
    for perm in itertools.permutations(range(max(len(G),len(P))),len(G)):
        s=0
        for gi,pj in enumerate(perm):
            if pj<len(P): s+=_align_and_cell_f1(G[gi],P[pj])['tp']
        if best is None or s>best[0]: best=(s,perm)
    c=collections.Counter()
    for gi,pj in enumerate(best[1]):
        gg=G[gi]; pp=[[normalize_cell(x) for x in r] for r in P[pj]] if pj<len(P) else []
        rows,cols=_shape(gg); pr,pc=_shape(pp) if pp else (0,0)
        ps=[[sq(x) for x in r] for r in pp]
        allp=''.join(''.join(r) for r in ps)
        for i in range(rows):
            for j in range(cols):
                gv=gg[i][j] if j<len(gg[i]) else ''
                if not gv: continue
                c['gold_cells']+=1
                pv=pp[i][j] if i<pr and j<len(pp[i]) else ''
                if pv and _cell_match(gv,pv): c['ok']+=1; continue
                sg=sq(gv); spv=sq(pv)
                if not sg: c['ok']+=1; continue
                if spv==sg: c['A_spurious_whitespace_only']+=1
                elif sg in spv: c['B_glued_with_neighbour_same_slot']+=1
                elif i<pr and sg in ps[i] : c['C_right_row_wrong_col']+=1
                elif i<pr and any(sg in x for x in ps[i]): c['B2_glued_into_other_col_same_row']+=1
                elif i<pr and ''.join(ps[i]).find(sg)>=0: c['D_split_across_cols_same_row']+=1
                elif any(j<len(r) and r[j]==sg for r in ps): c['E_right_col_wrong_row(row shift)']+=1
                elif sg in allp: c['F_elsewhere_in_table(row+col shift or glued)']+=1
                else: c['G_absent_or_garbled']+=1
    per[d['id']]=c; tot+=c
keys=[k for k in sorted(tot) if k not in('ok','gold_cells')]
miss=tot['gold_cells']-tot['ok']
print('scope=',len(per),'docs (unique, excl. bad/no-table golds). gold cells',tot['gold_cells'],'ok',tot['ok'],'recall %.3f'%(tot['ok']/tot['gold_cells']))
for k in sorted(keys,key=lambda k:-tot[k]): print(f'  {k:46} {tot[k]:5} {tot[k]/miss:6.1%} of misses')
print()
sk=['A','B','B2','C','D','E','F','G']
def f(c,pre): return sum(v for k,v in c.items() if k.split('_')[0]==pre)
print(f"{'doc':32} {'cells':>5} {'recall':>6} "+' '.join(f'{x:>4}' for x in sk))
for i,c in sorted(per.items(),key=lambda kv:-(kv[1]['gold_cells']-kv[1]['ok'])):
    print(f"{i[:32]:32} {c['gold_cells']:5} {c['ok']/c['gold_cells']:6.2f} "+' '.join(f'{f(c,x):4}' for x in sk))
