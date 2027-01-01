// Render video: node render.mjs audio.mp3 keluar.mp4 [--view 9:16|3:4|1:1|16:9] [--fps 25] [--name "Nama"] [--role "Jabatan"]
// Butuh: ffmpeg dan paket playwright (npm i playwright && npx playwright install chromium).
import http from 'http';import fs from 'fs';import path from 'path';import {spawn,execFileSync} from 'child_process';import {createRequire} from 'module';import {fileURLToPath} from 'url';
const {chromium}=createRequire(import.meta.url)('playwright'),root=path.dirname(fileURLToPath(import.meta.url));
const arg=process.argv.slice(2),opt=(k,d)=>{const i=arg.indexOf('--'+k);return i<0?d:arg.splice(i,2)[1]};
const view=opt('view','9:16'),fps=+opt('fps',25),name=opt('name',''),role=opt('role',''),[audio,out]=arg;if(!audio||!out){console.error('Pakai: node render.mjs audio.mp3 keluar.mp4 [--view 9:16]');process.exit(1)}
const pcm=execFileSync('ffmpeg',['-v','error','-i',audio,'-ac','1','-ar','16000','-f','f32le','-'],{maxBuffer:1<<30});
const mime={'.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg'};
const srv=http.createServer((q,r)=>{const u=q.url.split('?')[0];if(u==='/')return r.setHeader('content-type','text/html'),r.end('<canvas></canvas>');if(u==='/pcm')return r.end(pcm);
  const f=path.join(root,path.normalize(u));if(!f.startsWith(root)||!fs.existsSync(f)){r.statusCode=404;return r.end()}r.setHeader('content-type',mime[path.extname(f)]||'application/octet-stream');fs.createReadStream(f).pipe(r)});
await new Promise(k=>srv.listen(0,'127.0.0.1',k));
const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
try{const pg=await br.newPage();await pg.goto(`http://127.0.0.1:${srv.address().port}/`);
  const dur=await pg.evaluate(async o=>{const [{createPresenter,VIEWS},{analyse},{drawCaption}]=await Promise.all([import('/presenter.js'),import('/lipsync.js'),import('/caption.js')]);
    const c=document.querySelector('canvas'),P=await createPresenter(c),tr=analyse(new Float32Array(await (await fetch('/pcm')).arrayBuffer()),16000),k=document.createElement('canvas'),x=k.getContext('2d');
    window.shot=t=>{P.draw(t,tr,{view:o.view});k.width=c.width;k.height=c.height;x.drawImage(c,0,0);drawCaption(x,k.width,k.height,o.name,o.role);return k.toDataURL('image/jpeg',.94).split(',')[1]};return tr.duration},{view,name,role});
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-framerate',fps,'-i','-','-i',audio,'-map','0:v','-map','1:a','-c:v','libx264','-crf','18','-preset','medium','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',out],{stdio:['pipe','inherit','inherit']});
  const n=Math.ceil(dur*fps);for(let i=0;i<n;i++){const b=Buffer.from(await pg.evaluate(t=>shot(t),i/fps),'base64');if(!ff.stdin.write(b))await new Promise(r=>ff.stdin.once('drain',r));if(i%50===0)console.log(`${i}/${n}`)}
  ff.stdin.end();const code=await new Promise(r=>ff.on('close',r));if(code)throw Error('ffmpeg gagal: '+code);console.log('Selesai:',out)}
finally{await br.close();srv.close()}
