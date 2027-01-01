'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const l=require('./motion_library.cjs'),a=require('./arya_motion.cjs');
const info={streams:[{codec_type:'video',width:480,height:640}],format:{duration:'5'}};
test('ID traversal rejected',()=>{for(const x of ['../x','/tmp/x','A','a/b',''])assert.throws(()=>l.idCheck(x))});
test('rights gate',()=>{assert.throws(()=>l.rightsCheck('permission',false));assert.throws(()=>l.rightsCheck('unknown',true))});
test('duration and attached image',()=>{assert.throws(()=>l.media({...info,format:{duration:8}}));assert.throws(()=>l.media({...info,streams:[{...info.streams[0],disposition:{attached_pic:1}}]}))});
test('valid metadata',()=>assert.deepEqual(l.media(info),{duration:5,width:480,height:640,has_audio:false}));
test('CLI supports either input, never both',()=>{assert.equal(a.parse(['render','--engine','x','--motion','head-left-v1','--research-only']).motion,'head-left-v1');assert.throws(()=>a.parse(['render','--engine','x','--driver','a','--motion','b','--research-only']));assert.throws(()=>a.parse(['render','--engine','x','--motion','b']))});
test('registry filesystem lifecycle with stub media probe',()=>{
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'arya-library-test-'));
 try{
  const root=path.join(temp,'store'),file=path.join(temp,'fake.mp4');fs.writeFileSync(file,'fixture-not-a-video');
  const opts={id:'head-left-v1',preset:'head-left',file,rights:'self-recorded',confirm:true},deps={root,probeFn:()=>l.media(info),decodeFn:()=>{}};
  const rec=l.register(opts,deps);assert.equal(l.listDrivers(root).length,1);assert.equal(l.resolveDriver(rec.id,{root,forRender:true}).record.sha256,rec.sha256);
  assert.throws(()=>l.register(opts,deps));assert.equal(l.resolveDriver(rec.id,{root}).record.sha256,rec.sha256);
  const later=l.register({...opts,id:'gaze-v1',preset:'gaze'},deps);assert.throws(()=>l.resolveDriver(later.id,{root,forRender:true}));
  assert.throws(()=>l.register({...opts,id:'bad-v1'},{...deps,decodeFn:()=>{throw Error('invalid')}}));assert.equal(fs.existsSync(path.join(root,'bad-v1')),false);
  fs.writeFileSync(l.resolveDriver(rec.id,{root}).file,'tampered');assert.throws(()=>l.resolveDriver(rec.id,{root}));assert.equal(l.listDrivers(root).find(x=>x.id===rec.id).status,'invalid');
  const target=path.join(root,later.id,'driver.mp4');fs.unlinkSync(target);fs.symlinkSync(file,target);assert.throws(()=>l.resolveDriver(later.id,{root}));
 }finally{fs.rmSync(temp,{recursive:true,force:true})}
});
