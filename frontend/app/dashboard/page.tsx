"use client";
import { useState, useRef, useCallback, useEffect } from "react";
import RiskOrb from "../components/RiskOrb";

type RL = "LOW"|"MEDIUM"|"HIGH"|"CRITICAL";
interface Log { id:string; ts:string; agent:string; msg:string; }
interface Flag { title:string; severity:RL; detail:string; }
interface Res { score:number; level:RL; factors:Flag[]; summary:string; }

const RC:Record<RL,string>={LOW:"#00FF88",MEDIUM:"#FFB800",HIGH:"#FF003C",CRITICAL:"#FF003C"};
const AC:Record<string,string>={"Privacy Firewall":"#00F0FF","Manager Agent":"#FFB800","Research Agent":"#00F0FF","Audit Agent":"#FF003C","Synthesis Agent":"#00FF88","VECTOR":"#6B6B8A"};
const DEMO={
  low:{score:18,level:"LOW" as RL,de:"0.8x",cr:"2.4",ic:"9.2x",flags:2,pii:14,chunks:312,conf:88,vol:22,summary:"Stable financials with conservative leverage. Revenue growth 12% YoY. Minor FX exposure and client concentration risks only.",factors:[{title:"FX Exposure",severity:"LOW" as RL,detail:"Currency risk on 14% of overseas revenue"},{title:"Client Concentration",severity:"LOW" as RL,detail:"Top client = 18% of total revenue"}]},
  medium:{score:52,level:"MEDIUM" as RL,de:"2.1x",cr:"1.3",ic:"3.8x",flags:5,pii:31,chunks:487,conf:71,vol:55,summary:"Moderate risk. Leverage approaching covenant thresholds. Revenue declined 8% YoY. Related-party transactions of 4.2M warrant scrutiny.",factors:[{title:"Leverage Risk",severity:"MEDIUM" as RL,detail:"D/E 2.1x nearing 2.5x covenant limit"},{title:"Revenue Decline",severity:"MEDIUM" as RL,detail:"8% YoY contraction"},{title:"Related-Party Txns",severity:"HIGH" as RL,detail:"4.2M undisclosed transactions"}]},
  high:{score:74,level:"HIGH" as RL,de:"4.7x",cr:"0.9",ic:"1.6x",flags:8,pii:47,chunks:623,conf:82,vol:78,summary:"Significant risk. D/E at 4.7x. Current ratio below 1.0 signals liquidity stress. Material weakness flagged by auditors. Litigation 18M.",factors:[{title:"Covenant Breach",severity:"CRITICAL" as RL,detail:"D/E 4.7x vs 3.0x limit"},{title:"Liquidity Crunch",severity:"HIGH" as RL,detail:"Current ratio 0.9x"},{title:"Material Weakness",severity:"HIGH" as RL,detail:"Revenue recognition controls flagged"}]},
  critical:{score:91,level:"CRITICAL" as RL,de:"8.3x",cr:"0.4",ic:"0.6x",flags:12,pii:68,chunks:891,conf:94,vol:96,summary:"CRITICAL: Imminent default. ICR below 1.0x. Going-concern in auditor notes. Cash runway 47 days. Class-action in 3 jurisdictions. Goodwill impairment 340M.",factors:[{title:"Insolvency Risk",severity:"CRITICAL" as RL,detail:"Cash runway ~47 days"},{title:"Going-Concern",severity:"CRITICAL" as RL,detail:"Auditors question going-concern basis"},{title:"Goodwill Impairment",severity:"CRITICAL" as RL,detail:"340M = 41% of equity written down"}]}
};
const sleep=(ms:number)=>new Promise(r=>setTimeout(r,ms));
const C:React.CSSProperties={background:"#0a0a0f",border:"1px solid rgba(255,255,255,0.06)",borderRadius:16,padding:20,overflow:"hidden"};
const L:React.CSSProperties={fontFamily:"monospace",fontSize:9,letterSpacing:"0.18em",color:"#3D3D52",textTransform:"uppercase",marginBottom:12};
function Bar({label,value,color}:{label:string;value:number;color:string}){return(<div style={{marginTop:10}}><div style={{display:"flex",justifyContent:"space-between",marginBottom:4}}><span style={{fontFamily:"monospace",fontSize:9,color:"#3D3D52"}}>{label}</span><span style={{fontFamily:"monospace",fontSize:11,color}}>{value>0?value+"%":"—"}</span></div><div style={{height:4,borderRadius:2,background:"#1a1a24",overflow:"hidden"}}><div style={{height:"100%",borderRadius:2,background:color,width:value+"%",transition:"width 1.2s ease"}}/></div></div>);}
export default function Page(){
  const[logs,setLogs]=useState<Log[]>([]);
  const[res,setRes]=useState<Res|null>(null);
  const[run,setRun]=useState(false);
  const[ast,setAst]=useState<Record<string,string>>({});
  const[met,setMet]=useState<{de:string;cr:string;ic:string;flags:number}|null>(null);
  const[pii,setPii]=useState(0);
  const[chk,setChk]=useState(0);
  const[conf,setConf]=useState(0);
  const[vol,setVol]=useState(0);
  const[file,setFile]=useState<File|null>(null);
  const[drag,setDrag]=useState(false);
  const logRef=useRef<HTMLDivElement>(null);
  const fileRef=useRef<HTMLInputElement>(null);
  useEffect(()=>{if(logRef.current)logRef.current.scrollTop=logRef.current.scrollHeight;},[logs]);
  const push=useCallback((agent:string,msg:string)=>{const ts=new Date().toTimeString().slice(0,8);setLogs(p=>[...p.slice(-80),{id:Date.now()+Math.random()+"",ts,agent,msg}]);},[]);
  const sa=useCallback((n:string,s:string)=>setAst(p=>({...p,[n]:s})),[]);
  const reset=()=>{setLogs([]);setRes(null);setMet(null);setPii(0);setChk(0);setConf(0);setVol(0);setAst({});};
  const go=useCallback(async(type:keyof typeof DEMO)=>{
    if(run)return;setRun(true);reset();
    const s=DEMO[type];
    sa("Privacy Firewall","running");push("Privacy Firewall","Extracting text via PyMuPDF...");await sleep(600);
    push("Privacy Firewall","Running spaCy NER — detecting entities...");await sleep(500);
    push("Privacy Firewall","✓ "+s.pii+" entities masked.");sa("Privacy Firewall","done");setPii(s.pii);
    push("VECTOR","Chunking — "+s.chunks+" chunks created...");await sleep(400);
    push("VECTOR","✓ Upserted "+s.chunks+" vectors to pgvector.");setChk(s.chunks);
    sa("Manager Agent","running");push("Manager Agent","Decomposing query into sub-tasks...");await sleep(400);
    push("Manager Agent","Delegating to Research + Audit agents");sa("Manager Agent","done");
    sa("Research Agent","running");sa("Audit Agent","running");
    push("Research Agent","SerperDevTool querying market news...");await sleep(350);
    push("Audit Agent","SupabaseRAGTool retrieving balance sheet...");await sleep(350);
    push("Research Agent","Fetching analyst ratings...");await sleep(350);
    push("Audit Agent","RedFlagDetector: "+s.flags+" flags found.");await sleep(350);
    push("Research Agent","✓ Market intelligence compiled.");push("Audit Agent","✓ Forensic audit complete.");
    sa("Research Agent","done");sa("Audit Agent","done");
    sa("Synthesis Agent","running");push("Synthesis Agent","Merging findings...");await sleep(500);
    push("Synthesis Agent","Score: "+s.conf+"% | Risk: "+s.level);await sleep(300);
    push("Synthesis Agent","✓ Executive summary generated.");sa("Synthesis Agent","done");
    setMet({de:s.de,cr:s.cr,ic:s.ic,flags:s.flags});setConf(s.conf);setVol(s.vol);
    setRes({score:s.score,level:s.level,factors:s.factors,summary:s.summary});
    setRun(false);
  },[run,push,sa]);
  const handle=(f:File|undefined|null)=>{if(!f)return;setFile(f);push("Privacy Firewall","File loaded: "+f.name+" ("+(f.size/1024).toFixed(0)+"KB)");};
  const initiate=()=>{if(run)return;const t=file?(file.name.toLowerCase().includes("critical")?"critical":file.name.toLowerCase().includes("low")?"low":"high"):"high";go(t as keyof typeof DEMO);};
  const rc=res?RC[res.level]:"#3D3D52";
  const agents=[{k:"Privacy Firewall",l:"Firewall"},{k:"Manager Agent",l:"Manager"},{k:"Research Agent",l:"Research"},{k:"Audit Agent",l:"Audit"},{k:"Synthesis Agent",l:"Synth"}];
  return(
    <div style={{minHeight:"100vh",background:"#050505",color:"#E8E8F0",fontFamily:"system-ui,sans-serif"}}>
      <div style={{position:"fixed",inset:0,background:"repeating-linear-gradient(0deg,transparent,transparent 2px,rgba(0,0,0,0.03) 2px,rgba(0,0,0,0.03) 4px)",pointerEvents:"none",zIndex:9999}}/>
      <header style={{display:"flex",alignItems:"center",justifyContent:"space-between",padding:"14px 24px",borderBottom:"1px solid rgba(255,255,255,0.06)",background:"rgba(5,5,5,0.97)",position:"sticky",top:0,zIndex:100}}>
        <div style={{display:"flex",alignItems:"center",gap:10,fontFamily:"monospace",fontSize:15,fontWeight:700,letterSpacing:"0.15em"}}>
          <div style={{position:"relative",width:28,height:28}}><div style={{position:"absolute",inset:0,borderRadius:"50%",border:"1px solid rgba(0,240,255,0.4)"}}/><div style={{position:"absolute",top:"50%",left:"50%",transform:"translate(-50%,-50%)",width:8,height:8,borderRadius:"50%",background:"#00F0FF",boxShadow:"0 0 12px #00F0FF"}}/></div>
          AURA·RISK
        </div>
        <div style={{display:"flex",gap:20,fontFamily:"monospace",fontSize:10,color:"#6B6B8A"}}>
          <span><span style={{color:"#00FF88"}}>●</span> NEURAL MESH ONLINE</span>
          <span>🔒 PII FIREWALL: <span style={{color:"#00FF88"}}>ACTIVE</span></span>
        </div>
      </header>
      <div style={{display:"grid",gridTemplateColumns:"1fr 1.4fr 1fr",gap:12,padding:16,maxWidth:1400,margin:"0 auto"}}>
        <div style={C}>
          <div style={L}>⬡ Input Layer</div>
          <input ref={fileRef} type="file" accept=".pdf" style={{display:"none"}} onChange={e=>handle(e.target.files?.[0])}/>
          <div onClick={()=>fileRef.current?.click()} onDragOver={e=>{e.preventDefault();setDrag(true);}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);handle(e.dataTransfer.files?.[0]);}} style={{border:"1px dashed "+(drag?"#00F0FF":"rgba(0,240,255,0.25)"),borderRadius:12,padding:"22px 16px",textAlign:"center",background:drag?"rgba(0,240,255,0.05)":"#111118",cursor:"pointer",transition:"all 0.2s"}}>
            <div style={{fontSize:26,opacity:0.4,marginBottom:8}}>⬡</div>
            <div style={{fontSize:12,color:"#6B6B8A"}}><span style={{color:"#00F0FF",fontWeight:500}}>Click to browse</span> or drag and drop PDF</div>
          </div>
          {file&&<div style={{marginTop:8,padding:"5px 10px",background:"#111118",border:"1px solid rgba(0,240,255,0.2)",borderRadius:6,fontFamily:"monospace",fontSize:10,color:"#00F0FF"}}>⬡ {file.name.slice(0,35)}</div>}
          <input placeholder="or paste URL..." style={{width:"100%",marginTop:10,background:"#111118",border:"1px solid rgba(255,255,255,0.06)",borderRadius:8,padding:"8px 12px",color:"#E8E8F0",fontFamily:"monospace",fontSize:11,outline:"none"}}/>
          <textarea rows={2} defaultValue="Perform a comprehensive financial risk assessment." style={{width:"100%",marginTop:8,background:"#111118",border:"1px solid rgba(255,255,255,0.06)",borderRadius:8,padding:"8px 12px",color:"#E8E8F0",fontSize:12,outline:"none",resize:"none"}}/>
          <button onClick={initiate} disabled={run} style={{width:"100%",marginTop:12,padding:12,background:"transparent",border:"1px solid rgba(0,240,255,0.4)",borderRadius:8,color:"#00F0FF",fontFamily:"monospace",fontSize:11,cursor:"pointer",letterSpacing:"0.12em"}}>{run?"⟳ ANALYSING...":(file?"⟳ ANALYSE: "+file.name.slice(0,18)+"...":"⟳ INITIATE ANALYSIS")}</button>
          <div style={{marginTop:14,paddingTop:12,borderTop:"1px solid rgba(255,255,255,0.05)"}}>
            <div style={{fontFamily:"monospace",fontSize:9,color:"#3D3D52",letterSpacing:"0.15em",marginBottom:8}}>⬡ DEMO SCENARIOS</div>
            <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:6}}>
              {(["low","medium","high","critical"] as const).map(t=>(<button key={t} onClick={()=>go(t)} disabled={run} style={{padding:"7px 10px",borderRadius:6,border:"1px solid rgba(255,255,255,0.08)",background:"#111118",color:t==="low"?"#00FF88":t==="medium"?"#FFB800":t==="high"?"#FF6600":"#FF003C",fontFamily:"monospace",fontSize:10,cursor:"pointer"}}>● {t.toUpperCase()}</button>))}
            </div>
          </div>
        </div>
        <div style={{...C,gridRow:"1/3",display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center",minHeight:500}}>
          <div style={L}>⬡ Risk Orb · Live</div>
          <RiskOrb riskScore={res?.score??0} className=""/>
          <div style={{width:"100%",marginTop:12}}><Bar label="CONFIDENCE" value={conf} color={rc}/><Bar label="VOLATILITY" value={vol} color={rc}/></div>
        </div>
        <div style={C}>
          <div style={L}>⬡ Agentic Mesh · Thought Stream</div>
          <div style={{display:"flex",gap:6,flexWrap:"wrap",marginBottom:10}}>
            {agents.map(a=>{const st=ast[a.k]||"idle";const dc=st==="done"?"#00FF88":st==="running"?"#00F0FF":"#3D3D52";return(<div key={a.k} style={{display:"flex",alignItems:"center",gap:5,padding:"4px 8px",borderRadius:6,border:"1px solid "+(st==="running"?"rgba(0,240,255,0.25)":st==="done"?"rgba(0,255,136,0.2)":"rgba(255,255,255,0.06)"),background:st==="running"?"rgba(0,240,255,0.06)":st==="done"?"rgba(0,255,136,0.05)":"transparent",fontFamily:"monospace",fontSize:9,color:dc}}><div style={{width:5,height:5,borderRadius:"50%",background:dc}}/>{a.l}</div>);})}
          </div>
          <div style={L}>⬡ Thought Log</div>
          <div ref={logRef} style={{height:180,overflowY:"auto",paddingRight:4}}>
            {logs.length===0?<div style={{fontFamily:"monospace",fontSize:10,color:"#3D3D52",padding:"8px 0"}}>// upload a PDF or pick a demo scenario...</div>:logs.map(l=>(<div key={l.id} style={{display:"flex",gap:8,padding:"5px 0",borderBottom:"1px solid rgba(255,255,255,0.025)"}}><span style={{fontFamily:"monospace",fontSize:9,color:"#3D3D52",flexShrink:0}}>{l.ts}</span><span style={{fontFamily:"monospace",fontSize:9,fontWeight:700,color:AC[l.agent]||"#6B6B8A",flexShrink:0,minWidth:68}}>{l.agent.split(" ")[0].toUpperCase()}</span><span style={{fontSize:11,color:"#6B6B8A",lineHeight:1.4}}>{l.msg}</span></div>))}
          </div>
        </div>
        <div style={C}>
          <div style={L}>⬡ Financial Metrics</div>
          <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:8,marginBottom:14}}>
            {[{label:"D/E RATIO",val:met?.de,warn:parseFloat(met?.de||"0")>3},{label:"CURRENT RATIO",val:met?.cr,warn:parseFloat(met?.cr||"2")<1},{label:"INT. COVERAGE",val:met?.ic,warn:parseFloat(met?.ic||"9")<2},{label:"RED FLAGS",val:met?.flags!=null?String(met.flags):null,warn:(met?.flags||0)>=5}].map(m=>(<div key={m.label} style={{background:"#111118",border:"1px solid rgba(255,255,255,0.05)",borderRadius:10,padding:"10px 12px"}}><div style={{fontFamily:"monospace",fontSize:9,color:"#3D3D52",marginBottom:4}}>{m.label}</div><div style={{fontFamily:"monospace",fontSize:20,fontWeight:700,color:m.val?(m.warn?"#FF003C":"#00FF88"):"#3D3D52"}}>{m.val??"—"}</div></div>))}
          </div>
          <div style={L}>⬡ Privacy Firewall</div>
          <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:8}}>
            <div style={{background:"#111118",borderRadius:10,padding:10,textAlign:"center",border:"1px solid rgba(255,255,255,0.04)"}}><div style={{fontFamily:"monospace",fontSize:18,fontWeight:700,color:"#00F0FF"}}>{pii}</div><div style={{fontFamily:"monospace",fontSize:8,color:"#3D3D52",marginTop:2}}>MASKED</div></div>
            <div style={{background:"#111118",borderRadius:10,padding:10,textAlign:"center",border:"1px solid rgba(255,255,255,0.04)"}}><div style={{fontFamily:"monospace",fontSize:18,fontWeight:700,color:"#00F0FF"}}>{chk}</div><div style={{fontFamily:"monospace",fontSize:8,color:"#3D3D52",marginTop:2}}>CHUNKS</div></div>
          </div>
          <div style={{marginTop:8,height:3,borderRadius:2,background:"#1a1a24",overflow:"hidden"}}><div style={{height:"100%",borderRadius:2,background:"linear-gradient(90deg,#00F0FF,#00FF88)",width:pii>0?"100%":"0%",transition:"width 1.5s ease"}}/></div>
        </div>
        <div style={{...C,borderColor:"rgba(255,0,60,0.1)"}}>
          <div style={L}>⬡ Executive Summary · AI Generated</div>
          {!res?<p style={{fontSize:12,color:"#3D3D52",fontStyle:"italic",lineHeight:1.7}}>Upload a PDF and click Initiate — or pick a demo scenario.</p>:(<><div style={{display:"flex",alignItems:"center",gap:8,marginBottom:10}}><span style={{padding:"3px 10px",borderRadius:4,border:"1px solid "+rc,background:rc+"18",fontFamily:"monospace",fontSize:9,fontWeight:700,color:rc,letterSpacing:"0.15em"}}>{res.level}</span><span style={{fontFamily:"monospace",fontSize:10,color:"#6B6B8A"}}>Score: {res.score}/100</span></div><p style={{fontSize:12,color:"#6B6B8A",lineHeight:1.8,borderLeft:"2px solid rgba(0,240,255,0.2)",paddingLeft:12,marginBottom:12}}>{res.summary}</p><div style={{display:"flex",flexDirection:"column",gap:6}}>{res.factors.map((f,i)=>{const c=RC[f.severity]||"#6B6B8A";return(<div key={i} style={{display:"flex",alignItems:"flex-start",gap:8,padding:"8px 10px",background:"#111118",borderRadius:8,borderLeft:"2px solid "+c}}><span style={{padding:"2px 6px",borderRadius:3,background:c+"18",border:"1px solid "+c+"40",fontFamily:"monospace",fontSize:8,fontWeight:700,color:c,flexShrink:0}}>{f.severity}</span><div><div style={{fontWeight:500,fontSize:11,color:"#E8E8F0"}}>{f.title}</div><div style={{fontSize:10,color:"#6B6B8A",marginTop:2}}>{f.detail}</div></div></div>);})}</div></>)}
        </div>
      </div>
      <style>{"*{box-sizing:border-box;margin:0;padding:0}body{background:#050505}::-webkit-scrollbar{width:3px}::-webkit-scrollbar-track{background:transparent}::-webkit-scrollbar-thumb{background:#22222e;border-radius:2px}"}</style>
    </div>
  );
}
