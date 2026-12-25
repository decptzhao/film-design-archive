// Model material baker. Do not write to the archived scan, the SVG print master, or the registration atlas.
const sh=require('sharp'),fs=require('fs')
sh.concurrency(1);sh.cache(false)
const config=require(process.cwd()+'/input.json'), c=require(process.cwd()+'/print-cleanup.json')
async function run(){
 const {data:src,info:{width:w,height:h}}=await sh('atlas.png').removeAlpha().raw().toBuffer({resolveWithObject:true})
 const out=Buffer.from(src),diff=(i,j)=>Math.max(Math.abs(src[i]-src[j]),Math.abs(src[i+1]-src[j+1]),Math.abs(src[i+2]-src[j+2]))
 let repaired=0,leveled=0,margin=0
 // Per-ink estimates sampled inside each face. Protect short type strokes, barcodes, patterned areas and scan evidence.
 const paint=(x0,y0,X,Y)=>{
 const mid=(x,y)=>3*(x+w*y),clamp=(n,a,b)=>Math.max(a,Math.min(n,b))
 const offsets=[-3,-2,0,2,3,2,0,-2],lo=[0,-2,-3,-2,0,2,3,2]
 for(let y=y0;y<Y;y++)for(let x=x0;x<X;x++){
  let i=mid(x,y),d=Math.min(x-x0,X-1-x,y-y0,Y-1-y),u=clamp(x,x0+17,X-18),v=clamp(y,y0+17,Y-18),j=mid(u,v)
  if(d<20){
   const px=Math.max(src[i],src[i+1],src[i+2]),pl=Math.min(src[i],src[i+1],src[i+2])
   if((d<=5||pl>177&&px-pl<34)&&(diff(i,j)>11)){
    let same=0,white=0,closest=1000,best=j
    for(let a=0;a<8;a++){
     let index=mid(u+offsets[a],v+lo[a])
     if(diff(j,index)<27)same++
     if(src[index]+src[index+1]+src[index+2]>655)white++
    }
    if(same>=7 && (d<5||white==0)){
     for(let a=0;a<3;a++)out[i+a]=src[j+a]
     margin++; continue
    }
   }
  }
  if(d<15){
   // A plain field at the edge uses that local ink in place of cracks or the scanner fringe.
   let ok=0;for(let a=0;a<8;a++)if(diff(j,mid(u+offsets[a],v+lo[a]))<22)ok++
   if(ok>=7 || d<=2&&ok>=5){
    let t=d<=7?1:(15-d)/8
    if(diff(i,j)>15 && (d<7||diff(i,j)<90||ok===8)) {for(let a=0;a<3;a++)out[i+a]=Math.round(src[j+a]*t+src[i+a]*(1-t));margin++;continue}
   }
  }
  let vals=[0,0,0],z=0,j0=0,matches=0,lum=0
  for(let a=0;a<8;a++){
   let pp=mid(x+offsets[a],y+lo[a])
   if(diff(i,pp)<20){z++;vals[0]+=src[pp];vals[1]+=src[pp+1];vals[2]+=src[pp+2]}
   if(a===0)j0=pp
   if(diff(j0,pp)<14)matches++
  }
  if(z>=6){for(let a=0;a<3;a++)out[i+a]=Math.round(src[i+a]*.35+vals[a]/z*.65);leveled++}
  else if(matches===8&&z===0 && diff(i,j0)<68 && diff(i,j0)>16){
   // Small isolated marks in an otherwise uniform ink. No extrapolation over a label.
   let cnt=0;for(let yy=-1;yy<=1;yy++)for(let xx=-1;xx<=1;xx++)if(diff(mid(x+xx,y+yy),j0)<18)cnt++
   if(cnt>=5){for(let a=0;a<3;a++)out[i+a]=src[j0+a];repaired++}
  }
 }
}
let [a,b]=config.fold_grid_x,ys=config.fold_grid_y,s=config.side_max_px
for(let q=0;q<4;q++)paint(a,ys[q],b,ys[q+1])
for(let [u,v] of [[a-s,a],[b,b+s]])paint(u,ys[1],v,ys[2])
await sh(out,{raw:{width:w,height:h,channels:3}}).png({compressionLevel:4}).toFile('atlas.png')
config.source_notes="Registered from an intact 35 mm pack scan. Ink levels, plain-field scuffs and edge wear treated on the 3D material only. Hybrid artwork preserves source printing. Check fine text, creases, ink color, closure and dimensions against physical evidence."
fs.writeFileSync('input.json',JSON.stringify(config,null,2));fs.writeFileSync('print-cleanup.json',JSON.stringify({registration:c,method:"Six-face stock reconditioning. Use same-face local inks, protect type, photos and barcodes. No synthesized text. Physical color and remaining wear require review.",edge_samples:margin,leveled_samples:leveled,isolated:repaired,source:"atlas-before-cleanup.png",candidate:"atlas.png",status:"Pending review"},null,2))
}
run().catch(e=>{console.error(e);process.exitCode=1})
