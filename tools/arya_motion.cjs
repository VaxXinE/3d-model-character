'use strict';
// Arya local research adapter. Node 18+, no npm packages.
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto'), cp=require('node:child_process'), os=require('node:os');
const ROOT=path.resolve(__dirname,'..');
const library=require('./motion_library.cjs');
const UP='d5361f4806c14fe2051eecb1dd5a89930f46db0d';
const REV='9c6a887c659e0e5e5cae799ac8a9f867b8a93edd';
const MASTER={
 'assets/master/arya-c04.png':['b29afc940ef9886396f34100278a94fde47243e2c6a213e6f73ad1f6a62194bf',2300785],
 'assets/master/arya-r3-sheet.png':['83fab3fb654a1a7c0171c864fb2a701357670a17967a76c9d1c9e7f812b78519',2277476]
};
const WEIGHTS=['appearance_feature_extractor','landmark','motion_extractor','spade_generator','stitching','stitching_eye','stitching_lip','warping_module'].map(n=>'liveportrait_mlx/'+n+'.npz');
function must(ok,msg){if(!ok)throw Error(msg)}
function parse(argv){
 const [mode,...args]=argv;must(['doctor','render'].includes(mode),'Usage: doctor|render --engine PATH [--driver FILE | --motion ID] --research-only');
 const o={mode};for(let i=0;i<args.length;i++){const k=args[i];if(k==='--research-only'){must(!o.research,'Duplicate option');o.research=true;continue}
 must(['--engine','--driver','--motion'].includes(k),'Unknown option '+k);const key=k.slice(2);must(!o[key]&&args[i+1]&&!args[i+1].startsWith('--'),'Missing/duplicate '+k);o[key]=args[++i]}
 must(o.engine,'--engine required');if(mode==='render')must(Boolean(o.driver)!==Boolean(o.motion)&&o.research,'Render requires exactly one of --driver or --motion, and --research-only');else must(!o.driver&&!o.motion&&!o.research,'Doctor only accepts --engine');return o;
}
function validMedia(info,min,max){
 const v=info.streams?.filter(s=>s.codec_type==='video')??[];const duration=Number(info.format?.duration);
 must(v.length===1,'Exactly one video stream required');
 must(Number.isFinite(duration)&&duration>=min&&duration<=max,'Invalid duration: '+duration);
 must(Number.isInteger(v[0].width)&&Number.isInteger(v[0].height)&&v[0].width>=128&&v[0].height>=128&&v[0].width<=4096&&v[0].height<=4096,'Invalid dimensions');
 return {duration,width:v[0].width,height:v[0].height,codec:v[0].codec_name,audio:info.streams.some(s=>s.codec_type==='audio')};
}
function outputCommand(source,driver,config){return ['run.py','--cfg',config,'--src_image',source,'--dri_video',driver,'--paste-back','--mlx-profile','quality','--driving-option','pose-friendly','--relative-motion','--stitching','--crop-driving-video','--animation-region','all']}
function run(cmd,args,opts={}){const r=cp.spawnSync(cmd,args,{encoding:'utf8',timeout:opts.timeout??120000,maxBuffer:16*1024*1024,cwd:opts.cwd,env:opts.env,stdio:opts.live?'inherit':'pipe'});must(!r.error&&r.status===0,cmd+' failed: '+(r.error?.message??r.stderr??r.status));return (r.stdout??'').trim()}
function fileHash(p){must(fs.statSync(p).isFile(),'Not a file: '+p);const h=crypto.createHash('sha256'),fd=fs.openSync(p,'r'),buf=Buffer.alloc(1024*1024);try{let n;while((n=fs.readSync(fd,buf,0,buf.length,null))>0)h.update(buf.subarray(0,n))}finally{fs.closeSync(fd)}return h.digest('hex')}
function checkMaster(){const lock=JSON.parse(fs.readFileSync(path.join(ROOT,'assets/identity-lock.json'),'utf8'));must(lock.baseline==='C04 + R3'&&lock.assets.length===2,'Invalid identity manifest');for(const [name,[hash,size]] of Object.entries(MASTER)){const r=lock.assets.find(x=>x.path===name),p=path.join(ROOT,name);must(r?.sha256===hash&&r.bytes===size,'Identity manifest mismatch');must(fs.realpathSync(p).startsWith(fs.realpathSync(ROOT)+path.sep)&&fs.statSync(p).size===size&&fileHash(p)===hash,'Identity asset mismatch: '+name)}
 const m=JSON.parse(fs.readFileSync(path.join(ROOT,'assets/motion/motion-lock.json'),'utf8'));must(m.approved_motion?.stage==='V0.3-M02'&&m.overall_motion_validated===false,'Motion baseline mismatch');
 const review=JSON.parse(fs.readFileSync(path.join(ROOT,'docs/reviews/V03_M02.json'),'utf8'));must(review.decision==='owner_approved'&&Object.values(review.ratings).length===7&&Object.values(review.ratings).every(n=>n>=9),'M02 approval missing');
}
function preflight(o){
 must(process.platform==='darwin'&&process.arch==='arm64','Requires native Apple Silicon macOS, not Rosetta/Linux');
 checkMaster();const engine=fs.realpathSync(o.engine);
 must(run('git',['rev-parse','HEAD'],{cwd:engine})===UP,'Engine commit mismatch');
 must(!run('git',['status','--porcelain','--untracked-files=no'],{cwd:engine}),'Tracked engine files modified');
 const python=path.join(engine,'.venv/bin/python');must(fs.existsSync(python),'Install locked upstream environment first');
 run(python,['-c','import sys,platform; assert sys.version_info >= (3,11) and platform.machine()=="arm64"'],{cwd:engine});
 run('ffmpeg',['-version']);run('ffprobe',['-version']);
 const checkpoint=path.join(engine,'checkpoints'),hashes={};
 for(const rel of WEIGHTS){const p=path.join(checkpoint,rel);must(fs.existsSync(p)&&fs.statSync(p).size>0,'Missing weight '+rel);hashes[rel]=fileHash(p)}
 return {engine,python,checkpoint,hashes};
}
function probe(p){return JSON.parse(run('ffprobe',['-v','error','-show_streams','-show_format','-of','json',p]))}
function main(argv){
 const o=parse(argv),e=preflight(o);if(o.mode==='doctor'){console.log(JSON.stringify({status:'preflight_passed_not_inference',engine_commit:UP,weights_candidate_revision:REV,weight_hashes:e.hashes,ram_bytes:os.totalmem()},null,2));return}
 const registered=o.motion?library.resolveDriver(o.motion,{forRender:true}):null;
 const driver=fs.realpathSync(registered?registered.file:o.driver);must(/\.(mp4|mov|webm)$/i.test(driver)&&fs.statSync(driver).size<=100*1024*1024,'Driver must be MP4/MOV/WebM <=100MiB');
 const originalDriverHash=fileHash(driver);
 if(registered)must(originalDriverHash===registered.record.sha256,'Driver changed before render');
 const input=validMedia(probe(driver),4.5,5.5);
 const folder=path.join(ROOT,'build','arya-motion');fs.mkdirSync(folder,{recursive:true});const job=fs.mkdtempSync(path.join(folder,'m03-'));
 const normalized=path.join(job,'driver.mp4'),out=path.join(job,'arya-m03-local.mp4');
 const source=path.join(ROOT,'assets/master/arya-c04.png'),cfg=path.join(ROOT,'configs/arya-human-mlx.yaml');
 const lock=path.join(e.engine,'.arya-benchmark-lock');fs.mkdirSync(lock);
 try{
 run('ffmpeg',['-nostdin','-v','error','-i',driver,'-map','0:v:0','-an','-map_metadata','-1','-vf','fps=24,scale=trunc(iw/2)*2:trunc(ih/2)*2','-c:v','libx264','-pix_fmt','yuv420p',normalized]);
 const results=path.join(e.engine,'results');const before=new Set(fs.existsSync(results)?fs.readdirSync(results):[]);
 const env={...process.env,HF_HUB_OFFLINE:'1',HF_HUB_DISABLE_TELEMETRY:'1',FLIP_CHECKPOINT_DIR:e.checkpoint,FLIP_MLX_WEIGHTS_REVISION:REV,FLIP_MLX_WEIGHTS_REPO:'ivanfioravanti/FasterLivePortrait-MLX-weights'};
 for(const key of Object.keys(env))if(key.startsWith('FLP_MLX_')||key==='PYTHONPATH'||key==='PYTHONHOME')delete env[key];
 const args=outputCommand(source,normalized,cfg),start=Date.now();run(e.python,args,{cwd:e.engine,env,live:true,timeout:30*60*1000});
 const suffix=path.basename(source)+'-'+path.basename(normalized)+'-org.mp4';
 const candidates=fs.readdirSync(results).filter(n=>!before.has(n)).map(n=>path.join(results,n,suffix)).filter(p=>fs.existsSync(p));
 must(candidates.length===1,'Expected one new original-space output; inspect upstream results');
 run('ffmpeg',['-nostdin','-v','error','-i',candidates[0],'-map','0:v:0','-an','-map_metadata','-1','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',out]);
 const output=validMedia(probe(out),4.3,5.7);must(!output.audio&&output.codec==='h264'&&Math.abs(output.duration-input.duration)<=0.35,'Output technical regression');
 run('ffmpeg',['-nostdin','-v','error','-xerror','-i',out,'-map','0:v:0','-f','null','-']);
 checkMaster();must(fileHash(driver)===originalDriverHash,'Driver changed during render');
 if(registered)library.resolveDriver(o.motion,{forRender:true});
 const report={stage:'V0.3-M03-local',status:'rendered_pending_visual_review',engine_commit:UP,weights_candidate_revision:REV,actual_weight_sha256:e.hashes,source_sha256:MASTER['assets/master/arya-c04.png'][0],driver_sha256:originalDriverHash,motion_library:registered?{id:registered.record.id,preset_id:registered.record.preset_id,gate:registered.record.gate,rights:registered.record.rights,record_status:registered.record.status}:null,normalized_driver_sha256:fileHash(normalized),output_sha256:fileHash(out),output,elapsed_seconds:(Date.now()-start)/1000,research_only:true,main_merge_authorized:false};
 fs.writeFileSync(path.join(job,'report.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});console.log(out);console.log(JSON.stringify(report,null,2));
 }finally{fs.rmdirSync(lock)}
}
module.exports={parse,validMedia,outputCommand};
if(require.main===module){try{main(process.argv.slice(2))}catch(e){console.error('BLOCKED: '+e.message);process.exitCode=1}}
