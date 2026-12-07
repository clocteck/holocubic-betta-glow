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
 const N=144,pi=Math.PI;
 function motion(i){
 let t=(i+N)%N, a=t%72, u=Math.min(1,Math.max(0,(a-36)/36)),s=Math.sin(t*2*pi/N);
 let yaw=(t>=72?pi:0)+pi*(u*u*(3-2*u))+.12*Math.sin(t*pi/18);
 b.pose({x:0,y:0,z:0,yaw,pitch:.07*Math.sin(pi*t/18)+.20*Math.sin(pi*u),roll:.14*Math.sin(t*pi/18)});
 b.fish.yawRate=1.95*Math.sin(pi*u);b.fish.tailFreq=5/6;b.fish.tailAmp=.54+.37*Math.sin(pi*u);
 b.step(1/60,r.camera.position);
 }
 for(let i=-90;i<0;i++)motion(i/2);
 window.frame=i=>{for(let k=1;k>=0;k--)motion(i-k/2);r.render({cheap:true});const head=b.uniforms.uSP.value[0].clone().project(r.camera);return [c.toDataURL().split(',')[1],Math.round(head.x*128),Math.round(-head.y*96)]}
 window.icon=()=>{r.resize(144,144,144,144,90000);r.camera.position.set(-.29,-.10,4.30);r.render({cheap:true});return c.toDataURL().split(',')[1]}
 });
 fs.mkdirSync('frames',{recursive:true});
 const noses=[];for(let i=0;i<144;i++){const [data,x,y]=await p.evaluate(i=>window.frame(i),i);noses.push([x,y]);fs.writeFileSync('frames/'+i+'.png',Buffer.from(data,'base64'));if(i%24===0)console.log(i)}
 fs.writeFileSync('noses.json',JSON.stringify(noses));fs.writeFileSync('main.png',Buffer.from(await p.evaluate(()=>window.icon()),'base64'));
 }catch(e){console.error(e);process.exitCode=1}finally{await browser?.close();server.close()}
});
