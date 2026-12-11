import json,sys,subprocess,itertools
sys.path.insert(0,'benchmark/scripts')
from metriclib.tables import _align_and_cell_f1,_gold_tables_normalized,_pred_tables_normalized
from run_real_structure import resolve_gold,resolve_pdf,extract_tables_payload,collect_root_tables,filter_preds_to_gold_pages,tables_to_grids
from pathlib import Path
BIN=Path(sys.argv[1]);m=json.load(open('benchmark/real_track/manifests/real_structure_v0.json'))
L=json.load(open("benchmark/real_track/results/real_structure_latest.json"));cur={d["id"]:d["metrics"]["cell"].get("f1") for d in L["documents"]}
tot_g=tot_o=n=0
for d in m['documents']:
    g=json.load(open(resolve_gold(d)));pl,_,_=extract_tables_payload(BIN,resolve_pdf(d['pdf']),'auto');t,_=filter_preds_to_gold_pages(collect_root_tables(pl),g)
    G=_gold_tables_normalized(g['expected_tables']) if g['expected_tables'] else [];Pp=tables_to_grids(t)
    if not G: continue
    best=None
    k=max(len(G),len(Pp))
    for perm in itertools.permutations(range(k),len(G)):
        tp=fp=fn=0
        for gi,pj in enumerate(perm):
            if pj<len(Pp):
                r=_align_and_cell_f1(G[gi],Pp[pj]);tp+=r['tp'];fp+=r['fp'];fn+=r['fn']
            else: fn+=sum(1 for row in G[gi] for c in row if c)
        pr=tp/(tp+fp) if tp+fp else 0;rc=tp/(tp+fn) if tp+fn else 0;f=2*pr*rc/(pr+rc) if pr+rc else 0
        if best is None or f>best: best=f
    n+=1;tot_g+=cur[d['id']] or 0;tot_o+=best
    if abs((cur[d['id']] or 0)-best)>.005: print(f"  {d['id']:32} greedy {cur[d['id']]:.3f} -> optimal {best:.3f}")
print(f'mean cell F1 greedy {tot_g/n:.4f} optimal {tot_o/n:.4f} n={n}')
