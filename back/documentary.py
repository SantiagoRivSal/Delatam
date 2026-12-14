"""Bounded local PDF/ZIP extraction. Candidates are never promoted to verified requirements automatically."""
import io, zipfile, hashlib, re, unicodedata, pathlib, os, shutil, subprocess
MAX_BYTES=60_000_000
PATTERNS={'Solvencia':r'solvencia|volumen anual de negocios','Equipo y adscripción':r'adscripci[oó]n|titulaci[oó]n|años de experiencia|medios humanos|equipo mínimo','Adjudicación':r'criterios de adjudicaci[oó]n|ponderaci[oó]n|umbral m[ií]nimo','Presupuesto':r'presupuesto|precio unitario|importe m[aá]ximo','Plazos e hitos':r'plazo de ejecuci[oó]n|duraci[oó]n|meses|hitos','Alcance y derechos':r'propiedad exclusiva|propiedad intelectual|requisitos t[eé]cnicos|funcionalidades|mantenimiento','Aclaraciones':r'acta aclaraciones|pregunta|respuesta'}
def extract(data,filename):
 import fitz
 if len(data)>MAX_BYTES:raise ValueError('Archivo >60 MB')
 if filename.lower().endswith('.zip'):
  with zipfile.ZipFile(io.BytesIO(data)) as z:
   entries=[i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith('.pdf')]
   if len(entries)>80 or sum(i.file_size for i in entries)>120_000_000:raise ValueError('ZIP demasiado grande')
   files=[(pathlib.PurePosixPath(i.filename).name,z.read(i)) for i in entries]
 elif filename.lower().endswith('.pdf'):files=[(filename,data)]
 else:raise ValueError('Solo PDF o ZIP con PDF')
 if not files:raise ValueError('No se encontraron PDF')
 docs=[];candidates=[];ocr_count=0;ocr_enabled=os.environ.get("DELATAM_OCR", "0")=="1" and shutil.which("tesseract")
 for name,raw in files:
  digest=hashlib.sha256(raw).hexdigest(); doc=fitz.open(stream=raw,filetype='pdf');pages=[]
  if len(doc)>1000:raise ValueError('PDF >1000 páginas')
  for i,p in enumerate(doc):
   text=p.get_text(sort=True); method='text'
   if not text.strip() and ocr_enabled and ocr_count<15:
    ocr_count+=1
    try:
     pix=p.get_pixmap(matrix=fitz.Matrix(1.7,1.7),alpha=False)
     run=subprocess.run(['tesseract','stdin','stdout','-l',os.environ.get('DELATAM_OCR_LANG','spa+eng')],input=pix.tobytes('png'),capture_output=True,timeout=12,check=True)
     text=run.stdout.decode('utf-8','replace');method='ocr'
    except Exception:method='ocr_failed'
   pages.append({'page':i+1,'text':text,'method':method})
   # Prefer contextual paragraphs, not isolated matches; retain provenance.
   lines=[l.strip() for l in text.splitlines() if l.strip()];seen=set()
   for j,l in enumerate(lines):
    for kind,pattern in PATTERNS.items():
     if kind in seen or not re.search(pattern,l,re.I):continue
     seen.add(kind);excerpt=' '.join(lines[max(0,j-1):j+7])[:900]
     if len(candidates)<2500:candidates.append({'kind':kind,'document':name,'sha256':digest,'page':i+1,'excerpt':excerpt,'method':method,'status':'Pendiente de revisión'})
  docs.append({'name':name,'sha256':digest,'pages':len(doc),'text_pages':sum(bool(p['text'].strip()) for p in pages),'ocr_pages':sum(p['method']=='ocr' for p in pages),'page_text':pages});doc.close()
 return {'status':'Pendiente de revisión','documents':docs,'candidates':candidates,'warning':'Extracción heurística, no certificación contractual. OCR opcional y limitado; revisar páginas sin texto, versiones y aclaraciones.'}

# Values below are literal extraction candidates, not legal conclusions. Never impute missing numbers.
def explicit_findings(candidates):
 rules={
  'Plazo de ejecución mencionado':r'\b(?:plazo (?:total )?de ejecuci[oó]n(?: del contrato)?|duraci[oó]n (?:total )?del contrato)\s*(?:(?:es|ser[aá]|de|se establece en|total)\s*)?[:\-]?\s*(?:(?:[a-záéíóúñ]+(?:\s+[a-záéíóúñ]+){0,3})\s*\(\s*)?(\d{1,3})\s*\)?\s*(meses|d[ií]as|a[nñ]os)\b',
  'Número de personas mencionado':r'\b(?:equipo m[ií]nimo(?: obligatorio)?|medios humanos m[ií]nimos)\s*(?:de|formado por|compuesto por|integrado por|:)\s*(\d{1,3})\s*(personas|profesionales|t[eé]cnicos|puestos)\b'}
 found=[];seen=set()
 for ev in candidates:
  if ev.get('acquisition')!='web_live' or not ev.get('url'):continue
  for label,pat in rules.items():
   for m in re.finditer(pat,ev.get('excerpt',''),re.I):
    value=m.group(1)+' '+m.group(2);key=(label,value,ev.get('sha256'),ev.get('page'))
    if key in seen:continue
    seen.add(key);found.append({'label':label,'value':value,'literal':m.group(0),'evidence':ev})
 return found[:30]
