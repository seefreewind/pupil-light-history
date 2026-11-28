import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool';
const v=path.resolve(import.meta.dirname,'..');
const v2=path.resolve(v,'../Building_and_Environment_V2');
const main=JSON.parse(await fs.readFile(path.join(v,'figure_source_data/main_workbook_data.json'),'utf8'));
const supp=JSON.parse(await fs.readFile(path.join(v2,'results/workbook_data.json'),'utf8'));
const audit=[];
for (const [kind,data] of [['Main',main],['Supplementary',supp]]) {
 const wb=Workbook.create();
 for (const item of data) {
  const s=wb.worksheets.add(item.name); s.showGridLines=false;
  const nr=item.rows.length,nc=item.columns.length;
  const all=s.getRangeByIndexes(0,0,nr+10,nc);
  all.format.font={name:'Arial',size:10,color:'#222222'};all.format.rowHeight=24;
  s.getRange('A1').values=[[item.title]];s.getRange('A1').format.font={name:'Arial',size:14,bold:true,color:'#222222'};
  s.getRange('A2').values=[['Units: '+item.unit]];
  s.getRange('A3').values=[['Analysis: '+item.stage]];
  s.getRange('A4').values=[['Source: '+item.source]];
  s.getRange('A5').values=[['Uncertainty / interpretation: '+item.uncertainty]];
  s.getRange('A6').values=[['Archived numerical values retained. No model fitting, resampling or new inference in this revision.']];
  for (let row=1;row<=6;row++) {
   s.getRangeByIndexes(row-1,0,1,Math.min(nc,8)).merge();
   s.getRangeByIndexes(row-1,0,1,Math.min(nc,8)).format.wrapText=true;
  }
  s.getRange('A1').format.rowHeight=40;
  s.getRange('A5').format.rowHeight=92;
  s.getRange('A2:A6').format.font={name:'Arial',size:9,color:'#555555'};
  const header=s.getRangeByIndexes(7,0,1,nc);header.values=[item.columns];header.format.fill='#E8F0F3';header.format.font={name:'Arial',size:10,bold:true,color:'#222222'};header.format.wrapText=true;header.format.rowHeight=44;
  const body=s.getRangeByIndexes(8,0,nr,nc);body.values=item.rows;body.setNumberFormat('0.000000000000000');
  item.columns.forEach((c,j)=>{
   const col=s.getRangeByIndexes(7,j,nr+1,1);col.format.columnWidth=j===0?34:Math.max(18,Math.min(40,c.length+4));
   const numeric=item.rows.some(r=>typeof r[j]==='number');
   s.getRangeByIndexes(8,j,nr,1).format.horizontalAlignment=numeric?'right':'left';
   if (/^(participants|observations|pairs|rows|seed|attempted|successful|failed|age|improved|zero|worsened|positive|negative|nonpositive)(_|$)/.test(c))s.getRangeByIndexes(8,j,nr,1).setNumberFormat('0');
  });
  s.freezePanes.freezeRows(8);s.freezePanes.freezeColumns(1);
  const definitions='Model definitions: all include age. M0: current mEDI; MH: arithmetic historical mean; M1: M0 plus geometric-history contrast D6; MHgeo: geometric historical mean; M1arith: M0 plus arithmetic-history contrast. P0/PH/P1 are corresponding photopic models (PH uses geometric history). Bounded: public age-corrected current-mEDI model. C30/C60 compare history windows on identical 9,338 points; D0/D1 add elapsed time to M0/M1. MAE averages participants equally; A minus B is positive when B has lower error. Signed directional errors are observed minus predicted; gap is brightening minus dimming. Original 30-second directional evaluation: 9,667 points. Fallback sets: 10,082 total, 9,338 complete and 744 incomplete. Directional participant/pair denominators are given by specification. Area is derived from the same diameters, not independent validation. Archived units, interval type and source are specified above and in the data columns.';
  const note=s.getRangeByIndexes(nr+10,0,1,Math.min(nc,8));note.merge();note.values=[[definitions]];note.format.wrapText=true;note.format.rowHeight=150;note.format.font={name:'Arial',size:9,color:'#555555'};
  const preview=await wb.render({sheetName:item.name,range:`A8:${String.fromCharCode(64+Math.min(7,nc))}${Math.min(nr+8,17)}`,scale:1.3,format:'png'});
  await fs.writeFile(path.join(v,'qa',`workbook_${kind}_${item.name}.png`),new Uint8Array(await preview.arrayBuffer()));
  audit.push({kind,sheet:item.name,rows:nr,columns:nc,source:item.source,inspection:await wb.inspect({kind:'region',sheetId:item.name,range:'A8:G12',maxChars:1000,tableMaxRows:4,tableMaxCols:7})});
 }
 wb.recalculate();
 const file=await SpreadsheetFile.exportXlsx(wb);await file.save(path.join(v,`BENV_V5_${kind}_Tables.xlsx`));
}
await fs.writeFile(path.join(v,'qa/WORKBOOK_INSPECTION.json'),JSON.stringify(audit,null,2));
await fs.writeFile(path.join(v,'figure_source_data/supplementary_workbook_data.json'),JSON.stringify(supp,null,2));
console.log('Created 3 main-table sheets and 13 supplementary sheets; original numeric values retained.');
