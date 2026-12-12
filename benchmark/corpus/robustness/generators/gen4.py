import sys
src=open(sys.argv[3]).read(); exec(src.split("t=sys.argv[2]")[0])
T=b'BT /F1 10 Tf 100 700 Td (Hello) Tj ET\n'
ex={6:st(b'0 0 m 1 1 l S',b'/Type /XObject /Subtype /Form /BBox [0 0 9 9] /Resources 7 0 R'),7:b'<< /XObject << /Fm1 6 0 R >> >>',8:st(b'\x00'*4,b'/Type /XObject /Subtype /Image /Width 2 /Height 2 /BitsPerComponent 8 /ColorSpace /DeviceGray')}
p=f'{S}/poc/raster_cycle.pdf';open(p,'wb').write(pdf(base(T+b'/Im1 Do',res=b'/Font << /F1 5 0 R >> /XObject << /Fm1 6 0 R /Im1 8 0 R >>',extra=ex)))
r=subprocess.run([S+'/h/target/release/tb',p],capture_output=True);print('raster_cycle rc',r.returncode,r.stdout[:80],r.stderr[:160])
o=base(T);o[1]=b'<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [20 0 R] >> >>'
for i in range(30): o[20+i]=b'<< /T (a) /Kids [%d 0 R %d 0 R] >>'%(21+i,21+i)
o[50]=b'<< /T (b) /FT /Tx >>'
run('acro_dag',o,'tables',limit=8)
