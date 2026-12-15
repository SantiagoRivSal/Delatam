/* Modelo exploratorio local: todas las cifras son hipótesis, nunca acreditación. */
const STAFF_PROFILES=[
 ['Project Manager', /\b(gestion de proyectos|direccion de proyectos|jefe(?:s)? de proyecto|project manager|coordinacion|pmo)\b/, 0.65,4],
 ['Consultor sector público', /\b(gestion|gobernanza|administracion publica|sector publico|servicios publicos|politicas publicas)\b/,1.5,8],
 ['Analista de negocio', /\b(procesos|analista(?:s)? de negocio|reingenieria|diagnostico|requisitos funcionales|procedimientos)\b/,1.4,8],
 ['Consultor estrategia', /\b(estrategia|estrategic[oa]s?|innovacion|planificacion|modelo operativo|gestion del cambio|plan director)\b/,1,6],
 ['Consultor tecnológico', /\b(cloud|sap|tecnologic[oa]s?|transformacion digital|digitalizacion|arquitectura|plataforma|sistemas de informacion|integracion|desarrollo|automatizacion|software|ia|datos|ciberseguridad)\b/,1,6],
 ['Desarrollador', /\b(desarrollo|desarrollador(?:es)?|programacion|software|integracion|automatizacion|aplicaciones|implantacion de plataforma)\b/,2,12],
 ['Data Engineer', /\b(datos|data engineer|etl|interoperabilidad|big data|data lake|gobierno del dato|ia|analitica)\b/,1.5,8],
 ['Data Scientist', /\b(analitica|prediccion|data scientist|modelos predictivos|machine learning|inteligencia artificial|ia)\b/,1,8],
 ['Especialista IA', /\b(ia|inteligencia artificial|machine learning|ia generativa|agentes de ia)\b/,1.4,8],
 ['Ciberseguridad', /\b(ciberseguridad|seguridad de la informacion|identidad digital|ens|seguridad informatica|proteccion de datos)\b/,0.8,4],
 ['UX/UI', /\b(ux|ui|ciudadania|experiencia de usuario|accesibilidad|diseno de servicios|portal ciudadano|usabilidad)\b/,0.8,4],
 ['Consultor legal', /\b(normativa|contratacion|juridic[oa]s?|regulatori[oa]s?|cumplimiento normativo|proteccion de datos)\b/,0.55,4]
];
const STAFF_NAMES=STAFF_PROFILES.map(x=>x[0]);
const staffBound=(n,min,max)=>Math.min(max,Math.max(min,n));
function staffPositive(n){return n!==null&&n!==''&&Number.isFinite(Number(n))&&Number(n)>0?Number(n):null}
function staffDocumentInputs(o){
 const d=o.documentary||{}, findings=(d.auto_findings||[]).filter(f=>f.evidence?.acquisition==='web_live'&&f.evidence?.url), warnings=[];
 const values=(label,parse)=>[...new Set(findings.filter(f=>f.label===label).map(f=>parse(norm(f.value))).filter(v=>v!==null))];
 const durations=values('Plazo de ejecución mencionado',v=>{const m=v.match(/^(\d+)\s+(meses|dias|anos)$/);return m?Math.ceil(+m[1]*({meses:52/12,dias:1/7,anos:52}[m[2]])):null});
 const totals=values('Número de personas mencionado',v=>{const m=v.match(/^(\d+)\s+/);return m&&+m[1]>0?+m[1]:null});
 if(durations.length>1)warnings.push('El expediente contiene duraciones distintas: se estima el plazo hasta contrastarlas.');
 if(totals.length>1)warnings.push('El expediente contiene distintos mínimos globales: no se suman ni se seleccionan automáticamente.');
 const explicit=new Map(), unsupported=[];
 for(const q of (o.requirements||[])){
  const role=STAFF_NAMES.find(r=>norm(r)===norm(q.role));const count=staffPositive(q.count);if(!role){unsupported.push(String(q.role||'Perfil sin identificar'));continue}if(!count)continue;
  const previous=explicit.get(role);explicit.set(role,{count:Math.max(previous?.count||0,Math.ceil(count)),hours:Math.max(previous?.hours||0,staffPositive(q.hours)||0),years:Math.max(previous?.years||0,staffPositive(q.min_years??q.years)||0),keys:[...new Set([...(previous?.keys||[]),...(Array.isArray(q.skills)?q.skills:[])])],source:'Requisito estructurado aportado (no acreditado)'});
 }
 // Only literal numeric role mentions in team-related public evidence. No inference from experience years.
 const aliases={'Project Manager':'(?:jefes? de proyecto|directores? de proyecto|project managers?)','Consultor sector público':'consultor(?:es)? (?:de |del )?sector publico','Analista de negocio':'analistas? (?:de |del )?negocio','Consultor estrategia':'consultor(?:es)? (?:de estrategia|estrategicos?)','Consultor tecnológico':'consultor(?:es)? tecnologicos?','Desarrollador':'(?:desarrollador(?:es)?|programador(?:es)?)','Data Engineer':'(?:data engineers?|ingenieros? de datos)','Data Scientist':'(?:data scientists?|cientificos? de datos)','Especialista IA':'especialistas? (?:en |de )?(?:ia|inteligencia artificial)','Ciberseguridad':'(?:especialistas? (?:en |de )?ciberseguridad|consultor(?:es)? de ciberseguridad)','UX/UI':'(?:disenadores? ux(?:/ui)?|especialistas? ux(?:/ui)?)','Consultor legal':'(?:consultor(?:es)? legales?|asesores? juridicos?)'};
 const evidence=[];
 for(const role of STAFF_NAMES){
  if(explicit.has(role))continue;
  const pattern=new RegExp('(?:^|[^\\w])(?:al menos\\s+|minimo\\s+de\\s+)?(\\d{1,3}|un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\\s+'+aliases[role]+'\\b','g');const mentions=[];
  for(const ev of (d.candidates||[])){
   if(ev.kind!=='Equipo y adscripción'||ev.acquisition!=='web_live'||!ev.url)continue;
   const text=norm(ev.excerpt);if(!/\b(equipo minimo|adscripcion|medios humanos|minimo obligatorio|equipo de trabajo|equipo estara compuesto)\b/.test(text))continue;
   for(const m of text.matchAll(pattern)){const count=Number(m[1])||({un:1,una:1,dos:2,tres:3,cuatro:4,cinco:5,seis:6,siete:7,ocho:8,nueve:9,diez:10}[m[1]]||0);if(count>0)mentions.push({count,ev,literal:m[0].trim()})}
  }
  const counts=[...new Set(mentions.map(m=>m.count))];if(counts.length===1){explicit.set(role,{count:counts[0],hours:0,years:0,keys:[],source:'Cantidad literal candidata del pliego · por contrastar'});evidence.push({role,...mentions[0]})}else if(counts.length>1)warnings.push('Cantidades documentales distintas para '+role+': revisar antes de fijar el mínimo.');
 }
 if(unsupported.length)warnings.push('Perfiles sin equivalencia en la plantilla: '+[...new Set(unsupported)].join(', ')+'. Requieren revisión y cobertura aparte.');
 return {explicit,evidence,warnings,duration:durations.length===1?durations[0]:null,total:totals.length===1?totals[0]:null,findings,unsupported};
}
function staffScenario(o, overrides={}){
 const doc=staffDocumentInputs(o), tags=[...new Set((o.skills||[]).map(norm))];
 const text=norm([o.title,o.description,tags.join(' '),o.news?.strategic?.theme,o.tender_policy?.theme].filter(Boolean).join(' '));
 // The amount of a news item is not necessarily a contract value.
 const publishedAmount=o.news?null:staffPositive(o.amount);
 const incomeBasis=o.news?null:o.economic?.amount_field?staffPositive(o.economic.budget_net):publishedAmount;
 const income=incomeBasis!==null?incomeBasis*(1-(overrides.discount??10)/100):(staffPositive(overrides.income)||null);
 const scaleAmount=incomeBasis??income??publishedAmount;
 const broad=STAFF_PROFILES.filter(([r,re])=>re.test(text)).map(x=>x[0]);const technical=broad.some(r=>STAFF_NAMES.slice(4,11).includes(r));
 const weeks=staffBound(overrides.weeks??doc.duration??staffPositive(o.weeks)??(scaleAmount!==null?(scaleAmount<50000?12:scaleAmount<150000?20:scaleAmount<300000?32:scaleAmount<1000000?52:scaleAmount<3000000?78:104):(technical?32:24)),1,520);
 const config={weeks,hours:32,prepHours:staffBound(Math.round((income||150000)/2500/8)*8+40,48,600),prepWeekly:80,prepRate:65,discount:10,overhead:15,extra:0,income:null,laborShare:65,...overrides,weeks};
 const selected=new Set(['Project Manager','Consultor sector público','Analista de negocio',...broad,...doc.explicit.keys()]);
 if(!technical)selected.add('Consultor estrategia');
 const roles=STAFF_PROFILES.filter(([r])=>selected.has(r)).map(([role,re,weight,min])=>({role,weight,min,keys:[],source:re.test(text)?'Objeto / temática detectada':'Función transversal estimada',...doc.explicit.get(role)}));
 const rateFor=role=>{const rates=db.people.filter(p=>p.role===role).map(p=>Number(p.rate)).filter(n=>Number.isFinite(n)&&n>0).sort((a,b)=>a-b);return rates.length?rates[Math.floor(rates.length/2)]:config.prepRate||65};
 const totalWeight=roles.reduce((s,r)=>s+r.weight,0), blended=roles.reduce((s,r)=>s+r.weight*rateFor(r.role),0)/totalWeight;
 // Reserve a share for indirect costs, margin, non-personnel expenditure and tender preparation. Never fit by reducing literal minimums.
 const budgetHours=income!==null?Math.max(0,Math.min(income*config.laborShare/100, (income-config.prepHours*config.prepRate)/(1+config.overhead/100)-config.extra))/(weeks*Math.max(1,blended)):null;
 const target=budgetHours??(technical?120:80);const floorTotal=roles.reduce((s,r)=>s+Math.max(r.min,(r.count||0)*(r.hours||r.min)),0), remaining=Math.max(0,target-floorTotal);
 for(const r of roles){const fixedHours=r.hours||0;const roleTotal=Math.max(r.min,(r.count||0)*(fixedHours||r.min))+remaining*r.weight/totalWeight;const maxHours=fixedHours||config.hours;r.count=Math.max(r.count||0,Math.ceil(roleTotal/maxHours),1);r.hours=fixedHours||Math.min(config.hours,Math.max(r.min,Math.round(roleTotal/r.count)));r.rate=rateFor(r.role);r.documented=doc.explicit.has(r.role);}
 if(doc.total){let missing=doc.total-roles.reduce((s,r)=>s+r.count,0);const core=roles.filter(r=>!r.documented&&r.role!=='Project Manager');const pool=core.length?core:roles;for(let i=0;missing>0;i++,missing--)pool[i%pool.length].count++;}
 // Individual overrides make every catalogue profile available, including ones not inferred from the source.
 for(const [role,v] of Object.entries(overrides.roleOverrides||{})){if(!STAFF_NAMES.includes(role))continue;let r=roles.find(x=>x.role===role);if(!r){r={role,keys:[],source:'Añadido manualmente',rate:rateFor(role)};roles.push(r)}r.count=Math.max(doc.explicit.get(role)?.count||0,v.count);r.hours=Math.max(doc.explicit.get(role)?.hours||0,v.hours);r.source+=' · ajuste manual';}
 const active=roles.filter(r=>r.count>0);const needed=active.reduce((s,r)=>s+r.count,0);
 if(doc.total&&needed<doc.total)doc.warnings.push('El ajuste manual queda por debajo del mínimo global mencionado; revisar el escenario.');
 if(!active.length)doc.warnings.push('No hay puestos definidos en el escenario manual.');
 const plannedHours=active.reduce((s,r)=>s+r.count*r.hours,0),plannedLabor=active.reduce((s,r)=>s+r.rate*r.count*r.hours*weeks,0);
 if(budgetHours!==null&&plannedLabor>budgetHours*weeks*blended+1)doc.warnings.push('El equipo estimado supera la bolsa orientativa para personal. Revisa alcance, presupuesto y dedicaciones; no se recortan mínimos documentales para forzar rentabilidad.');
 return {config,roles:active,doc,income,publishedAmount,incomeBasis,plannedHours,plannedLabor,budgetHours,target,blended,durationSource:overrides.weeks!=null?'Ajuste manual':doc.duration?'Mención documental · por contrastar':staffPositive(o.weeks)?'Duración registrada · por contrastar':'Estimación por escala y alcance',basis:o.news?'Escenario estratégico sin contrato confirmado':income!==null?'Estimación por presupuesto, duración y alcance':'Estimación por alcance sin presupuesto'};
}
function staffEditor(p){const e=p.estimate,doc=e.doc;return `<div class="section"><h3>Dimensionamiento por perfil · 12 perfiles de la plantilla</h3><p class="small muted">Ajusta los puestos y las horas por persona. Los cambios manuales se aplican al escenario, no reservan personal. Los mínimos documentales candidatos no se reducen automáticamente.</p>${doc.warnings.map(x=>`<p class="notice">${esc(x)}</p>`).join('')}${doc.evidence.length?`<details><summary>Menciones literales de perfiles en el expediente (${doc.evidence.length})</summary>${doc.evidence.map(x=>`<p>${esc(x.role)} · ${esc(x.literal)} ${evidenceView(x.ev)}</p>`).join('')}</details>`:''}<p class="footnote">${e.budgetHours===null?'Sin importe de contrato utilizable: dimensionamiento por alcance, no por viabilidad financiera.':`Capacidad orientativa del presupuesto: ${e.budgetHours.toFixed(1)} h/sem. al coste medio ficticio de ${fmt(e.blended)}/h.`} Esfuerzo estimado: ${e.plannedHours} h/sem. · coste base teórico de ${fmt(e.plannedLabor)} para todo el equipo, antes de recargos e indirectos.</p>${table(['Perfil','Base del cálculo','Puestos','h/sem. por persona'],STAFF_NAMES.map((role,i)=>{const s=p.slots.find(x=>x.role===role);return `<tr><td>${esc(role)}</td><td>${esc(s?.source||'No identificado en este alcance')}</td><td><input aria-label="Puestos ${esc(role)}" type="number" min="0" max="10000" step="1" data-staff-count="${i}" value="${s?.count||0}"></td><td><input aria-label="Horas ${esc(role)}" type="number" min="1" max="40" step="1" data-staff-hours="${i}" value="${s?.hours||16}"></td></tr>`}))}<div class="actions"><button class="btn" onclick="applyStaffRoles()">Aplicar equipo por perfil</button><button class="btn" onclick="resetStaffRoles()">Volver al equipo automático</button></div></div>`}
function applyStaffRoles(){const o=db.opportunities.find(x=>x.id===selected);if(!o)return;const cfg={...(planningSettings.get(o.id)||{})},base=staffScenario(o,cfg),changes={...(cfg.roleOverrides||{})};for(let i=0;i<STAFF_NAMES.length;i++){const role=STAFF_NAMES[i],c=document.querySelector(`[data-staff-count="${i}"]`),h=document.querySelector(`[data-staff-hours="${i}"]`);if(!c||!h||!c.value||!h.value||!c.checkValidity()||!h.checkValidity())return toast('Revisa los puestos y horas de '+role);const before=base.roles.find(r=>r.role===role);if(Number(c.value)!==(before?.count||0)||Number(h.value)!==(before?.hours||16))changes[role]={count:Number(c.value),hours:Number(h.value)};}cfg.roleOverrides=changes;planningSettings.set(o.id,cfg);render();$('plan-section')?.scrollIntoView({block:'start'});}
function resetStaffRoles(){const cfg={...(planningSettings.get(selected)||{})};delete cfg.roleOverrides;planningSettings.set(selected,cfg);render();$('plan-section')?.scrollIntoView({block:'start'});}
