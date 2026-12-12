use super::*;
use super::cells::*;
use crate::options::{TableOptions, TablePreset};
use crate::types::Table;
use pdfparser_content::RuleSegment;
use pdfparser_ir::{Matrix3x2, Rect, TextRun};

fn r(text: &str, x0: f32, y0: f32, x1: f32, y1: f32) -> TextRun {
    TextRun { text: text.into(), bbox: Rect { x0, y0, x1, y1 }, transform: Matrix3x2::identity(), font_name: None,
        font_size: 8.0, mapping_confidence: 1.0, metrics_confidence: 1.0, mcid: None, invisible: false, from_actual_text: false }
}
fn h(y: f32, x0: f32, x1: f32) -> RuleSegment { RuleSegment { x0, y0: y, x1, y1: y } }
fn v(x: f32, y0: f32, y1: f32) -> RuleSegment { RuleSegment { x0: x, y0, x1: x, y1 } }
fn auto() -> TableOptions { TableOptions::from_preset(TablePreset::Auto) }
fn dump(ts: &[Table]) {
    println!("tables={}", ts.len());
    for t in ts {
        println!(" {}x{} bbox=({:.0},{:.0},{:.0},{:.0}) notes={:?} edge={:.2} conf={:.2}", t.rows, t.cols, t.bbox.x0,t.bbox.y0,t.bbox.x1,t.bbox.y1,t.notes,t.edge_score,t.confidence);
        for c in &t.cells { if !c.text.is_empty() || c.rowspan>1 || c.colspan>1 { println!("   r{} c{} rs{} cs{} {:?}", c.row,c.col,c.rowspan,c.colspan,c.text);} }
    }
}
fn grid_rules(xs:&[f32], ys:&[f32]) -> Vec<RuleSegment> {
    let mut o=vec![]; let (x0,x1)=(xs[0],*xs.last().unwrap()); let (y0,y1)=(*ys.last().unwrap(),ys[0]);
    for &y in ys {o.push(h(y,x0,x1));} for &x in xs {o.push(v(x,y0,y1));} o
}
fn cell_run(t:&str,x:f32,ytop:f32)->TextRun{ r(t,x+4.0,ytop-14.0,x+4.0+ (t.len() as f32)*4.0,ytop-6.0) }

// R1: colspan row whose short text has digit tokens: tokens beyond the first go to inactive slots and vanish
#[test] fn r1_path_a_inactive_loss() {
    let xs=[100.0,200.0,300.0,400.0]; let ys=[400.0,380.0,360.0,340.0,320.0];
    let mut rules=vec![];
    for &y in &ys {rules.push(h(y,100.0,400.0));}
    rules.push(v(100.0,320.0,400.0)); rules.push(v(400.0,320.0,400.0));
    // interior V's skip row 360..340 (spanning row)
    for &x in &xs[1..3] { rules.push(v(x,360.0,400.0)); rules.push(v(x,320.0,340.0)); }
    let mut runs=vec![];
    for &yt in &[400.0,380.0,340.0] { for &x in &xs[..3] { runs.push(cell_run("abc",x,yt)); } }
    runs.push(cell_run("12 34 56",100.0,360.0));
    let t=detect_ruled_tables(0,&runs,&rules,&auto(),&[]); dump(&t);
}
// R2: ordinary labels split by path B
#[test] fn r2_path_b_label_split() {
    let xs=[100.0,200.0,300.0,400.0]; let ys=[400.0,380.0,360.0,340.0,320.0];
    let rules=grid_rules(&xs,&ys);
    let runs=vec![cell_run("Item",100.0,400.0),cell_run("Unit",200.0,400.0),cell_run("Note",300.0,400.0),
      cell_run("Line 12",100.0,380.0),cell_run("x",300.0,380.0),
      cell_run("12 Jan 2024",100.0,360.0),
      cell_run("Route 66",100.0,340.0),cell_run("ok",300.0,340.0)];
    let t=detect_ruled_tables(0,&runs,&rules,&auto(),&[]); dump(&t);
}
// R3: stub labels outside frame
#[test] fn r3_exterior_stub_rowspan() {
    let xs=[100.0,200.0,300.0,400.0]; let ys=[400.0,380.0,360.0,340.0,320.0,300.0];
    let rules=grid_rules(&xs,&ys);
    let mut runs=vec![];
    for (i,&yt) in ys[..5].iter().enumerate() { runs.push(cell_run(&format!("L{i}"),50.0,yt)); for &x in &xs[..3] { runs.push(cell_run(&format!("{}",(i+1)*10),x,yt)); } }
    let t=detect_ruled_tables(0,&runs,&rules,&auto(),&[]); dump(&t);
}
// R4: two side by side ruled tables
#[test] fn r4_side_by_side() {
    let ys=[400.0,380.0,360.0,340.0,320.0,300.0];
    let a=[50.0,110.0,170.0,230.0]; let b=[280.0,340.0,400.0,460.0];
    let mut rules=grid_rules(&a,&ys); rules.extend(grid_rules(&b,&ys));
    let mut runs=vec![];
    for (i,&yt) in ys[..5].iter().enumerate() { for &x in &a[..3] { runs.push(cell_run(&format!("A{i}"),x,yt)); } for &x in &b[..3] { runs.push(cell_run(&format!("B{i}"),x,yt)); } }
    let t=detect_ruled_tables(0,&runs,&rules,&auto(),&[]); dump(&t);
}
// R5/R6 direct assign
#[test] fn r5_multirow_token_split() {
    let cells=vec![Rect{x0:0.,y0:100.,x1:50.,y1:120.},Rect{x0:50.,y0:100.,x1:100.,y1:120.},Rect{x0:100.,y0:100.,x1:150.,y1:120.},
                   Rect{x0:0.,y0:80.,x1:50.,y1:100.},Rect{x0:50.,y0:80.,x1:100.,y1:100.},Rect{x0:100.,y0:80.,x1:150.,y1:100.}];
    // cy=100.5 within pad of shared edge; run spans 3 cols, tokens =3
    let runs=vec![r("10 20 30",5.,96.5,145.,104.5)];
    println!("{:?}", crate::geom::assign_runs_exclusive(&runs,&cells));
}
#[test] fn r6_overflow_drop() {
    let cells=vec![Rect{x0:100.,y0:100.,x1:150.,y1:120.},Rect{x0:150.,y0:100.,x1:200.,y1:120.}];
    let runs=vec![r("Very long overflowing label",20.,105.,110.,115.)];
    println!("{:?}", crate::geom::assign_runs_exclusive(&runs,&cells));
}
// R7 suppress no-op
#[test] fn r7_suppress_noop() {
    let mut runs=vec![]; let mut rules=vec![];
    for i in 0..10 { let y0=300.0-(i as f32)*12.0; runs.push(r("underlined text here",50.,y0,250.,y0+8.)); rules.push(h(y0,50.,250.)); }
    let out=joints::suppress_text_baseline_h_rules(&rules,&runs,1.0);
    println!("in={} out={}",rules.len(),out.len());
}
// R8 blank logo flips used_raster
#[test] fn r8_blank_logo_changes_grid() {
    let xs=[100.0,200.0,300.0,400.0]; let ys=[400.0,380.0,360.0,340.0,320.0,300.0];
    let mut rules=vec![];
    for &y in &ys {rules.push(h(y,100.0,400.0));}
    rules.push(v(100.0,300.0,400.0)); rules.push(v(400.0,300.0,400.0)); rules.push(v(200.0,300.0,400.0));
    rules.push(v(300.0,380.0,400.0)); // short phantom tick: span 20% < 0.40 ; > 0.15
    let mut runs=vec![];
    for &yt in &ys[..5] { for &x in &xs[..3] { runs.push(cell_run("ab",x,yt)); } }
    let mut o=auto(); o.advanced.lattice_text_densify=false;
    let a=detect_ruled_tables(0,&runs,&rules,&o,&[]);
    let logo=crate::raster::RasterPage{width:50,height:50,pixels:vec![255;2500],scale_x:1.0,scale_y:1.0,origin_x:500.0,origin_y:700.0,y_down_pixels:true};
    let b=detect_ruled_tables(0,&runs,&rules,&o,&[logo]);
    println!("no image:"); dump(&a); println!("blank 50x50 logo far away:"); dump(&b);
}
// R11 footer strip & tokenize
#[test] fn r11_footer() {
    let xs=[100.0,200.0,300.0,400.0]; let ys=[400.0,380.0,360.0,340.0,320.0];
    let rules=grid_rules(&xs,&ys);
    let mut runs=vec![];
    for (i,t) in ["Item","Description","Amount"].iter().enumerate(){runs.push(cell_run(t,xs[i],400.0));}
    for (yt,a,b,c) in [(380.0,"Rent","Office","100"),(360.0,"Power","Office","50")] {runs.push(cell_run(a,100.0,yt));runs.push(cell_run(b,200.0,yt));runs.push(cell_run(c,300.0,yt));}
    runs.push(cell_run("Total",100.0,340.0)); runs.push(cell_run("150",300.0,340.0));
    let t=detect_ruled_tables(0,&runs,&rules,&auto(),&[]); dump(&t);
}
#[test] fn r12_tok() {
  for s in ["1,000,000-2,000,000","804,006671,330USD","1. 200 300","20102015","1.2345.6","12 Jan 2024"] { println!("{s:?} -> {:?}", tokenize_cell(s)); }
  for s in ["Section 12 of the Act","Low-income Less than 50","Form 1040 instructions"] { println!("{s:?} -> {:?}", split_label_threshold(s)); }
}
// R10 NaN
#[test] fn r10_nan_sort() {
    let mut runs=vec![];
    for i in 0..200 { let x=if i%3==0 {f32::NAN} else {(200-i) as f32}; let y=if i%5==0 {f32::NAN} else {(i*7%50) as f32}; runs.push(r("abc 1",x,y,x+5.,y+5.)); }
    let res=std::panic::catch_unwind(||{ crate::geom::band_runs(&runs,1.0).len() });
    println!("band_runs nan result ok={}",res.is_ok());
}
// R14 scrub cap
#[test] fn r14_scrub_cap() {
    let xs=[100.0,200.0,300.0,400.0]; let ys=[400.0,380.0,360.0,340.0,320.0];
    let rules=grid_rules(&xs,&ys);
    let mut pages=vec![];
    for p in 0..20u32 { let mut runs=vec![]; for (i,t) in ["Name","Qty","Year"].iter().enumerate(){runs.push(cell_run(t,xs[i],400.0));}
      for &yt in &ys[1..4]{ runs.push(cell_run(&format!("Row{p}"),100.0,yt)); runs.push(cell_run("12",200.0,yt)); runs.push(cell_run("2020",300.0,yt)); } pages.push(runs);}
    let refs:Vec<(u32,&[TextRun],&[RuleSegment],&[crate::raster::RasterPage])>=pages.iter().enumerate().map(|(i,r)|(i as u32,r.as_slice(),rules.as_slice(),&[][..])).collect();
    let mut o=auto(); o.stitch_multipage=false;
    let hs=vec![792.0;20];
    let (pt,log)=crate::orchestrator::detect_tables_document_with_raster(&refs,&hs,&o);
    println!("per_page_sum={} logical={} pages_in_logical={:?}",pt.iter().map(|v|v.len()).sum::<usize>(),log.len(),log.iter().map(|t|t.page).collect::<Vec<_>>());
}

#[test] fn s3_stub_wide() {
    let xs=[100.0,160.0,220.0,280.0,340.0,400.0]; let ys=[400.0,380.0,360.0,340.0,320.0,300.0];
    let rules=grid_rules(&xs,&ys);
    let mut runs=vec![];
    for (i,&yt) in ys[..5].iter().enumerate() { runs.push(cell_run(&format!("L{i}"),50.0,yt)); for &x in &xs[..5] { runs.push(cell_run(&format!("{}",(i+1)*10),x,yt)); } }
    let t=detect_ruled_tables(0,&runs,&rules,&auto(),&[]); dump(&t);
}
#[test] fn s4_side_wide() {
    let ys=[400.0,380.0,360.0,340.0,320.0,300.0];
    let a=[50.0,90.0,130.0,170.0,210.0,250.0]; let b=[300.0,340.0,380.0,420.0,460.0,500.0];
    let mut rules=grid_rules(&a,&ys); rules.extend(grid_rules(&b,&ys));
    let mut runs=vec![];
    for (i,&yt) in ys[..5].iter().enumerate() { for &x in &a[..5] { runs.push(cell_run(&format!("A{i}"),x,yt)); } for &x in &b[..5] { runs.push(cell_run(&format!("B{i}"),x,yt)); } }
    let t=detect_ruled_tables(0,&runs,&rules,&auto(),&[]); dump(&t);
}
#[test] fn s5_multirow() {
    let cells=vec![Rect{x0:0.,y0:100.,x1:50.,y1:120.},Rect{x0:50.,y0:100.,x1:100.,y1:120.},Rect{x0:100.,y0:100.,x1:150.,y1:120.},
                   Rect{x0:0.,y0:80.,x1:50.,y1:100.},Rect{x0:50.,y0:80.,x1:100.,y1:100.},Rect{x0:100.,y0:80.,x1:150.,y1:100.}];
    println!("{:?}", crate::geom::assign_runs_exclusive(&[r("1 2 3 4 5 6",5.,96.5,145.,104.5)],&cells));
}
#[test] fn s14_scrub_low_digit() {
    use crate::orchestrator::detect_tables_document_with_raster as d;
    let xs=[100.0,200.0,300.0,400.0]; let ys=[400.0,380.0,360.0,340.0,320.0];
    let rules=grid_rules(&xs,&ys);
    let mut pages=vec![];
    for p in 0..20u32 { let mut runs=vec![]; for (i,t) in ["Name","Qty","City"].iter().enumerate(){runs.push(cell_run(t,xs[i],400.0));}
      for &yt in &ys[1..4]{ runs.push(cell_run(&format!("Row{p}"),100.0,yt)); runs.push(cell_run(if p%2==0 {"12 pcs"} else {"7"},200.0,yt)); runs.push(cell_run("Lyon",300.0,yt)); } pages.push(runs);}
    let refs:Vec<(u32,&[TextRun],&[RuleSegment],&[crate::raster::RasterPage])>=pages.iter().enumerate().map(|(i,r)|(i as u32,r.as_slice(),rules.as_slice(),&[][..])).collect();
    let mut o=auto(); o.stitch_multipage=false;
    let (pt,log)=d(&refs,&vec![792.0;20],&o);
    println!("per_page_sum={} logical={} pages={:?}",pt.iter().map(|v|v.len()).sum::<usize>(),log.len(),log.iter().map(|t|t.page).collect::<Vec<_>>());
}
#[test] fn s10_nan() {
    for n in [50usize,200,1000] {
      let mut runs=vec![];
      for i in 0..n { let x=if i%3==0 {f32::NAN} else {((n-i)*13%97) as f32}; let y=if i%5==0 {f32::NAN} else {(i*7%50) as f32}; runs.push(r("abc 1",x,y,x+5.,y+5.)); }
      let res=std::panic::catch_unwind(||{ crate::geom::band_runs(&runs,1.0).len() });
      let res2=std::panic::catch_unwind(||{ crate::detect_network_tables(0,&runs,&auto()).len() });
      let mut v:Vec<f32>=runs.iter().map(|r|r.bbox.x0).collect();
      let res3=std::panic::catch_unwind(move||{ crate::geom::cluster_coords(&v,1.0).len() });
      println!("n={n} band_runs_ok={} network_ok={} cluster_ok={}",res.is_ok(),res2.is_ok(),res3.is_ok());
    }
}
#[test] fn s11_footer_print() {
    let xs=[100.0,200.0,300.0,400.0]; let ys=[400.0,380.0,360.0,340.0,320.0];
    let rules=grid_rules(&xs,&ys);
    let mut runs=vec![];
    for (i,t) in ["Item","Description","Amount"].iter().enumerate(){runs.push(cell_run(t,xs[i],400.0));}
    for (yt,a,b,c) in [(380.0,"Rent","Office","100"),(360.0,"Power","Office","50")] {runs.push(cell_run(a,100.0,yt));runs.push(cell_run(b,200.0,yt));runs.push(cell_run(c,300.0,yt));}
    runs.push(cell_run("Total",100.0,340.0)); runs.push(cell_run("150",300.0,340.0));
    let t=detect_ruled_tables(0,&runs,&rules,&auto(),&[]); println!("rows={} notes={:?}",t[0].rows,t[0].notes);
}
