import zlib,subprocess,time,os,sys,signal
S=sys.argv[1]; BIN=str(__import__('pathlib').Path(__file__).resolve().parents[4]/'target'/'release'/'pdfparser'); H=S+'/h/target/release/h'
def pdf(objs,trailer_extra=b''):
    out=b'%PDF-1.7\n'; off={}
    for n in sorted(objs):
        off[n]=len(out); out+=b'%d 0 obj\n'%n+objs[n]+b'\nendobj\n'
    x=len(out); N=max(objs)+1
    out+=b'xref\n0 %d\n0000000000 65535 f \n'%N
    for i in range(1,N):
        out+= (b'%010d 00000 n \n'%off[i]) if i in off else b'0000000000 65535 f \n'
    out+=b'trailer\n<< /Size %d /Root 1 0 R %s>>\nstartxref\n%d\n%%%%EOF\n'%(N,trailer_extra,x)
    return out
def st(data,d=b''): return b'<< /Length %d %s >>\nstream\n'%(len(data),d)+data+b'\nendstream'
def base(content,res=b'/Font << /F1 5 0 R >>',extra=None,page=b'',font=b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'):
    o={1:b'<< /Type /Catalog /Pages 2 0 R >>',2:b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
       3:b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << '+res+b' >> '+page+b' >>',
       4:st(content),5:font}
    if extra:o.update(extra)
    return o
def run(name,objs,cmd='text',limit=20,trailer=b''):
    p=f'{S}/poc/{name}.pdf'; open(p,'wb').write(pdf(objs,trailer))
    args={'text':[BIN,'extract','--format','text',p],'tables':[BIN,'extract','--tables','--table-preset','auto','--no-stitch','--page-tables','--format','json',p],'runs':[H,p],'info':[BIN,'info',p]}[cmd]
    t=time.time(); pr=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    peak=0;killed=None
    import threading
    buf={}
    def rd(k,f): buf[k]=f.read()
    a=threading.Thread(target=rd,args=('o',pr.stdout));b=threading.Thread(target=rd,args=('e',pr.stderr));a.start();b.start()
    while pr.poll() is None:
        try:
            rss=int(subprocess.check_output(['ps','-o','rss=','-p',str(pr.pid)]).strip() or 0)//1024
        except Exception: rss=0
        peak=max(peak,rss)
        if rss>6000: killed='RSS>6GB';pr.kill();break
        if time.time()-t>limit: killed='timeout %ds'%limit;pr.kill();break
        time.sleep(0.02)
    pr.wait();a.join();b.join()
    o=buf['o'].decode('utf8','replace');e=buf['e'].decode('utf8','replace')
    print(f'== {name} [{cmd}] rc={pr.returncode} killed={killed} peakRSS~{peak}MB t={time.time()-t:.2f}s')
    print('  out:',repr(o[:500])); 
    if e: print('  err:',repr(e[:300]))
t=sys.argv[2] if len(sys.argv)>2 else 'all'
T=b'BT /F1 10 Tf 100 700 Td (Hello) Tj ET\n'
# text semantics
run('winansi',base(b'BT /F1 10 Tf 100 700 Td (a\222b\226c\223d\200e) Tj ET',font=b'<< /Type /Font /Subtype /TrueType /BaseFont /Arial /Encoding /WinAnsiEncoding >>'),'runs')
W=b' '.join([b'100']*256)
run('widths_direct',base(b'BT /F1 10 Tf 100 700 Td (iii) Tj ET',font=b'<< /Type /Font /Subtype /TrueType /BaseFont /A /FirstChar 0 /LastChar 255 /Widths ['+W+b'] >>'),'runs')
run('widths_indirect',base(b'BT /F1 10 Tf 100 700 Td (iii) Tj ET',font=b'<< /Type /Font /Subtype /TrueType /BaseFont /A /FirstChar 0 /LastChar 255 /Widths 6 0 R >>',extra={6:b'['+W+b']'}),'runs')
run('std14_nowidths',base(b'BT /F1 10 Tf 100 700 Td (iiiiiiiiii) Tj ET'),'runs')
Z=b' '.join([b'0']*256)
run('widths_zero',base(b'BT /F1 10 Tf 100 700 Td (iii) Tj ET',font=b'<< /Type /Font /Subtype /TrueType /BaseFont /A /FirstChar 0 /LastChar 255 /Widths ['+Z+b'] >>'),'runs')
run('tz_tc',base(b'BT /F1 10 Tf 50 Tz 10 Tc 100 700 Td (i) Tj 200 Tz (j) Tj ET',font=b'<< /Type /Font /Subtype /TrueType /BaseFont /A /FirstChar 0 /LastChar 255 /Widths ['+Z.replace(b'0',b'100')+b'] >>'),'runs')
run('febom',base(b'BT /F1 10 Tf 100 700 Td (\376\377AB) Tj (\376\377) Tj ET',font=b'<< /Type /Font /Subtype /TrueType /BaseFont /A /Encoding /WinAnsiEncoding >>'),'runs')
# name escape
run('name_hash',base(b'BT /F#31 10 Tf 100 700 Td (Hello) Tj ET',res=b'/Font << /F1 5 0 R /G1 6 0 R >>',extra={6:b'<< /Type /Font /Subtype /Type0 /BaseFont /X /Encoding /Identity-H /DescendantFonts [7 0 R] >>',7:b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /X >>'}),'runs')
# inline image
ii=b'BT /F1 10 Tf 100 700 Td (Before) Tj ET\nq 10 0 0 10 0 0 cm BI /W 2 /H 2 /BPC 8 /CS /G ID (\xff\x00\x80 EI Q\nBT /F1 10 Tf 100 680 Td (After) Tj ET\n'
run('inline_paren',base(ii),'runs')
ii2=b'q 1 0 0 1 0 0 cm BI /W 2 /H 2 /BPC 8 /CS /G ID 1 0 0 1 300 0 cm ET BT (GARBAGE) Tj EI Q\nBT /F1 10 Tf 100 680 Td (After) Tj ET\n'
run('inline_ops',base(ii2),'runs')
# rounded rect curve: skipped here (no rule dump)
# differences
run('diff',base(b'BT /F1 10 Tf 100 700 Td (\001\002\003\004\005) Tj ET',font=b'<< /Type /Font /Subtype /Type1 /BaseFont /CMR /Encoding << /Differences [1 /ff /ffi /udieresis /less /a] >> >>'),'runs')
run('bfrange_array',base(b'BT /F1 10 Tf 100 700 Td (\001\002\003) Tj ET',font=b'<< /Type /Font /Subtype /TrueType /BaseFont /A /ToUnicode 6 0 R >>',extra={6:st(b'/CIDInit begincmap 3 beginbfrange <01><01><0041> <02><02>[<0042>] <03><03><0043> endbfrange endcmap')}),'runs')
run('bfrange_multi',base(b'BT /F1 10 Tf 100 700 Td (\001\002) Tj ET',font=b'<< /Type /Font /Subtype /TrueType /BaseFont /A /ToUnicode 6 0 R >>',extra={6:st(b'/CIDInit begincmap 2 beginbfrange <01><01><00660069> <02><02><D83DDE00> endbfrange endcmap')}),'runs')
run('info_utf16',base(T,),'info',trailer=b'/Info 6 0 R ') if False else None
# security
run('tounicode_panic',base(T,font=b'<< /Type /Font /Subtype /TrueType /BaseFont /A /ToUnicode 6 0 R >>',extra={6:st(b'/CIDInit begincmap 1 beginbfchar <a\xff> <0041> endbfchar endcmap')}))
o=base(T);o[3]=o[3].replace(b'/Contents 4 0 R',b'/Contents 6 0 R');o[6]=b'[6 0 R]'
run('contents_cycle',o)
fl=zlib.compress(T)
for nm,c in (('huge',b'2305843009213693951'),('neg',b'-1'),('big',b'1099511627776')):
    o=base(T);o[4]=st(fl,b'/Filter /FlateDecode /DecodeParms << /Predictor 12 /Columns '+c+b' >>')
    run('predictor_'+nm,o)
# DAG page tree
o={1:b'<< /Type /Catalog /Pages 10 0 R >>'}
L=40
for i in range(L):
    o[10+i]=b'<< /Type /Pages /Kids [%d 0 R %d 0 R] /Count 2 >>'%(11+i,11+i)
o[10+L]=b'<< /Type /Page /MediaBox [0 0 10 10] >>'
run('pagetree_dag',o,'info',limit=8)
# form resources cycle
form=lambda: st(b'0 0 m 1 1 l S',b'/Type /XObject /Subtype /Form /BBox [0 0 9 9] /Resources 7 0 R')
ex={6:form(),7:b'<< /XObject << /Fm1 6 0 R >> >>',8:st(b'\x00'*4,b'/Type /XObject /Subtype /Image /Width 2 /Height 2 /BitsPerComponent 8 /ColorSpace /DeviceGray')}
run('form_res_cycle_objects',base(T,res=b'/Font << /F1 5 0 R >> /XObject << /Fm1 6 0 R >>',extra=ex),'tables')
run('form_res_cycle_textonly',base(T+b'/Im1 Do',res=b'/Font << /F1 5 0 R >> /XObject << /Fm1 6 0 R /Im1 8 0 R >>',extra=ex),'text')
# outline cycle
o=base(T);o[1]=b'<< /Type /Catalog /Pages 2 0 R /Outlines 6 0 R >>';o[6]=b'<< /First 7 0 R >>';o[7]=b'<< /Title (x) /Next 7 0 R >>'
run('outline_cycle',o,'tables',limit=6)
# raster overflow
ex={8:st(b'\x00'*16,b'/Type /XObject /Subtype /Image /Width 4294967296 /Height 4294967296 /BitsPerComponent 8 /ColorSpace /DeviceGray')}
run('raster_overflow',base(T+b'q 100 0 0 100 0 0 cm /Im1 Do Q',res=b'/Font << /F1 5 0 R >> /XObject << /Im1 8 0 R >>',extra=ex),'tables')
# NaN
c=b''.join(b'BT /F1 10 Tf %s Tm (x%d) Tj ET\n'%((b'1e39 0 0 1e39 1e39 -1e39' if i%3==0 else b'0 1e39 1e39 0 -1e39 0' if i%3==1 else b'1 0 0 1 %d %d'%(i,i*7%500)),i) for i in range(300))
run('nan_sort',base(c),'text')
run('nan_sort_tables',base(c),'tables')
# bomb
bomb=zlib.compress(b'\0'*700_000_000,9)
o=base(T);o[4]=st(bomb,b'/Filter /FlateDecode')
run('bomb700M',o,'text',limit=40)
# unsupported + ungoverned ToUnicode inflate
o=base(T,font=b'<< /Type /Font /Subtype /TrueType /BaseFont /A /ToUnicode 6 0 R >>',extra={6:st(bomb,b'/Filter /JBIG2Decode')})
run('bomb_tounicode_ungoverned',o,'text',limit=40)
# token amplification
c=b'['*150_000_000
o=base(c); o[4]=st(zlib.compress(c,9),b'/Filter /FlateDecode')
run('token_amp150M',o,'text',limit=60)
# resolve_font clone DoS
m=b'/CIDInit begincmap 100 beginbfrange '+b''.join(b'<%04x><%04x><4e00> '%(i*256,i*256+255) for i in range(200))+b'endbfrange endcmap'
c=b'BT /F1 10 Tf 100 700 Td '+b'(x) Tj '*200000+b'ET'
o=base(c,font=b'<< /Type /Font /Subtype /Type0 /BaseFont /A /Encoding /Identity-H /DescendantFonts [7 0 R] /ToUnicode 6 0 R >>',extra={6:st(m),7:b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /A >>'})
o[4]=st(zlib.compress(c),b'/Filter /FlateDecode')
run('font_clone_dos',o,'text',limit=25)
