import sys,re
src=open(sys.argv[3]).read()
head=src.split("t=sys.argv[2]")[0]
exec(head)
T=b'BT /F1 10 Tf 100 700 Td (Hello) Tj ET\n'
W=b' '.join([b'100']*256)
for i in range(6):
    run('name_hash',base(b'BT /F#31 10 Tf 100 700 Td (Hello) Tj ET',res=b'/Font << /F1 5 0 R /G1 6 0 R >>',extra={6:b'<< /Type /Font /Subtype /Type0 /BaseFont /X /Encoding /Identity-H /DescendantFonts [7 0 R] >>',7:b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /X >>'}),'runs')
# indirect descendant / W
cid=b'(\000A\000B) Tj'
run('cid_direct',base(b'BT /F1 10 Tf 100 700 Td '+cid+b' ET',font=b'<< /Type /Font /Subtype /Type0 /BaseFont /X /Encoding /Identity-H /DescendantFonts [7 0 R] >>',extra={7:b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /X /DW 200 /W [65 [300 300]] >>'}),'runs')
run('cid_W_indirect',base(b'BT /F1 10 Tf 100 700 Td '+cid+b' ET',font=b'<< /Type /Font /Subtype /Type0 /BaseFont /X /Encoding /Identity-H /DescendantFonts [7 0 R] >>',extra={7:b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /X /DW 200 /W 8 0 R >>',8:b'[65 [300 300]]'}),'runs')
run('cid_Desc_indirect',base(b'BT /F1 10 Tf 100 700 Td '+cid+b' ET',font=b'<< /Type /Font /Subtype /Type0 /BaseFont /X /Encoding /Identity-H /DescendantFonts 9 0 R >>',extra={9:b'[7 0 R]',7:b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /X /DW 200 /W [65 [300 300]] >>'}),'runs')
run('cid_V',base(b'BT /F1 10 Tf 100 700 Td '+cid+b' ET',font=b'<< /Type /Font /Subtype /Type0 /BaseFont /X /Encoding /Identity-V /DescendantFonts [7 0 R] >>',extra={7:b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /X /DW 500 >>'}),'runs')
# inline font dict in resources
run('font_inline',base(b'BT /F1 10 Tf 100 700 Td (AB) Tj ET',res=b'/Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /A /FirstChar 65 /LastChar 66 /Widths [100 100] /Encoding /MacRomanEncoding >> >>'),'runs')
# MediaBox indirect, inherited override
o=base(T);o[2]=b'<< /Type /Pages /Kids [3 0 R] /Count 1 /MediaBox [0 0 100 100] >>';o[3]=b'<< /Type /Page /Parent 2 0 R /MediaBox 6 0 R /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>';o[6]=b'[0 0 300 400]'
run('mediabox_indirect',o,'tables')
# Rotate indirect
# Kids indirect
o=base(T);o[2]=b'<< /Type /Pages /Kids 6 0 R /Count 1 >>';o[6]=b'[3 0 R]'
run('kids_indirect',o,'info')
# Filter indirect
o=base(T);o[4]=st(zlib.compress(T),b'/Filter 6 0 R');o[6]=b'/FlateDecode'
run('filter_indirect',o,'runs')
o=base(T);o[4]=st(zlib.compress(T),b'/Filter /FlateDecode /DecodeParms 6 0 R');o[6]=b'<< /Predictor 1 >>'
# truncated flate + two pages
big=b''.join(b'BT /F1 10 Tf 100 %d Td (L%d) Tj ET\n'%(700-i,i) for i in range(600))
z=zlib.compress(big)
o=base(T);o[2]=b'<< /Type /Pages /Kids [3 0 R 6 0 R] /Count 2 >>';o[6]=b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 7 0 R /Resources << /Font << /F1 5 0 R >> >> >>';o[7]=st(z[:len(z)//2],b'/Filter /FlateDecode')
run('flate_truncated_page2',o,'text')
# chars outside BT
run('tj_outside_bt',base(b'/F1 10 Tf 1 0 0 1 100 700 Tm (NoBT) Tj'),'runs')
# NUL whitespace
run('nul_ws',base(b'BT\x00/F1 10 Tf\x00 100 700 Td (Nul) Tj\x00ET'),'runs')
run('number_E',base(b'BT /F1 10 Tf 100 700 Td (A) Tj 0ET BT /F1 10 Tf 200 700 Td (B) Tj ET'),'runs')
# Symbol built-in
run('symbol',base(b'BT /F1 10 Tf 100 700 Td (abc) Tj ET',font=b'<< /Type /Font /Subtype /Type1 /BaseFont /Symbol >>'),'runs')
# Type3 FontMatrix
run('type3',base(b'BT /F1 10 Tf 100 700 Td (AA) Tj ET',font=b'<< /Type /Font /Subtype /Type3 /FontBBox [0 0 100 100] /FontMatrix [0.01 0 0 0.01 0 0] /FirstChar 65 /LastChar 65 /Widths [100] /Encoding << /Differences [65 /A] >> /CharProcs << >> >>'),'runs')
# Tw on nonspace CID/simple
TU=st(b'/CIDInit begincmap 1 beginbfchar <0003> <0020> endbfchar endcmap')
run('tw_cid',base(b'BT /F1 10 Tf 20 Tw 100 700 Td (\000\003\000A) Tj ET',font=b'<< /Type /Font /Subtype /Type0 /BaseFont /X /Encoding /Identity-H /DescendantFonts [7 0 R] /ToUnicode 6 0 R >>',extra={6:TU,7:b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /X /DW 0 >>'}),'runs')
# Info/Outline encodings
o=base(T);o[6]=b'<< /Title <FEFF00480069> /Author (Caf\351) >>'
run('info_utf16',o,'info',trailer=b'/Info 6 0 R ')
# Parent self cycle
o=base(T+b'/Im1 Do',res=b'/Font << /F1 5 0 R >> /XObject << /Im1 8 0 R >>',extra={8:st(b'\x00'*4,b'/Type /XObject /Subtype /Image /Width 2 /Height 2 /BitsPerComponent 8 /ColorSpace /DeviceGray')})
o[3]=o[3].replace(b'/Parent 2 0 R',b'/Parent 3 0 R')
run('parent_cycle',o,'tables',limit=6)
# nested arrays lopdf
o=base(T);o[6]=b'['*2000000+b']'*2000000
run('nested_arrays',o,'info',limit=10)
o=base(T);o[6]=b'<</A '*300000+b'1'+b'>>'*300000; 
run('nested_dicts',o,'info',limit=10)
# >32 forms
form=b'BT /F1 10 Tf 10 10 Td (Cell) Tj ET'
ex={6:st(form,b'/Type /XObject /Subtype /Form /BBox [0 0 99 99]')}
run('forms_33plus',base(b''.join(b'q 1 0 0 1 %d 0 cm /X Do Q\n'%i for i in range(40)),res=b'/Font << /F1 5 0 R >> /XObject << /X 6 0 R >>',extra=ex),'runs')
# wrong xobject soft match
fa=st(b'BT /F1 10 Tf 10 10 Td (WRONG) Tj ET',b'/Type /XObject /Subtype /Form /BBox [0 0 99 99]')
run('softmatch',base(b'/Im1 Do',res=b'/Font << /F1 5 0 R >> /XObject << /AIm1 6 0 R >>',extra={6:fa}),'runs')
# >200:1 valid content -> doc fail
rep=b'BT /F1 10 Tf 100 700 Td '+b'(x) Tj '*200000+b'ET'
o=base(T);o[4]=st(zlib.compress(rep),b'/Filter /FlateDecode')
run('legit_ratio',o,'text')
# token amp uncompressed
o=base(b'['*100_000_000)
run('token_amp100M',o,'text',limit=60)
# font clone dos uncompressed
m=b'/CIDInit begincmap 100 beginbfrange '+b''.join(b'<%04x><%04x><4e00> '%(i*256,i*256+255) for i in range(200))+b'endbfrange endcmap'
c=b'BT /F1 10 Tf 100 700 Td '+b'(x) Tj '*50000+b'ET'
run('font_clone_dos_50kTj_51kmap',base(c,font=b'<< /Type /Font /Subtype /Type0 /BaseFont /A /Encoding /Identity-H /DescendantFonts [7 0 R] /ToUnicode 6 0 R >>',extra={6:st(m),7:b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /A >>'}),'text',limit=40)
# repeated charge: 300 pages share 1MB ToUnicode
tu=b'/CIDInit begincmap 1 beginbfchar <41> <0041> endbfchar endcmap'+b' '*1_000_000
o={1:b'<< /Type /Catalog /Pages 2 0 R >>',4:st(T),5:b'<< /Type /Font /Subtype /TrueType /BaseFont /A /ToUnicode 6 0 R >>',6:st(tu)}
kids=[];n=10
for i in range(300):
    kids.append(b'%d 0 R'%(n+i)); o[n+i]=b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>'
o[2]=b'<< /Type /Pages /Kids ['+b' '.join(kids)+b'] /Count 300 >>'
run('budget_recharge',o,'text',limit=40)
