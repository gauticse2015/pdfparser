import json,subprocess,hashlib,sys,collections,os
BIN=sys.argv[1]; N=int(sys.argv[2])
m=json.load(open('benchmark/real_track/manifests/real_structure_v0.json'))
tot=0
for d in m['documents']:
    pdf=d['pdf'] if os.path.exists(d['pdf']) else 'benchmark/'+d['pdf']
    sigs=collections.Counter()
    for i in range(N):
        j=json.loads(subprocess.run([BIN,'extract','--tables','--table-preset','auto','--no-stitch','--page-tables','--format','json',pdf],capture_output=True,text=True).stdout)
        sigs[hashlib.sha1(json.dumps([[(c['row'],c['col'],c['text']) for c in t['cells']] for t in j['tables']],ensure_ascii=False).encode()).hexdigest()[:6]]+=1
    if len(sigs)>1: tot+=1; print('NONDET',d['id'],dict(sigs))
print('docs nondeterministic:',tot,'of',len(m['documents']),'over',N,'runs')
