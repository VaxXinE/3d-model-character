// Lower third: nama + jabatan, kosong = tidak digambar.
export function drawCaption(x,w,h,name,role){if(!name&&!role)return;
  const s=Math.min(w,h)/1080,pad=34*s,left=64*s,base=h-(h>w?150:80)*s,F='"Plus Jakarta Sans",Inter,Arial,sans-serif';
  x.textBaseline='alphabetic';x.font=`700 ${54*s}px ${F}`;const nw=name?x.measureText(name).width:0;x.font=`500 ${34*s}px ${F}`;const rw=role?x.measureText(role).width:0;
  const bw=Math.min(w-left*2,Math.max(nw,rw)+pad*2),bh=(name&&role?152:96)*s;x.fillStyle='rgba(9,20,58,.9)';x.fillRect(left,base-bh,bw,bh);x.fillStyle='#2f7bff';x.fillRect(left,base-bh,bw,6*s);
  x.fillStyle='#fff';if(name){x.font=`700 ${54*s}px ${F}`;x.fillText(name,left+pad,base-bh+68*s,bw-pad*2)}if(role){x.fillStyle='#cfdcff';x.font=`500 ${34*s}px ${F}`;x.fillText(role,left+pad,base-(name?30:34)*s,bw-pad*2)}}
