/* SolarCRM domain services. Shared by browser and Node tests. */
(function(root,factory){if(typeof module==="object"&&module.exports){module.exports=factory()}else{root.SolarCRM=factory()}})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const STAGES=["Lead","Quoted","Approved","Installing","Completed","Cancelled"];
const NEXT={Lead:["Quoted","Cancelled"],Quoted:["Approved","Cancelled"],Approved:["Installing","Cancelled"],Installing:["Completed","Cancelled"],Completed:[],Cancelled:[]};
const CITIES=["Peshawar","Islamabad","Mardan","Abbottabad","Nowshera","Swat"];
const TYPES=["Residential","Commercial","Institutional"];
const clean=v=>String(v??"").trim();
const int=(v,label,min=0,max=1000000000)=>{if(v===""||v===null||typeof v==="boolean"||!Number.isSafeInteger(Number(v))||Number(v)<min||Number(v)>max)throw Error(label+" must be a whole number from "+min+" to "+max+".");return Number(v)};
const date=v=>{v=clean(v);if(!/^\d{4}-\d{2}-\d{2}$/.test(v)||!Number.isFinite(Date.parse(v+"T00:00:00Z"))||new Date(v+"T00:00:00Z").toISOString().slice(0,10)!==v)throw Error("Use a valid date.");return v};
const text=(v,label,max=100)=>{v=clean(v);if(!v||v.length>max)throw Error(label+" is required (maximum "+max+" characters).");return v};
const nextId=(rows,prefix)=>prefix+String(Math.max(0,...rows.map(r=>Number(r.id.slice(prefix.length))||0))+1).padStart(3,"0");
const paid=(state,id)=>state.payments.filter(p=>p.projectId===id).reduce((s,p)=>s+p.amount,0);
function seed(){
 const customers=[
 ["C001","Dawn Residency","Peshawar","Residential"],["C002","Khyber Learning Centre","Mardan","Institutional"],["C003","North Ridge Retail","Islamabad","Commercial"],["C004","Green Court House","Nowshera","Residential"],["C005","Riverbend Clinic","Abbottabad","Commercial"],["C006","Summit Workshop","Swat","Commercial"],["C007","Cedar Lane Home","Peshawar","Residential"],["C008","Vista School","Islamabad","Institutional"],["C009","Maple Heights","Mardan","Residential"],["C010","Frontier Market","Peshawar","Commercial"],["C011","Blue Valley Centre","Swat","Institutional"],["C012","Sunset House","Nowshera","Residential"]
 ].map(([id,name,city,type])=>({id,name,city,type}));
 const data=[
 ["C001","Rooftop hybrid",6,620000,"Completed","2026-11-10"],["C002","School roof array",24,2350000,"Installing","2026-12-12"],["C003","Retail grid-tied",18,1850000,"Approved","2026-12-18"],["C004","Home backup",5,540000,"Quoted","2026-12-20"],["C005","Clinic hybrid",15,1600000,"Installing","2026-12-13"],["C006","Workshop PV",12,1120000,"Lead","2026-12-24"],["C007","Residential PV",8,790000,"Completed","2026-11-26"],["C008","Campus roof array",30,2900000,"Approved","2026-12-28"],["C009","Home upgrade",7,720000,"Quoted","2027-01-06"],["C010","Market block PV",25,2520000,"Lead","2027-01-10"],["C011","Centre rooftop",20,1980000,"Cancelled","2026-12-08"],["C012","Home hybrid",10,985000,"Completed","2026-12-04"]
 ];
 const projects=data.map(([customerId,name,capacity,quote,stage,due],i)=>({id:"P"+String(i+1).padStart(3,"0"),customerId,name,capacity,quote,stage,due}));
 const payments=[[0,620000],[1,800000],[2,350000],[4,650000],[6,790000],[7,500000],[11,985000]].map(([i,amount],j)=>({id:"R"+String(j+1).padStart(3,"0"),projectId:projects[i].id,amount,date:"2026-12-05"}));
 return {customers,projects,payments};
}
function transact(state,action,payload){
 const s=JSON.parse(JSON.stringify(state)); let row;
 switch(action){
 case "customer": {
  const name=text(payload.name,"Customer name"),city=text(payload.city,"City",60),type=clean(payload.type);
  if(!TYPES.includes(type))throw Error("Choose a valid customer type.");
  if(payload.id){row=s.customers.find(r=>r.id===payload.id);if(!row)throw Error("Customer not found.");Object.assign(row,{name,city,type})}
  else{s.customers.push({id:nextId(s.customers,"C"),name,city,type})}break;}
 case "project":{
  const customerId=clean(payload.customerId);if(!s.customers.some(c=>c.id===customerId))throw Error("Select an existing customer.");
  const name=text(payload.name,"Project name"),capacity=Number(payload.capacity);
  if(payload.capacity===""||!Number.isFinite(capacity)||capacity<=0||capacity>1000||Math.round(capacity*100)!==capacity*100&&Math.abs(Math.round(capacity*100)-capacity*100)>1e-8)throw Error("Capacity must be 0.01–1,000 kWp (up to two decimals).");
  const quote=int(payload.quote,"Quote",1),due=date(payload.due);
  if(payload.id){row=s.projects.find(r=>r.id===payload.id);if(!row)throw Error("Project not found.");if(["Completed","Cancelled"].includes(row.stage))throw Error("Closed projects cannot be edited.");if(quote<paid(s,row.id))throw Error("Quote cannot be less than received payments.");Object.assign(row,{customerId,name,capacity,quote,due})}
  else{s.projects.push({id:nextId(s.projects,"P"),customerId,name,capacity,quote,due,stage:"Lead"})}break;}
 case "stage":{
  row=s.projects.find(r=>r.id===payload.id);if(!row)throw Error("Project not found.");
  if(!NEXT[row.stage].includes(payload.stage))throw Error("Invalid stage transition.");
  if(payload.stage==="Cancelled"&&paid(s,row.id)>0)throw Error("A project with payments cannot be cancelled in this prototype.");
  row.stage=payload.stage;break;}
 case "payment":{
  row=s.projects.find(r=>r.id===payload.projectId);if(!row)throw Error("Project not found.");
  if(!["Approved","Installing","Completed"].includes(row.stage))throw Error("Payments require an approved project.");
  const amount=int(payload.amount,"Payment",1);if(amount>row.quote-paid(s,row.id))throw Error("Payment exceeds the outstanding balance.");
  s.payments.push({id:nextId(s.payments,"R"),projectId:row.id,amount,date:date(payload.date)});break;}
 case "reset": return seed();
 default: throw Error("Unknown operation.");
 }return s;
}
function metrics(s){let open=s.projects.filter(p=>!["Completed","Cancelled"].includes(p.stage)), bill=s.projects.filter(p=>["Approved","Installing","Completed"].includes(p.stage));return {open:open.length,capacity:s.projects.filter(p=>p.stage!=="Cancelled").reduce((t,p)=>t+p.capacity,0),quoted:s.projects.filter(p=>p.stage!=="Cancelled").reduce((t,p)=>t+p.quote,0),received:s.payments.reduce((t,p)=>t+p.amount,0),outstanding:bill.reduce((t,p)=>t+p.quote-paid(s,p.id),0),byStage:STAGES.map(stage=>({stage,count:s.projects.filter(p=>p.stage===stage).length}))}}
function csv(s,projects=s.projects){const safe=v=>{let t=String(v??"");if(/^[=+\-@\t\r]/.test(t))t="'"+t;return '"'+t.replaceAll('"','""')+'"'};return [["Project ID","Customer","City","Project","Stage","Capacity kWp","Quote PKR","Received PKR","Due date"],...projects.map(p=>{let c=s.customers.find(c=>c.id===p.customerId);return[p.id,c.name,c.city,p.name,p.stage,p.capacity,p.quote,paid(s,p.id),p.due]})].map(r=>r.map(safe).join(",")).join("\r\n")}
return {STAGES,NEXT,CITIES,TYPES,seed,transact,paid,metrics,csv};
});
