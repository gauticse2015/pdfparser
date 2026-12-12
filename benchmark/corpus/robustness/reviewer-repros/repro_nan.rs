use pdfparser::*;
fn pdf(content:&str)->Vec<u8>{
 let mut o=Vec::new(); o.extend_from_slice(b"%PDF-1.4\n"); let mut off=vec![];
 let objs=vec![
 "<< /Type /Catalog /Pages 2 0 R >>".to_string(),
 "<< /Type /Pages /Kids [3 0 R] /Count 1 >>".to_string(),
 "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>".to_string(),
 format!("<< /Length {} >>\nstream\n{}\nendstream",content.len(),content),
 "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>".to_string()];
 for (i,b) in objs.iter().enumerate(){off.push(o.len()); o.extend_from_slice(format!("{} 0 obj\n{}\nendobj\n",i+1,b).as_bytes());}
 let x=o.len(); o.extend_from_slice(format!("xref\n0 {}\n0000000000 65535 f \n",objs.len()+1).as_bytes());
 for f in off {o.extend_from_slice(format!("{:010} 00000 n \n",f).as_bytes());}
 o.extend_from_slice(format!("trailer\n<< /Size {} /Root 1 0 R >>\nstartxref\n{}\n%%EOF\n",objs.len()+1,x).as_bytes()); o
}
#[test] fn nan_pdf(){
 let mut c=String::from("BT /F1 10 Tf\n");
 for i in 0..600 { if i%3==0 { c.push_str("1e39 0 0 1 0 0 Tm (abc) Tj\n"); } else { c.push_str(&format!("1 0 0 1 {} {} Tm (a{} b) Tj\n",(i*37)%500+20,(i*13)%700+20,i)); } }
 c.push_str("ET\n");
 let doc=Document::from_bytes(&pdf(&c),OpenOptions::default()).unwrap();
 let to=TableOptions::from_preset(TablePreset::Auto);
 let r=doc.tables(&TextOptions::default(),&to);
 println!("tables: {:?}", r.map(|v|(v.0.len(),v.1.len())));
}
#[test] fn nan_pdf2(){
 for (a,n) in [(3,600),(2,1000),(5,300),(4,120),(3,2000)] {
 let mut c=String::from("BT /F1 10 Tf\n");
 for i in 0..n { if i%a==0 { c.push_str(&format!("1e39 1e39 1e39 1e39 {} {} Tm (ab{}) Tj\n",i,i,i)); } else { c.push_str(&format!("1 0 0 1 {} {} Tm (a{} b) Tj\n",(i*37)%500+20,(i*13)%700+20,i)); } }
 c.push_str("ET\n");
 let bytes=pdf(&c);
 let res=std::panic::catch_unwind(||{
   let doc=Document::from_bytes(&bytes,OpenOptions::default()).unwrap();
   let to=TableOptions::from_preset(TablePreset::Auto);
   doc.tables(&TextOptions::default(),&to).map(|v|(v.0.len(),v.1.len())).ok()
 });
 println!("a={a} n={n} tables_ok={} {:?}",res.is_ok(),res.ok());
 }
}
#[test] fn nan_pdf3(){
 let mut c=String::from("BT /F1 10 Tf\n");
 for i in 0..300 { if i%3==0 { c.push_str(&format!("1e39 1e39 1e39 1e39 {} {} Tm (ab{}) Tj\n",i,i,i)); } else { c.push_str(&format!("1 0 0 1 {} {} Tm (a{} b) Tj\n",(i*37)%500+20,(i*13)%700+20,i)); } }
 c.push_str("ET\n");
 let doc=Document::from_bytes(&pdf(&c),OpenOptions::default()).unwrap();
 let runs=doc.page(0).unwrap().text_runs(&TextOptions::default()).unwrap();
 let nan=runs.iter().filter(|r|r.bbox.x0.is_nan()||r.bbox.y0.is_nan()||r.bbox.x1.is_nan()||r.bbox.y1.is_nan()).count();
 let inf=runs.iter().filter(|r|r.bbox.x0.is_infinite()||r.bbox.x1.is_infinite()||r.bbox.y1.is_infinite()).count();
 let sample:Vec<_>=runs.iter().filter(|r|r.text.starts_with("ab")).take(2).map(|r|(r.text.clone(),r.bbox)).collect();
 println!("runs={} nan={} inf={} sample={:?}",runs.len(),nan,inf,sample);
}
