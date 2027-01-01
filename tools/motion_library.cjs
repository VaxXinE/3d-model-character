'use strict';
// Local driver registry. No dependencies, network calls, or automatic uploads.
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto'), cp=require('node:child_process');
const ROOT=path.resolve(__dirname,'..'), STORE=path.join(ROOT,'motion-drivers');
const CATALOG=require('../assets/motion/motion-catalog.json');
function must(ok,msg){if(!ok)throw Error(msg)}
function idCheck(id){must(typeof id==='string'&&/^[a-z0-9][a-z0-9-]{0,47}$/.test(id),'Invalid ID: use 1–48 lowercase letters, digits, hyphens');return id}
function preset(id){const p=CATALOG.presets.find(x=>x.id===id);must(p,'Unknown preset: '+id);return p}
function rightsCheck(rights,confirm){must(CATALOG.constraints.driver_rights.includes(rights)&&confirm===true,'Driver rights attestation required');return rights}
function digest(p){const h=crypto.createHash('sha256'),fd=fs.openSync(p,'r'),buf=Buffer.alloc(1024*1024);try{let n;while((n=fs.readSync(fd,buf,0,buf.length,null))>0)h.update(buf.subarray(0,n))}finally{fs.closeSync(fd)}return h.digest('hex')}
function media(info){
 const streams=info.streams??[], v=streams.filter(x=>x.codec_type==='video'),duration=Number(info.format?.duration);
 must(v.length===1&&!v[0].disposition?.attached_pic,'One real video stream required');
 must(Number.isFinite(duration)&&duration>=4.5&&duration<=5.5,'Driver must be 4.5–5.5 seconds');
 must(Number.isInteger(v[0].width)&&Number.isInteger(v[0].height)&&v[0].width>=128&&v[0].height>=128&&v[0].width<=4096&&v[0].height<=4096,'Invalid driver dimensions');
 return {duration,width:v[0].width,height:v[0].height,has_audio:streams.some(x=>x.codec_type==='audio')};
}
function probe(p){const r=cp.spawnSync('ffprobe',['-v','error','-show_streams','-show_format','-of','json',p],{encoding:'utf8',timeout:30000,maxBuffer:1024*1024});must(!r.error&&r.status===0,'ffprobe failed');return media(JSON.parse(r.stdout))}
function decode(p){const r=cp.spawnSync('ffmpeg',['-nostdin','-v','error','-xerror','-i',p,'-map','0:v:0','-f','null','-'],{encoding:'utf8',timeout:120000,maxBuffer:1024*1024});must(!r.error&&r.status===0,'Driver video failed decode')}
function storeRoot(root,create=false){if(create)fs.mkdirSync(root,{recursive:true,mode:0o700});must(fs.lstatSync(root).isDirectory()&&!fs.lstatSync(root).isSymbolicLink(),'Unsafe driver store');return fs.realpathSync(root)}
function directFile(p){const s=fs.lstatSync(p);must(s.isFile()&&!s.isSymbolicLink(),'Expected regular non-symlink file');return s}
function validateRecord(r,id){
 idCheck(id);must(r.schema_version===1&&r.id===id&&r.baseline===CATALOG.baseline,'Invalid driver record');
 const p=preset(r.preset_id);must(r.gate===p.gate&&r.scope==='research-only','Driver scope mismatch');
 rightsCheck(r.rights,r.rights_attested);
 must(/^[a-f0-9]{64}$/.test(r.sha256)&&Number.isSafeInteger(r.bytes)&&r.bytes>0&&r.bytes<=104857600,'Invalid driver integrity record');
 must(['.mp4','.mov','.webm'].includes(r.extension),'Invalid extension');
 must(r.file==='driver'+r.extension,'Unexpected driver path');
 return p;
}
function resolveDriver(id,{root=STORE,forRender=false}={}){
 idCheck(id);const dir=path.join(storeRoot(root),id);
 must(fs.lstatSync(dir).isDirectory()&&!fs.lstatSync(dir).isSymbolicLink(),'Unsafe motion directory');
 const rec=path.join(dir,'record.json');must(directFile(rec).size<=16384,'Record too large');
 const r=JSON.parse(fs.readFileSync(rec,'utf8')),p=validateRecord(r,id);
 if(forRender)must(p.render_enabled===true,'Preset not enabled for current render gate: '+p.id);
 const file=path.join(dir,r.file),st=directFile(file);
 must(st.size===r.bytes&&digest(file)===r.sha256,'Driver integrity mismatch');
 return {file,record:r,preset:p};
}
function register(o,{root=STORE,probeFn=probe,decodeFn=decode}={}){
 const id=idCheck(o.id),p=preset(o.preset),rights=rightsCheck(o.rights,o.confirm);
 const source=fs.realpathSync(o.file),st=directFile(source),ext=path.extname(source).toLowerCase();
 must(['.mp4','.mov','.webm'].includes(ext)&&st.size>0&&st.size<=104857600,'Expected MP4/MOV/WebM <=100MiB');
 const dir=path.join(storeRoot(root,true),id);fs.mkdirSync(dir,{mode:0o700}); // exclusive; never replace
 try{
  const name='driver'+ext,dst=path.join(dir,name);
  fs.copyFileSync(source,dst,fs.constants.COPYFILE_EXCL);fs.chmodSync(dst,0o600);
  const copied=directFile(dst);must(copied.size>0&&copied.size<=104857600,'Copied driver too large');
  const metadata=probeFn(dst);decodeFn(dst);
  const record={schema_version:1,id,preset_id:p.id,gate:p.gate,baseline:CATALOG.baseline,scope:'research-only',rights,rights_attested:true,sha256:digest(dst),bytes:copied.size,extension:ext,file:name,metadata,status:'registered_not_visually_validated',created_at:new Date().toISOString()};
  validateRecord(record,id);fs.writeFileSync(path.join(dir,'record.json'),JSON.stringify(record,null,2)+'\n',{flag:'wx',mode:0o600});return record;
 }catch(e){fs.rmSync(dir,{recursive:true,force:true});throw e}
}
function listDrivers(root=STORE){if(!fs.existsSync(root))return [];const r=storeRoot(root);return fs.readdirSync(r).sort().map(id=>{try{return resolveDriver(id,{root:r}).record}catch(e){return {id,status:'invalid',error:e.message}}})}
function parse(argv){
 const [mode,...args]=argv;must(['catalog','list','register','verify'].includes(mode),'Use catalog|list|register|verify');const o={mode};
 const allowed=mode==='register'?['id','preset','file','rights']:mode==='verify'?['id']:[];
 for(let i=0;i<args.length;i++){const k=args[i];if(k==='--confirm-rights'&&mode==='register'){must(!o.confirm,'Duplicate confirmation');o.confirm=true;continue}
 const key=k.slice(2);must(k.startsWith('--')&&allowed.includes(key)&&!o[key]&&args[i+1]&&!args[i+1].startsWith('--'),'Invalid option '+k);o[key]=args[++i]}
 for(const k of allowed)must(o[k],'Missing --'+k);return o;
}
function main(argv){const o=parse(argv);let result;
 if(o.mode==='catalog')result=CATALOG;
 if(o.mode==='list')result=listDrivers();
 if(o.mode==='register')result=register(o);
 if(o.mode==='verify')result=resolveDriver(o.id).record;
 console.log(JSON.stringify(result,null,2));
}
module.exports={idCheck,preset,rightsCheck,media,validateRecord,resolveDriver,register,listDrivers,parse};
if(require.main===module){try{main(process.argv.slice(2))}catch(e){console.error('BLOCKED: '+e.message);process.exitCode=1}}
