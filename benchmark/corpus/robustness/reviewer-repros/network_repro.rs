use super::*;
use crate::options::{TableOptions, TablePreset};
use pdfparser_ir::{Matrix3x2, Rect, TextRun};
fn r(text:&str,x0:f32,y:f32)->TextRun{ TextRun{text:text.into(),bbox:Rect{x0,y0:y,x1:x0+(text.chars().count() as f32)*4.0,y1:y+8.0},transform:Matrix3x2::identity(),font_name:None,font_size:8.0,mapping_confidence:1.0,metrics_confidence:1.0,mcid:None,invisible:false,from_actual_text:false} }
fn dump(ts:&[crate::types::Table]){ println!("tables={}",ts.len()); for t in ts { println!(" {}x{} notes={:?}",t.rows,t.cols,t.notes); let mut g=vec![vec![String::new();t.cols as usize];t.rows as usize]; for c in &t.cells {g[c.row as usize][c.col as usize]=c.text.clone();} for row in g {println!("   {:?}",row);} } }
fn opts()->TableOptions{TableOptions::from_preset(TablePreset::Auto)}
fn row(y:f32,c:&[&str])->Vec<TextRun>{ c.iter().enumerate().filter(|(_,t)|!t.is_empty()).map(|(i,t)|r(t,50.0+(i as f32)*120.0,y)).collect() }
#[test] fn n1_single_run_rows_dropped(){
    let mut runs=vec![]; let mut y=700.0;
    let rows:Vec<Vec<&str>>=vec![vec!["Name","Q1","Q2"],vec!["Alpha","10","20"],vec!["Manufacturing"],vec!["Beta","30","40"],vec!["Gamma","50","60"],vec!["Long wrapped label"],vec!["continues here"],vec!["Delta","70","80"],vec!["Epsilon","90","100"]];
    for rw in rows { runs.extend(row(y,&rw)); y-=12.0; }
    dump(&detect_network_tables(0,&runs,&opts()));
}
#[test] fn n2_caption_drop(){
    let mut runs=vec![]; let mut y=700.0;
    let rows:Vec<Vec<&str>>=vec![vec!["Country","GDP (US$ billion)","Year"],vec!["Stable fund","10","2020"],vec!["India","30","2021"],vec!["France","50","2022"],vec!["Peru","70","2023"],vec!["Chile","71","2023"],vec!["Kenya","72","2023"],vec!["Ghana","73","2023"]];
    for rw in rows { runs.extend(row(y,&rw)); y-=12.0; }
    dump(&detect_network_tables(0,&runs,&opts()));
}
#[test] fn n3_camel(){
    let mut runs=vec![]; let mut y=700.0;
    let rows:Vec<Vec<&str>>=vec![vec!["Brand","","Sales","Year"],vec!["McDonald","","10","2020"],vec!["MacArthur","","30","2021"],vec!["PayPal","","50","2022"],vec!["Peru","Lima","70","2023"],vec!["Chile","Tome","71","2023"]];
    for rw in rows { runs.extend(row(y,&rw)); y-=12.0; }
    dump(&detect_network_tables(0,&runs,&opts()));
}
#[test] fn n4_glued(){
    for s in ["1Revenue12.3445.6778.90","Acme48.11-3.2640.45","5Plan6.25-1.5"] { let mut row=vec![String::new();5]; fill_row_glued_tabular(s,&mut row); println!("{s:?} -> {row:?}"); }
    println!("glued FP: {} {} {}", looks_glued_tabular("Order ABC1234567"), looks_glued_tabular("Suite B12 Zip 94105"), looks_nipa_section_header("Prepared by:"));
    println!("{:?} {:?}", split_glued_header_label("McDonald"), split_glued_header_label("JavaScript"));
}
