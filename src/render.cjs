const fs=require('fs'),http=require('http'),{chromium}=require('playwright-core');
const blush=process.argv[2]==='pink';
const grade=blush
 ? 'col = sqrt(lin); float v=max(col.r,max(col.g,col.b)); float blue=smoothstep(.10,.59,col.b-col.r); float light=smoothstep(.52,1.,min(col.r,min(col.g,col.b))); vec3 tint=mix(vec3(1.24,.085,.62),vec3(.075,.79,1.36),blue); col=clamp(v*mix(tint,vec3(1.,.93,1.),.90*light)+vec3(.025*col.r,.19*col.g,.13*col.b),0.,1.);'
 : 'col = sqrt(lin); float blue=smoothstep(.035,.42,col.b-col.r); col=clamp(mix(vec3(dot(col,vec3(.27,.58,.15))),col,1.16)*mix(vec3(1.06,1.,1.02),vec3(.7,1.34,1.42),blue),0.,1.);';
const server=http.createServer((req,res)=>{
 if(req.url==='/favicon.ico'){res.writeHead(204);return res.end()}if(req.url==='/')return res.end('<!doctype html><script type="importmap">{"imports":{"three":"./three.module.js"}}</script><canvas></canvas>');
 const file=req.url.slice(1);if(!/^[a-z.]+\.js$/.test(file)||!fs.existsSync(file)){res.writeHead(404);return res.end()}
 res.setHeader('Content-Type','text/javascript');res.end(fs.readFileSync(file,'utf8').replace('col = sqrt(lin);',grade).replace('moteScene.add(motes);','').replace('GRAIN: 0.03','GRAIN: 0.0').replace('0.72, 0.06, 0.035','0.89, 0.041, 0.024').replace('0.04, 0.20, 0.58','0.033, 0.206, 0.64').replace('const EXPOSURE = 0.55','const EXPOSURE = 0.70'))
});
server.listen(0,'127.0.0.1',async()=>{
 let browser;
 try{
 browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader','--enable-webgl']});
 const p=await browser.newPage();p.on('console',m=>{if(m.type()==='error') console.log(m.text().slice(0,500))});
 await p.goto('http://127.0.0.1:'+server.address().port);
 await p.evaluate(async()=>{
 const {createBetta}=await import('./behaviour.js'),{createRenderer}=await import('./render.js');
 const c=document.querySelector('canvas'),b=createBetta(),r=createRenderer(c,b,Math.random);
 r.resize(256,192,256,192,200000);r.camera.position.set(0,0,4.75);
 // The straight cycle must also be a valid successor of either turn.
 // Sample the original skeleton at 240 Hz. Leave twelve additional poses
 // for the tail to settle before re-entering the periodic straight stroke.
 const pi=Math.PI, tau=2*pi, smooth=x=>x*x*(3-2*x);
 function motion(b,i){
   const side=Math.floor(i/84), local=i-side*84, turn=local>=36;
   const u=turn?(local-36)/48:0;
   const arc=smooth(Math.min(1,u*1.11));
   // Endpoint derivative one on both sides of the 36/48-frame boundary.
   const phase=turn?(48*u-12*smooth(u))/36:local/36;
   const angle=phase*tau, wave=Math.sin(angle);
   const bend=Math.sin(pi*arc);
   b.pose({x:0,y:0,z:0,yaw:pi*(side+arc)+.12*wave,
     pitch:.07*wave+.17*bend*bend,roll:.14*wave-.13*bend*bend});
   b.fish.yawRate=1.12*bend;
   b.fish.tailAmp=.54+.37*bend*bend;
   b.fish.tailFreq=5/6;
   b.fish.tailPhase=angle+.37-tau*b.fish.tailFreq/240;
   if(turn && u>.62){
     const settle=smooth((u-.62)/.38);
     for(let j=0;j<b.fish.kTurn.length;j++) b.fish.kTurn[j]*=1-.052*settle;
   }
   b.step(1/240,r.camera.position);
   // The source shaders use absolute time for fin folds, flutter and
   // breathing. Sample those on a closed orbit, not the global clock.
   const v=b.uniforms;
   v.uTime.value=1.8+.24*wave+.12*Math.sin(2*angle);
   v.uSwayT.value=1.4+.29*wave;
   v.uFlutter.value=.92+.1*Math.cos(angle);
   v.uSpread.value=1+.022*Math.sin(angle-.65);
   v.uPleat.value=1+.085*Math.cos(angle+.4);
   v.uWave.value=1+.07*wave;
   v.uBreath.value=.43*(1-Math.cos(2*angle));
   v.uOper.value=.4*(1-Math.cos(2*angle-1.3));
   v.uMouth.value=.18*v.uBreath.value;
   v.uOverlap.value=Math.cos(pi*(side+arc));
   b.flap.phase.value=6*angle;
 }
 // Sample the fast part of each turn more densely. Project every joint
 // with the same head anchor used by the Lua renderer.
 r.camera.updateMatrixWorld();
 const sample=createBetta(),ticks=[],times=[];
 for(let k=0;k<=168*8;k++){
   motion(sample,k/8);
   const pts=sample.uniforms.uSP.value.map(q=>q.clone().project(r.camera));
   ticks.push(pts.map(q=>[(q.x+.88*pts[0].x)*128,q.y*96]));
 }
 for(const start of [0,84]){
   for(let i=0;i<36;i++)times.push((start+i)*8);
   const a=(start+36)*8,steps=48*8,cost=[0];
   for(let j=1;j<=steps;j++){
     const prev=ticks[a+j-1];
     const speed=Math.max(...ticks[a+j].map(([x,y],k)=>Math.hypot(x-prev[k][0],y-prev[k][1])));
     const edge=Math.min(1,j/52,(steps-j)/52);
     cost.push(cost[j-1]+(1-edge)*.78+edge*(.32+speed));
   }
   let k=0;
   for(let j=0;j<48;j++){
     const target=cost[steps]*j/48;
     while(k<steps && (cost[k]+cost[k+1])/2<target)k++;
     times.push(a+k);
   }
 }
 let next=0;
 window.frame=i=>{
   while(next<=times[i])motion(b,next++/8);
   r.render({cheap:true});
   const joints=b.uniforms.uSP.value.map(q=>q.clone().project(r.camera));
   const head=joints[0],tail=joints[joints.length-1];
   return [c.toDataURL().split(',')[1],Math.round(head.x*128),Math.round(-head.y*96),tail.x*128,-tail.y*96];
 };
 window.icon=()=>{r.resize(144,144,144,144,90000);r.camera.position.set(-.29,-.10,4.30);r.render({cheap:true});return c.toDataURL().split(',')[1]}
 });
 fs.mkdirSync('frames',{recursive:true});
 const noses=[];for(let i=0;i<168;i++){const [data,x,y,tx,ty]=await p.evaluate(i=>window.frame(i),i);noses.push([x,y,tx,ty]);fs.writeFileSync('frames/'+i+'.png',Buffer.from(data,'base64'));if(i%24===0)console.log(i)}
 fs.writeFileSync('noses.json',JSON.stringify(noses));fs.writeFileSync('main.png',Buffer.from(await p.evaluate(()=>window.icon()),'base64'));
 }catch(e){console.error(e);process.exitCode=1}finally{await browser?.close();server.close()}
});
