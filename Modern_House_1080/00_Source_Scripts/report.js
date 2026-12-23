const fs=require('fs'),{execSync}=require('child_process');let D;try{D=require('docx')}catch{D=require('/opt/node-tools/node_modules/docx')}
const {Document,Packer,Paragraph,TextRun,ImageRun,Table,TableRow,TableCell,WidthType,ShadingType,HeadingLevel,AlignmentType,LevelFormat,Footer,Header,PageNumber,BorderStyle,TableOfContents,PageBreak,VerticalAlign}=D
const J=JSON.parse(fs.readFileSync('report_data.json')),W=9360,INK='2B2F36',ACC='9A5A2E'
const p=(t,o={})=>new Paragraph({spacing:{after:o.after??140,line:290},alignment:o.al,keepNext:o.kn,children:(Array.isArray(t)?t:[t]).map(x=>typeof x==='string'?new TextRun({text:x,bold:o.b,color:o.c,size:o.s,italics:o.i}):x)})
const B=t=>new TextRun({text:t,bold:true}),HS=[],PG=fs.existsSync('/tmp/pages.json')?JSON.parse(fs.readFileSync('/tmp/pages.json')):{},h1=(t,br)=>{const id='s'+t[0];if(/^\d/.test(t))HS.push([t,id]);return new Paragraph({heading:HeadingLevel.HEADING_1,pageBreakBefore:!!br,children:[new D.Bookmark({id,children:[new TextRun(t)]})]})},h2=t=>new Paragraph({heading:HeadingLevel.HEADING_2,children:[new TextRun(t)]})
const li=t=>new Paragraph({numbering:{reference:'b',level:0},spacing:{after:80,line:280},children:(Array.isArray(t)?t:[t]).map(x=>typeof x==='string'?new TextRun(x):x)})
const dim=f=>{const b=fs.readFileSync(f);if(b[0]==0xff){let i=2;while(1){const m=b[i+1],l=b.readUInt16BE(i+2);if(m>=0xc0&&m<=0xc2)return[b.readUInt16BE(i+7),b.readUInt16BE(i+5)];i+=2+l}}return[b.readUInt32BE(16),b.readUInt32BE(20)]}
const img=(f,w,cap)=>{const[a,b]=dim(f);return[new Paragraph({alignment:AlignmentType.CENTER,keepNext:!!cap,spacing:{before:80,after:cap?50:120},children:[new ImageRun({type:f.endsWith('.jpg')?'jpg':'png',data:fs.readFileSync(f),transformation:{width:w,height:Math.round(w*b/a)},altText:{title:cap||'Render',description:cap||'Render',name:cap||'Render'}})]}),...(cap?[p(cap,{al:AlignmentType.CENTER,c:'666666',s:18,after:220})]:[])]}
const line={style:BorderStyle.SINGLE,size:4,color:'C9C5BE'},bd={top:line,bottom:line,left:{style:BorderStyle.NONE},right:{style:BorderStyle.NONE}}
const table=(head,rows,ws)=>new Table({width:{size:W,type:WidthType.DXA},columnWidths:ws,rows:[head,...rows].map((r,i)=>new TableRow({tableHeader:i==0,cantSplit:true,children:r.map((c,j)=>new TableCell({borders:bd,width:{size:ws[j],type:WidthType.DXA},verticalAlign:VerticalAlign.CENTER,shading:i==0?{type:ShadingType.CLEAR,fill:INK}:undefined,margins:{top:70,bottom:70,left:100,right:100},children:[new Paragraph({children:[new TextRun({text:c,size:20,bold:i==0,color:i==0?'FFFFFF':undefined})]})]}))}))})
const gap=()=>new Paragraph({spacing:{after:160},children:[]})
// JPEG copies keep the Word file small
const T='/tmp/rep_img';fs.mkdirSync(T,{recursive:true});const jp=f=>{const o=T+'/'+f.split('/').pop().replace('.png','.jpg');execSync(`python3 -c "from PIL import Image;im=Image.open('${f}').convert('RGB');im.thumbnail((1700,2000));im.save('${o}',quality=88)"`);return o}
const E='../10_Exterior_Renders/',I='../11_Interior_Renders/',A='../02_Architectural_Drawings/'
const style={default:{document:{run:{font:'Calibri',size:22,color:'2A2A2A'}},title:{run:{font:'Calibri',size:60,bold:true,color:INK},paragraph:{spacing:{before:0,after:80}}},heading1:{run:{font:'Calibri',size:34,bold:true,color:INK},paragraph:{spacing:{before:320,after:140},keepNext:true}},heading2:{run:{font:'Calibri',size:26,bold:true,color:ACC},paragraph:{spacing:{before:220,after:90},keepNext:true}}}}
const num={config:[{reference:'b',levels:[{level:0,format:LevelFormat.BULLET,text:'•',alignment:AlignmentType.LEFT,style:{paragraph:{indent:{left:420,hanging:240}}}}]}]}
const foot=new Footer({children:[new Paragraph({alignment:AlignmentType.CENTER,children:[new TextRun({text:'Conceptual design. Not for construction.   Page ',size:17,color:'777777'}),new TextRun({children:[PageNumber.CURRENT],size:17,color:'777777'})]})]})
const page={size:{width:12240,height:15840},margin:{top:1200,bottom:1100,left:1440,right:1440}}
const site=[['Plot length and width, all four sides','Assumed 30 ft x 36 ft'],['Road side, road width and road level','Assumed road on the 30 ft side'],['North direction','Not known'],['City, housing society or authority','Not known'],['Required setbacks and permitted height','Not known. Front and rear drawn at 3 ft'],['Buildings and walls on the neighbouring plots','Assumed built on both sides, so no side windows'],['Number of future floors','Assumed one more floor'],['Soil test: bearing capacity, soil type, water table','Not available'],['Earthquake zone and wind requirements','Depends on the city'],['Sewer, water, gas and electricity connection points','Not known'],['Budget and finish level','Not known']]
const pend=[['Site information','01_Site_Data','Owner and surveyor'],['Structural calculations and member sizes','03_Structural_Calculations','Soil report, city, approved plan'],['Footings and foundation drawings','04_Foundation_Design','Soil report'],['Reinforcement drawings and bar schedule','05_Steel_Reinforcement','Structural calculations'],['Concrete specification','06_Concrete_Specifications','Structural calculations'],['Electrical and plumbing drawings','07_Electrical, 08_Plumbing','Approved plan, service connections'],['Full quantities and cost in PKR (architectural quantities are started)','13_BOQ','All of the above, plus dated local rates']]
const kids=[
 new Paragraph({heading:HeadingLevel.TITLE,children:[new TextRun('Modern House 1080')]}),
 p('Single-storey house on a 30 ft x 36 ft plot, planned for a future first floor',{s:26,c:'555555',after:160}),
 ...img(jp(E+'03_Day_Front_Left.png'),624),
 p([B('Status: concept for owner approval. '),'Drawings revision P1, 23 December 2026. This is not a construction document. A local architect must review it, and a structural engineer must design the structure, before any work starts.']),
 table(['Item','Value'],[['Plot area','1080 sq ft (assumed 30 ft x 36 ft)'],['Covered area',`${J.area.covered} sq ft, plus ${J.area.porch} sq ft covered car porch`],['Open area',`${J.area.open} sq ft`],['Rooms','2 bedrooms, 2 attached baths, drawing room, lounge, kitchen with dining, stair, storage, laundry point'],['Plan checks passed',`${J.passed} of ${J.total}`]],[2700,6660]),
 'TOC',
 h1('1. Decisions needed from you',true),
 li([B('Approve or change the floor plan. '),'Structural, electrical and plumbing design all depend on it.']),
 li([B('Confirm the real plot sizes and the city. '),'A different plot shape or a larger setback will change the rooms.']),
 li([B('Order a soil test. '),'Footings and steel cannot be designed responsibly without it.']),
 h2('Site information still required'),table(['Information','Used in this concept'],site,[4900,4460]),
 h1('2. Floor plan',true),...img(jp(A+'Sheet_1.png'),620,'Sheet A-01. Ground floor plan'),
 new Paragraph({heading:HeadingLevel.HEADING_2,pageBreakBefore:true,children:[new TextRun('Room sizes')]}),p('Sizes are clear, measured between wall faces.',{kn:true}),table(['Space','Size (ft-in)','Sq ft','Size (m)'],J.rooms,[3300,2500,1160,2400]),
 h2('How the plan works'),
 li([B('Guest privacy. '),'Guests enter the drawing room directly from the front walk. They do not pass through the family area.']),
 li([B('Family entrance. '),'A second door leads from the car porch into a small lobby beside the stair.']),
 li([B('Future first floor. '),"The stair is built now, with 18 risers of 7 in, 10 in treads and 2'-10\" wide flights. It starts beside the family entrance, so an upper floor can be reached without crossing the rooms."]),
 li([B('Storage and laundry. '),'There is a store under the stair, a cupboard in the dressing lobby, and a covered washing machine point in the rear yard.']),
 h2('Daylight and ventilation'),p('Both long sides are assumed to touch neighbouring plots, so windows face the front, the rear yard and a small open-to-sky shaft.',{kn:true}),
 table(['Room','Window area (sq ft)','Share of floor area'],J.light,[4200,2580,2580]),gap(),
 p('The lounge also borrows light from the stair window and the open kitchen.'),
 h2('Compromises on a plot this size'),
 li('The dining table seats three. A table for six would need the lounge or kitchen to be redesigned.'),
 li('There is no separate guest toilet. Guests would use Bath 2 through Bedroom 2.'),
 li('Bedrooms are about 10 ft x 10 ft, which fits a 5 ft wide bed and a wardrobe but little more.'),
 li('The front and rear open strips are 3 ft. If your authority asks for more, the rooms must shrink.'),
 li('Escape: there are two street-side exits. Both bedrooms have windows, but the rear yard is walled and has no exit to the street.'),
 h1('3. Roof, elevation and openings',true),...img(jp(A+'Sheet_3.png'),500,'Sheet A-03. Front elevation and opening schedule'),
 ...img(jp(A+'Sheet_2.png'),470,'Sheet A-02. Roof plan'),
 h2('Door and window schedule'),table(['Tag','Location','Width','Height','Sill'],J.sch,[900,4260,1400,1400,1400]),gap(),p('W1 has a second light above it, 6\'-6" high, in the stair tower.'),
 h1('4. Exterior design',true),
 p('A charcoal stone stair tower stands between two white horizontal forms, the car porch and the drawing room. Timber-look panels, battens and gates add warmth.'),
 table(['Element','Proposed finish'],[['Main walls','White weather-resistant exterior paint on plaster'],['Stair tower, piers, front wall','Charcoal stone cladding'],['Panels, battens, porch ceiling, gate slats','Timber-look aluminium or composite'],['Windows','Black aluminium frames'],['Gates and railings','Black steel; glass guards on the front roof edge'],['Lighting','Warm LED strips, downlights and wall lights'],['Porch and walk','Grey pavers']],[3900,5460]),
 ...img(jp(E+'01_Day_Front_Elevation.png'),624,'Front elevation, day'),...img(jp(E+'02_Night_Front_Elevation.png'),624,'Front elevation, night'),
 ...img(jp(E+'04_Night_Front_Left.png'),624,'Front-left view, night'),...img(jp(E+'05_Day_Front_Right.png'),624,'Front-right view, day'),...img(jp(E+'07_Day_Aerial.png'),624,'View from above, day'),
 h1('5. Interior views',true),...img(jp(I+'01_Furnished_Top_View.png'),500,'Furnished top view, walls cut at 5\'-6" above floor'),
 ...[['02_Drawing_Room','Drawing room'],['03_Family_Lounge','Family lounge, with the store door on the right'],['04_Kitchen_Dining','Kitchen and dining'],['05_Bedroom_1','Bedroom 1'],['06_Bedroom_2','Bedroom 2'],['09_Staircase','Stair and store, seen from the lounge']].flatMap(([f,c])=>img(jp(I+f+'.png'),580,c)),
 p('Views of both bathrooms and the car porch are in the render folders. Furniture, neighbouring houses and trees are illustrative.'),
 h1('6. What was checked, and what was not',true),
 p(`The plan was tested by script before the 3D model was built. All ${J.total} checks pass. They cover room overlaps, wall positions, door swings, furniture clearance, a continuous walking route 1'-10\" wide, window areas, stair geometry and car clearance.`),
 p([B('These checks are geometric only. '),'They do not confirm compliance with any building code, structural safety or fire safety. Wall and slab thicknesses in the drawings are placeholders for planning.']),
 h2('Still to do'),p('These stages have no engineering results yet. Nothing in the project folder should be read as an engineering design.',{kn:true}),table(['Work','Folder','Waiting for'],pend,[3700,3060,2600]),
 h2('Approvals'),p('No engineer or architect has reviewed or signed this design. Before construction you need a local architect, a structural engineer, an electrical professional, and building plan approval from your authority.'),
]
const mk=c=>new Document({creator:'Modern House 1080',title:'Modern House 1080 - Concept Report',styles:style,numbering:num,features:{updateFields:false},sections:[{properties:{page},footers:{default:foot},children:c}]})
const at=kids.indexOf('TOC');kids.splice(at,1,gap(),p('Contents',{b:true,s:28,c:INK,after:80}),...HS.map(([t,id])=>new Paragraph({spacing:{after:40},tabStops:[{type:D.TabStopType.RIGHT,position:9360,leader:D.LeaderType.DOT}],children:[new D.InternalHyperlink({anchor:id,children:[new TextRun(t+'\t'+(PG[t]||''))]})]})))
const form=[new Paragraph({heading:HeadingLevel.TITLE,children:[new TextRun('Site data form')]}),p('Modern House 1080. Please fill in the right-hand column. If you do not know an answer, leave it blank and we will note who can find it.'),
 table(['Information','Your answer'],['Plot front width','Plot rear width','Left side length','Right side length','Which side faces the road','Road width','North direction','Plot level compared with road (higher or lower, by how much)','City and housing society or authority','Required setbacks: front, rear, sides','Maximum height or floors allowed','What is built on the left plot','What is built on the right plot','Existing boundary walls','Number of future floors wanted','Soil test done? Attach the report','Groundwater depth, if known','Water source: line, bore or both','Sewer connection position','Electricity: single or three phase','Gas connection','Solar and battery wanted','Number of air conditioners','Budget in PKR','Family size and any special needs','Changes you want in the plan'].map(x=>[x,'']),[4700,4660])]
const fix=f=>{try{execSync(`zip -d "${f}" '*/'`,{stdio:'ignore'})}catch{}}
;(async()=>{for(const[f,c]of[['../14_Word_Document/Modern_House_1080_Concept_Report.docx',kids],['../01_Site_Data/Site_Data_Form.docx',form]]){fs.writeFileSync(f,await Packer.toBuffer(mk(c)));fix(f);execSync(`python3 fix_bookmarks.py "${f}"`)}})()
