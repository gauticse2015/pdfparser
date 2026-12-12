use pdfparser_tables::*;
use pdfparser_content::RuleSegment;
use pdfparser_ir::{Matrix3x2,Rect,TextRun};
fn tr(text:&str,x0:f32,y0:f32,x1:f32,y1:f32)->TextRun{TextRun{text:text.into(),bbox:Rect{x0,y0,x1,y1},transform:Matrix3x2::identity(),font_name:None,font_size:10.0,mapping_confidence:1.0,metrics_confidence:1.0,mcid:None,invisible:false,from_actual_text:false}}
fn grid(x0:f32,ytop:f32,rows:u32,cols:u32,w:f32,h:f32,tag:&str,txt:&dyn Fn(u32,u32)->String,runs:&mut Vec<TextRun>,rules:&mut Vec<RuleSegment>){
 let x1=x0+cols as f32*w; let y0=ytop-rows as f32*h;
 for r in 0..=rows{let y=y0+r as f32*h;rules.push(RuleSegment{x0,y0:y,x1,y1:y});}
 for c in 0..=cols{let x=x0+c as f32*w;rules.push(RuleSegment{x0:x,y0,x1:x,y1:ytop});}
 for r in 0..rows{for c in 0..cols{let s=txt(r,c); if s.is_empty(){continue;}
  let cx=x0+c as f32*w+2.0; let cy=ytop-(r as f32+1.0)*h+2.0;
  let width=(s.chars().count() as f32*4.5).min(w-4.0);
  runs.push(tr(&s,cx,cy,cx+width,cy+8.0));}}
 let _=tag;
}
fn show(label:&str,t:&[Table]){println!("-- {label}: {} table(s)",t.len());for x in t{println!("   {:?} {}x{} conf={:.2} bbox=({:.0},{:.0},{:.0},{:.0}) notes={:?}",x.method,x.rows,x.cols,x.confidence,x.bbox.x0,x.bbox.y0,x.bbox.x1,x.bbox.y1,x.notes);}}
fn auto()->TableOptions{TableOptions::from_preset(TablePreset::Fast)}
fn data(r:u32,c:u32)->String{ if r==0{format!("Head{c}")}else if c==0{format!("Item{r}")}else{format!("{}",r*100+c)}}
fn run(label:&str,f:impl FnOnce(&mut Vec<TextRun>,&mut Vec<RuleSegment>)){let mut a=vec![];let mut b=vec![];f(&mut a,&mut b);show(label,&detect_tables_page(0,&a,&b,&auto()));}
fn cell(r:u32,c:u32,t:&str,x:f32,y:f32)->TableCell{TableCell{row:r,col:c,rowspan:1,colspan:1,bbox:Rect{x0:x,y0:y,x1:x+50.0,y1:y+12.0},text:t.into(),is_header:r==0,confidence:0.9}}
fn tab(page:u32,y1:f32,h:&[&str],rows:u32,x0:f32,base:u32)->Table{let cols=h.len() as u32;let mut cells=vec![];for (c,t) in h.iter().enumerate(){cells.push(cell(0,c as u32,t,x0+c as f32*50.0,y1-12.0));}
 for r in 1..rows{for c in 0..cols{cells.push(cell(r,c,&format!("{}",base+r*10+c),x0+c as f32*50.0,y1-12.0*(r as f32+1.0)));}}
 let mut t=Table::fixture(TableMethod::Lattice,rows,cols,cells,0.9);t.page=page;t.bbox=Rect{x0,y0:y1-12.0*rows as f32,x1:x0+cols as f32*50.0,y1};t.fill_rate=1.0;t.edge_score=0.9;t}

fn bl(rows:&[Vec<String>],a:&mut Vec<TextRun>){let xs=[60.,200.,300.,400.,500.];for (r,row) in rows.iter().enumerate(){let y=700.-r as f32*14.;for (c,t) in row.iter().enumerate(){let x=xs[c];a.push(tr(t,x,y,x+t.len() as f32*4.5,y+9.));}}}
fn main(){
 // split probes
 for (label,fill) in [("8row one text in each empty col",1u32),("10row one text",1)] { let rows=if label.starts_with('8'){8}else{10};
 run(label,|a,b|grid(50.,700.,rows,8,60.,18.,"",&|r,c|if (2..=4).contains(&c){ if r==(c-1)*fill {"x".into()}else{String::new()} }else{data(r,c)},a,b)); }
 run("split 9 cols: 2 data | 4 sparse | 3 data, wide gaps",|a,b|grid(30.,700.,10,9,60.,18.,"",&|r,c|if (2..=5).contains(&c){ if r==c {"n".into()}else{String::new()} }else{data(r,c)},a,b));
 // borderless tax phrase
 let mk=|label:&str|{let mut v=vec![vec!["Agency".to_string(),"Bureau".into(),"Program".into(),"Status".into(),"FY".into()]];for r in 0..10{v.push(vec![if r==4{label.to_string()}else{format!("Dept {r}")},format!("Bureau {r}"),format!("Prog {r}"),"Active".into(),format!("{}",2010+r)]);}v};
 for l in ["Internal Revenue","Treasury"]{let mut a=vec![];bl(&mk(l),&mut a);show(&format!("stream with {l}"),&detect_tables_page(0,&a,&[],&auto()));}
 // 3 stream tables prune: big + 2 small separated
 let mut a=vec![];for (top,n) in [(760.,24usize),(380.,6),(270.,6)]{let rows:Vec<Vec<String>>=(0..n).map(|r|(0..5).map(|c|if r==0{format!("Hdr{c}")}else{format!("{}",r*10+c)}).collect()).collect();for (r,row) in rows.iter().enumerate(){let y=top-r as f32*14.;for (c,t) in row.iter().enumerate(){let x=[60.,160.,260.,360.,460.][c];a.push(tr(t,x,y,x+t.len() as f32*5.,y+9.));}}}
 show("3 borderless tables",&detect_tables_page(0,&a,&[],&auto()));
 // NaN runs only
 let mut panics=0;for seed in 0..300u32{let mut a=vec![];let mut b=vec![];grid(50.,700.,8,5,80.,18.,"",&data,&mut a,&mut b);
  let mut x=seed.wrapping_mul(2654435761)|1;for i in 0..150{x^=x<<13;x^=x>>17;x^=x<<5;let px=(x%500) as f32;let py=((x>>9)%700) as f32;
   if x%2==0{a.push(tr("9",f32::NAN,f32::NAN,f32::NAN,f32::NAN));}else{a.push(tr("12",px,py,px+10.,py+8.));}let _=i;}
  if std::panic::catch_unwind(||detect_tables_page(0,&a,&b,&auto()).len()).is_err(){panics+=1;}
  let a2=a.clone(); if std::panic::catch_unwind(||detect_tables_page(0,&a2,&[],&auto()).len()).is_err(){panics+=1000;}
 }
 println!("NaN runs-only panics (rules grid + /1000 no rules) = {panics}");
}
