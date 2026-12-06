from pathlib import Path
root=Path.home()/"renovation-master-fix-0.2.9"
p=root/"cloud-auth-ui.js"; s=p.read_text()
old="let currentProfile=null, activeProject=null, sessionRestorePromise=Promise.resolve();"
new=r'''let currentProfile=null, activeProject=null, sessionRestorePromise=Promise.resolve();
const MASTER_ACTIVE_PROJECT_KEY='renovationMasterActiveProjectV1';
const PENDING_REPORT_DB='renovationMasterPendingReportsV1';
function openPendingReportDb(){
 return new Promise((resolve,reject)=>{
  if(!window.indexedDB){reject(new Error('IndexedDB недоступна'));return;}
  const request=indexedDB.open(PENDING_REPORT_DB,1);
  request.onupgradeneeded=()=>{if(!request.result.objectStoreNames.contains('pending'))request.result.createObjectStore('pending');};
  request.onsuccess=()=>resolve(request.result);
  request.onerror=()=>reject(request.error);
 });
}
async function savePendingReport(projectId,title,note,files){
 const db=await openPendingReportDb();
 return new Promise((resolve,reject)=>{
  const tx=db.transaction('pending','readwrite');
  tx.objectStore('pending').put({projectId,title:String(title||'Фотоотчёт'),note:String(note||''),files:Array.from(files||[]),savedAt:Date.now()},'report');
  tx.oncomplete=()=>{db.close();resolve(true)};
  tx.onerror=()=>{db.close();reject(tx.error)};
 });
}
async function readPendingReport(projectId){
 const db=await openPendingReportDb();
 return new Promise((resolve,reject)=>{
  const tx=db.transaction('pending','readonly'),req=tx.objectStore('pending').get('report');
  req.onsuccess=()=>resolve(req.result&&req.result.projectId===projectId?req.result:null);
  req.onerror=()=>reject(req.error);
  tx.oncomplete=()=>db.close();
 });
}
async function clearPendingReport(projectId){
 try{
  const db=await openPendingReportDb();
  await new Promise((resolve,reject)=>{
   const tx=db.transaction('pending','readwrite'),store=tx.objectStore('pending'),req=store.get('report');
   req.onsuccess=()=>{if(!projectId||!req.result||req.result.projectId===projectId)store.delete('report')};
   tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);
  });db.close();
 }catch(error){console.warn('[Ремонт рядом] pending cleanup failed',error)}
}
async function restorePendingReport(projectId,body){
 let pending=null;
 try{pending=await readPendingReport(projectId)}catch(error){console.warn('[Ремонт рядом] pending read failed',error)}
 const bridge=window.RenovationNativeFiles;
 if(!pending&&bridge){
  try{
   const meta=JSON.parse(bridge.getPendingFiles()||'[]'),files=[];
   for(const item of meta){
    const encoded=bridge.readPendingFileBase64(item.id);if(!encoded)continue;
    const binary=atob(encoded),bytes=new Uint8Array(binary.length);
    for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
    files.push(new File([bytes],item.name||'photo',{type:item.type||'application/octet-stream',lastModified:item.lastModified||Date.now()}));
   }
   if(files.length){pending={projectId,title:'Фотоотчёт',note:'',files};await savePendingReport(projectId,pending.title,pending.note,files);bridge.clearPendingFiles()}
  }catch(error){console.warn('[Ремонт рядом] native file restore failed',error)}
 }
 if(!pending||!pending.files||!pending.files.length)return;
 const form=body.querySelector('#cloudReportForm');if(!form)return;
 form.elements.title.value=pending.title||'Фотоотчёт';form.elements.note.value=pending.note||'';
 try{const dt=new DataTransfer();pending.files.forEach(file=>dt.items.add(file));form.elements.files.files=dt.files}catch(error){console.warn('Could not restore file input',error)}
 const status=form.querySelector('#cloudReportStatus');
 if(status)status.textContent='Восстановлены файлы: '+pending.files.map(file=>file.name).join(', ')+'. Нажми «Загрузить фотоотчёт».';
}'''
if s.count(old)!=1: raise SystemExit("state declaration mismatch")
s=s.replace(old,new)
old="$('#cloudLogout').onclick=async()=>{try{await PortalCloud.signOut()}finally{root.remove();currentProfile=null;activeProject=null;login.classList.remove('hidden')}};"
new="$('#cloudLogout').onclick=async()=>{try{await PortalCloud.signOut()}finally{localStorage.removeItem(MASTER_ACTIVE_PROJECT_KEY);clearPendingReport();if(window.RenovationNativeFiles)window.RenovationNativeFiles.clearPendingFiles();root.remove();currentProfile=null;activeProject=null;login.classList.remove('hidden')}};"
if s.count(old)!=1: raise SystemExit("logout mismatch")
s=s.replace(old,new)
old="async function openMaster(profile){\n const projects=await PortalCloud.listProjects();"
new="async function openMaster(profile){\n localStorage.removeItem(MASTER_ACTIVE_PROJECT_KEY);\n const projects=await PortalCloud.listProjects();"
if s.count(old)!=1: raise SystemExit("openMaster mismatch")
s=s.replace(old,new)
old="async function openMasterProject(profile,projectId){\n const project=await PortalCloud.getProject(projectId);"
new="async function openMasterProject(profile,projectId){\n localStorage.setItem(MASTER_ACTIVE_PROJECT_KEY,projectId);\n const project=await PortalCloud.getProject(projectId);"
if s.count(old)!=1: raise SystemExit("openMasterProject mismatch")
s=s.replace(old,new)
old='<form id="cloudReportForm" class="master-form"><label>Заголовок<input name="title" value="Фотоотчёт"></label><label>Комментарий<input name="note"></label><label>Фотографии<input name="files" type="file" accept="image/*" multiple required></label><button type="submit">Загрузить фотоотчёт</button></form>'
new='<form id="cloudReportForm" class="master-form"><label>Заголовок<input name="title" value="Фотоотчёт"></label><label>Комментарий<input name="note"></label><label>Фотографии<input name="files" type="file" accept="image/*" multiple required></label><p id="cloudReportStatus" role="status" aria-live="polite" style="font-size:12px;color:#52705f"></p><button type="submit">Загрузить фотоотчёт</button></form>'
if s.count(old)!=1: raise SystemExit("report markup mismatch")
s=s.replace(old,new)
old=" body.querySelector('#backProjects').onclick=()=>openMaster(profile);"
new=" body.querySelector('#backProjects').onclick=()=>{localStorage.removeItem(MASTER_ACTIVE_PROJECT_KEY);openMaster(profile)};"
if s.count(old)!=1: raise SystemExit("back handler mismatch")
s=s.replace(old,new)
old=''' body.querySelector('#cloudReportForm').onsubmit=async e=>{e.preventDefault();const form=e.currentTarget,button=form.querySelector('button[type="submit"]');if(button.disabled)return;const files=form.elements.files.files;if(!files||!files.length){alert('Выберите хотя бы одну фотографию.');return}const fd=new FormData(form),label=button.textContent;button.disabled=true;button.textContent='Загружаем фотографии…';try{await PortalCloud.createReport(projectId,fd.get('title'),fd.get('note'),files);await openMasterProject(profile,projectId)}catch(err){alert('Не удалось загрузить фотоотчёт: '+(err.message||String(err)))}finally{if(button.isConnected){button.disabled=false;button.textContent=label}}};'''
new=''' const reportForm=body.querySelector('#cloudReportForm'),reportFiles=body.querySelector('#cloudReportForm').elements.files;
 const reportStatus=reportForm.querySelector('#cloudReportStatus');let pendingReportSave=Promise.resolve();
 const persistSelectedReportFiles=()=>{const selected=Array.from(reportFiles.files||[]);if(!selected.length)return;pendingReportSave=savePendingReport(projectId,reportForm.elements.title.value,reportForm.elements.note.value,selected).then(()=>{if(reportStatus)reportStatus.textContent='Файлы сохранены на устройстве: '+selected.map(file=>file.name).join(', ')}).catch(error=>{console.warn('Pending file save failed',error);if(reportStatus)reportStatus.textContent='Файл выбран. Не закрывай приложение до завершения загрузки.'})};
 reportFiles.addEventListener('change',persistSelectedReportFiles);reportForm.elements.title.addEventListener('input',persistSelectedReportFiles);reportForm.elements.note.addEventListener('input',persistSelectedReportFiles);
 await restorePendingReport(projectId,body);
 reportForm.onsubmit=async e=>{e.preventDefault();const form=e.currentTarget,button=form.querySelector('button[type="submit"]');if(button.disabled)return;const label=button.textContent;button.disabled=true;button.textContent='Загружаем фотографии…';try{await pendingReportSave;let files=Array.from(form.elements.files.files||[]);if(!files.length){let pending=null;try{pending=await readPendingReport(projectId)}catch(error){}if(pending)files=Array.from(pending.files||[])}if(!files.length){alert('Выбери фотографии ещё раз — список файлов пуст.');return}await PortalCloud.createReport(projectId,form.elements.title.value,form.elements.note.value,files);await clearPendingReport(projectId);if(window.RenovationNativeFiles)window.RenovationNativeFiles.clearPendingFiles();await openMasterProject(profile,projectId)}catch(err){if(reportStatus)reportStatus.textContent='Загрузка не завершена. Выбранные файлы сохранены — можно повторить.';alert('Не удалось загрузить фотоотчёт: '+(err.message||String(err)))}finally{if(button.isConnected){button.disabled=false;button.textContent=label}}};'''
if s.count(old)!=1: raise SystemExit("report submit mismatch")
s=s.replace(old,new)
old="  if(profile.role==='master'){\n   await openMaster(profile);\n  }else{"
new="  if(profile.role==='master'){\n   const lastProjectId=localStorage.getItem(MASTER_ACTIVE_PROJECT_KEY);\n   if(lastProjectId){try{await openMasterProject(profile,lastProjectId)}catch(projectError){console.warn('Could not restore last project',projectError);localStorage.removeItem(MASTER_ACTIVE_PROJECT_KEY);await openMaster(profile)}}else await openMaster(profile);\n  }else{"
if s.count(old)!=1: raise SystemExit("session restore mismatch")
s=s.replace(old,new);p.write_text(s)
for file,old,new in [
 ("sw.js","renovation-portal-static-v10","renovation-portal-static-v11"),
 ("index.html","20261206-6","20261206-7")]:
 p=root/file;p.write_text(p.read_text().replace(old,new))
p=root/"tests/smoke.js";s=p.read_text()
a='assert(cloudAuthSource.includes("restoreSavedMasterSession"),"master portal must recover the master workspace after WebView reload");'
b=a+'\nassert(cloudAuthSource.includes("MASTER_ACTIVE_PROJECT_KEY")&&cloudAuthSource.includes("openMasterProject(profile,lastProjectId)"),"master portal must restore selected project after WebView reload");\nassert(cloudAuthSource.includes("savePendingReport")&&cloudAuthSource.includes("restorePendingReport"),"selected report files must survive WebView reload");'
if s.count(a)!=1: raise SystemExit("smoke restore assertion mismatch")
s=s.replace(a,b);p.write_text(s)
print("FRONTEND_PATCH_APPLIED")
