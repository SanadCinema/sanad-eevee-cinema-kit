import json
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from plan import *; import validate as V
D=json.load(open('report_data.json')); wb=Workbook()
HF=PatternFill('solid',fgColor='2B2F36'); YF=PatternFill('solid',fgColor='FFFF00'); ln=Border(bottom=Side(style='thin',color='D5D2CC'))
def sheet(t,title,note,head,ws):
    s=wb.create_sheet(t); s['A1']=title; s['A1'].font=Font(name='Arial',size=14,bold=True); s['A2']=note; s['A2'].font=Font(name='Arial',size=10,color='666666')
    for j,(h,w) in enumerate(zip(head,ws),1):
        c=s.cell(4,j,h); c.font=Font(name='Arial',size=10,bold=True,color='FFFFFF'); c.fill=HF; c.alignment=Alignment(wrap_text=True,vertical='center'); s.column_dimensions[chr(64+j)].width=w
    s.freeze_panes='A5'; s.sheet_view.showGridLines=False; s.page_setup.orientation='landscape'; s.page_setup.fitToWidth=1; s.page_setup.fitToHeight=0; s.sheet_properties.pageSetUpPr.fitToPage=True; return s
def put(s,r,vals,fm={},b=False):
    for j,v in enumerate(vals,1):
        c=s.cell(r,j,v); f=isinstance(v,str) and v.startswith('='); num=isinstance(v,(int,float)); c.font=Font(name='Arial',size=10,bold=b,color='0000FF' if num else '008000' if f and '!' in v else '000000'); c.border=ln; c.alignment=Alignment(wrap_text=not(f or num),vertical='top')
        if f or num: c.number_format=fm.get(j,'#,##0.00')
wb.remove(wb.active)
S=sheet('Summary','Modern House 1080 - concept summary','Concept for owner approval. Not for construction. Plot size is assumed.',['Item','Value','Unit / note'],[38,16,70])
# rooms
R_=sheet('Rooms','Room sizes','Clear sizes between wall faces, in decimal feet. Blue = measured from the floor plan, black = formula.',['Space','Length (ft)','Width (ft)','Area (sq ft)','Area (sq m)','Perimeter (ft)','Inside house?'],[26,13,13,14,14,15,14])
r=5
for n,(a,c,d,e) in {**ROOMS,**OUT}.items():
    if n=='FRONT WALK': continue
    put(R_,r,[n.title().replace('O.T.S.','Open-to-sky shaft'),round(d-a,3),round(e-c,3),f'=B{r}*C{r}',f'=D{r}*0.092903',f'=2*(B{r}+C{r})','Yes' if n in ROOMS and n!='O.T.S.' else 'No']); r+=1
rl=r-1; put(R_,r,['Total inside rooms',None,None,f'=SUMIFS(D5:D{rl},G5:G{rl},"Yes")',f'=SUMIFS(E5:E{rl},G5:G{rl},"Yes")',f'=SUMIFS(F5:F{rl},G5:G{rl},"Yes")',None],b=True); RT=r
# openings
O=sheet('Doors_Windows','Door and window schedule','Heights and widths in decimal feet. W1 has two lights, listed separately.',['Tag','Location','Type','Width (ft)','Height (ft)','Sill (ft)','Area (sq ft)','Level'],[8,32,14,12,12,12,14,14])
nm={x[0]:x[1] for x in D['sch']}; nm['O1']='Kitchen opening'; r=5
for w in WALLS:
    for o in w[8]: put(O,r,[o[7],nm[o[7]].replace(', lower light','')+(', upper light' if o[7]=='W1' and w[0]=='R' else ''),{'win':'Window','door':'Door','gdoor':'Glazed door','open':'Open, no door'}[o[4]],o[1],round(o[3]-o[2],3),o[2] if o[4]=='win' else None,f'=D{r}*E{r}','Ground' if w[0]=='G' else 'Stair tower']); r+=1
ol=r-1
# walls
K=sheet('Walls','Wall take-off','One row per wall in the model. Opening area is deducted.',['Wall','Level','Thickness (in)','Length (ft)','Height (ft)','Openings (sq ft)','Net face area (sq ft)','Volume (cu ft)'],[10,14,15,13,13,16,18,16]); r=5
for i,w in enumerate(WALLS): put(K,r,[f'WL{i+1:02d}','Ground' if w[0]=='G' else 'Stair tower',w[3]*12,round(w[5]-w[4],3),w[7]-w[6],round(sum(o[1]*(o[3]-o[2]) for o in w[8]),3),f'=D{r}*E{r}-F{r}',f'=G{r}*C{r}/12'],{3:'0.0'}); r+=1
kl=r-1; put(K,r,['Total',None,None,f'=SUM(D5:D{kl})',None,f'=SUM(F5:F{kl})',f'=SUM(G5:G{kl})',f'=SUM(H5:H{kl})'],b=True); KT=r
# quantities
Q=sheet('Quantities','Preliminary quantities (architectural items only)','Fill in the yellow cells: rate, date and source. No market prices have been assumed, so costs stay blank until you enter rates.',['No.','Item','Unit','Net quantity','Wastage','Quantity to buy','Material rate (PKR)','Labour rate (PKR)','Cost (PKR)','Rate date and source','How it was measured'],[6,40,9,13,10,14,14,14,16,24,58])
cnt=lambda t:f'=COUNTIF(Doors_Windows!C5:C{ol},"{t}")'; ar=lambda t:f'=SUMIFS(Doors_Windows!G5:G{ol},Doors_Windows!C5:C{ol},"{t}")'
room=lambda n:next(f"Rooms!{{}}{i}" for i in range(5,rl+1) if R_.cell(i,1).value.lower()==n.lower()); g=lambda n,c:room(n).format(c)
wp=lambda th,l:f'=SUMIFS(Walls!H5:H{kl},Walls!C5:C{kl},{th},Walls!B5:B{kl},"{l}")'
items=[('9 in masonry, ground floor','cu ft',wp(9,'Ground'),.05,'Walls sheet, openings deducted, columns and lintels not deducted'),('4.5 in masonry, ground floor','cu ft',wp(4.5,'Ground'),.05,'Walls sheet, openings deducted'),
('Masonry, stair tower','cu ft',f'=SUMIFS(Walls!H5:H{kl},Walls!B5:B{kl},"Stair tower")',.05,'Walls sheet'),
('Plaster, all wall faces (both sides)','sq ft',f'=2*Walls!G{KT}',.05,'Twice the net wall face area. Excludes boundary and parapet walls'),
('Porcelain floor tile: drawing room, lounge, kitchen','sq ft',f"={g('Drawing Room','D')}+{g('Family Lounge','D')}+{g('Kitchen','D')}",.10,'Rooms sheet. Skirting not included'),
('Timber-look floor: bedrooms, dressing lobby','sq ft',f"={g('Bedroom 1','D')}+{g('Bedroom 2','D')}+{g('Dressing Lobby','D')}",.10,'Rooms sheet'),
('Bathroom floor tile','sq ft',f"={g('Bath 1','D')}+{g('Bath 2','D')}",.10,'Rooms sheet'),
('Bathroom wall tile, 7 ft high','sq ft',f"=7*({g('Bath 1','F')}+{g('Bath 2','F')})-SUMIFS(Doors_Windows!G5:G{ol},Doors_Windows!A5:A{ol},\"D6\")-SUMIFS(Doors_Windows!G5:G{ol},Doors_Windows!A5:A{ol},\"D8\")",.10,'Perimeter x 7 ft, less the two doors'),
('Ceiling paint','sq ft',f'=Rooms!D{RT}',.05,'Total inside room area'),
('Porch and rear yard paving','sq ft',f"={g('Car Porch','D')}+{g('Rear Yard','D')}",.05,'Rooms sheet. Front walk not included'),
('Doors, solid','no.',cnt('Door'),0,'Doors_Windows sheet. The sliding store door is extra'),('Doors, glazed','no.',cnt('Glazed door'),0,'Doors_Windows sheet'),('Windows, frame and glass','sq ft',ar('Window'),0,'Opening area'),
('Main gate, 10 ft 3 in x 6 ft 4 in','sq ft',round((11.2-.95)*(6.9-.6),2),0,'From the 3D model'),('Pedestrian gate','sq ft',round((21.65-18.55)*(6.2-.6),2),0,'From the 3D model'),
('Bathroom sets (WC, basin, shower)','set',2,0,'Floor plan')]
for i,(n,u,q,wa,how) in enumerate(items,1):
    r=4+i; put(Q,r,[i,n,u,q,wa,f'=D{r}*(1+E{r})',None,None,f'=IF(COUNT(G{r}:H{r})=0,"",F{r}*SUM(G{r}:H{r}))',None,how],{1:'0',4:'#,##0.0',5:'0%',6:'#,##0.0',9:'#,##0'})
    for c in 'GHJ': Q[f'{c}{r}'].fill=YF; Q[f'{c}{r}'].font=Font(name='Arial',size=10,color='0000FF')
ql=r; r+=1; put(Q,r,[None,'Total of items priced so far',None,None,None,None,None,None,f'=IF(COUNT(I5:I{ql})=0,"",SUM(I5:I{ql}))',None,None],{9:'#,##0'},True)
Q[f'B{r+2}']='Example of a completed row (not a real price): material rate 100, labour rate 20, date and source "15 Jan 2027, local supplier quote".'
Q[f'B{r+3}']='Not included yet: excavation, foundations, concrete, steel, formwork, waterproofing, electrical and plumbing. These need the approved structural and services drawings.'
Q[f'B{r+4}']='Wastage percentages are planning allowances. Change them to suit your contractor.'
for k in(2,3,4): Q[f'B{r+k}'].font=Font(name='Arial',size=10,italic=k==2)
Q.freeze_panes='C5'
# site data
F=sheet('Site_Data','Site information needed from the owner','Fill in the yellow column.',['Information','Your answer','What the concept uses now'],[52,36,52])
for i,(a,c) in enumerate([('Plot front width and rear width','30 ft (assumed)'),('Plot left and right side lengths','36 ft (assumed)'),('Road-facing side and road width','Road on the 30 ft side (assumed)'),('North direction','Not known'),('City and housing society or authority','Not known'),('Required setbacks: front, rear, sides','3 ft front and rear drawn, not verified'),('Permitted height and floors','Not known'),('Neighbouring buildings and boundary walls','Built on both sides (assumed)'),('Number of future floors','One (assumed)'),('Soil test report','Not available'),('Groundwater depth','Not known'),('Water, sewer, gas and electricity connections','Not known'),('Budget in PKR','Not known')],5):
    put(F,i,[a,None,c]); F.cell(i,2).fill=YF
C=sheet('Plan_Checks','Plan geometry checks','Automatic geometry checks. They do not confirm building code or structural compliance.',['Result','Check','Detail'],[10,62,52])
for i,(ok_,n,d) in enumerate(V.res,5): put(C,i,['PASS' if ok_ else 'FAIL',n,d])
cl=4+len(V.res)
rows=[('Plot width',30,'ft, assumed'),('Plot depth',36,'ft, assumed'),('Plot area','=B5*B6','sq ft'),('Covered area, including walls',round(V.AREA['covered'],1),'sq ft, measured from the model'),('Car porch, covered',round(V.AREA['porch'],1),'sq ft'),('Open area','=B7-B8-B9','sq ft'),('Usable room area',f'=Rooms!D{RT}','sq ft, clear of walls'),('Bedrooms',2,'each with an attached bath'),('Plan checks passed',f'=COUNTIF(Plan_Checks!A5:A{cl},"PASS")',f'of {len(V.res)}')]
for i,x in enumerate(rows,5): put(S,i,x,{2:'#,##0' if i in(12,13) else '#,##0.0'})
S['A16']='Colours: blue = input, black = formula, green = value from another sheet, yellow = cell for you to fill in.'; S['A16'].font=Font(name='Arial',size=10)
wb.save('../13_BOQ/House_1080_Schedules_and_Quantities.xlsx')
