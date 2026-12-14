'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const query = new URLSearchParams(location.search);
  const operations = {publish:'Solo publicar',tenders:'Actualizar licitaciones / API','tenders-more':'Continuar licitaciones',news:'Actualizar radar / noticias','crawl-batch':'Rastrear pendientes','crawl-one':'Rastrear ficha seleccionada',all:'Actualizar todo y documentos',etl:'ETL compartido'};
  const operation = Object.hasOwn(operations, query.get('operation')) ? query.get('operation') : 'publish';
  const inputs = {operation};
  for (const k of ['source','opportunity','needs','references']) inputs[k] = query.get(k) || '';
  const cfg = window.DELATAM_CLOUD || {};
  let repo = cfg.repo || '';
  if (!repo && location.hostname.endsWith('.github.io')) {
    const owner=location.hostname.split('.')[0], project=location.pathname.split('/').filter(Boolean)[0];
    repo=owner+'/'+(project==='cloud.html' ? owner+'.github.io' : project);
  }
  const branch=cfg.branch || 'main';
  $('repo').textContent='Repositorio: '+(repo||'no configurado')+' · Rama: '+branch;
  for (const [k,v] of Object.entries({operation:operation+' — '+operations[operation],...Object.fromEntries(Object.entries(inputs).filter(([k,v])=>k!=='operation'&&v))})) {
    const dt=document.createElement('dt'), dd=document.createElement('dd');dt.textContent=k;dd.textContent=v;$('details').append(dt,dd);
  }
  if (!/^[\w.-]+\/[\w.-]+$/.test(repo)) {
    $('status').textContent='Publica mediante el workflow de GitHub para configurar el repositorio.';$('dispatch').disabled=true;return;
  }
  const workflow='https://github.com/'+repo+'/actions/workflows/delatam.yml';
  $('workflow').href=workflow;
  $('dispatch').addEventListener('click',async()=>{
    const token=$('token').value.trim();$('token').value='';
    if (!token.startsWith('github_pat_')) { $('status').textContent='Introduce un token granular válido (github_pat_…).';return; }
    $('dispatch').disabled=true;$('status').textContent='Enviando solicitud a GitHub…';
    try {
      const response=await fetch('https://api.github.com/repos/'+repo+'/actions/workflows/delatam.yml/dispatches',{
        method:'POST',headers:{Authorization:'Bearer '+token,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json'},
        body:JSON.stringify({ref:branch,inputs}),redirect:'error',cache:'no-store',credentials:'omit'
      });
      if (!response.ok) throw Error('HTTP '+response.status+'; comprueba el permiso Actions y la rama.');
      $('status').textContent='Solicitud aceptada por GitHub. Abre Actions para consultar el progreso o cancelar. Recarga Delatam cuando finalice la publicación.';
      // Evita duplicar por error una solicitud ya aceptada.
      return;
    } catch (e) {$('status').textContent='No se confirmó la ejecución: '+e.message+' Comprueba Actions antes de reintentar.';$('dispatch').disabled=false;}
  });
})();
