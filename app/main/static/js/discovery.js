(() => {
 const modal=document.getElementById('resume')
 const {captions,chapters,controls}=JSON.parse(document.getElementById('video-text').textContent)
 document.getElementById('mute').textContent=controls[4]

 const q=s=>document.querySelector('.movie '+s),c=q('canvas').getContext('2d'),a=q('audio'),seek=q('input'),play=q('#play'),finish=q('#finish')
 const ink='#192e40',blue='#26647a',teal='#158d88',red='#aa3436',yellow='#ffbd48',cream='#fff0d6',white='#fffcf4',skin='#efa373',pi=Math.PI,S=Math.sin,C=Math.cos
 function box(x,y,w,h,f,r=0){c.fillStyle=f;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}
 function dot(x,y,r,f){c.fillStyle=f;c.beginPath();c.arc(x,y,r,0,2*pi);c.fill()}
 function line(f,w,...v){c.strokeStyle=f;c.lineWidth=w;c.beginPath();c.moveTo(v[0],v[1]);for(let i=2;i<v.length;i+=2)c.lineTo(v[i],v[i+1]);c.stroke()}
 function label(x,y,s,size,col){c.fillStyle=col;c.font='bold '+size+'px Roboto, sans-serif';c.fillText(s,x,y)}
 function at(x,y,z,fn,angle=0){c.save();c.translate(x,y);c.rotate(angle);c.scale(z,z);fn();c.restore()}
 function cog(x,y,z,t){at(x,y,z,()=>{for(let i=0;i<12;i++){c.rotate(pi/6);box(-5,-41,10,16,blue,2)}dot(0,0,33,blue);dot(0,0,23,ink);dot(0,0,10,yellow);line(ink,4,-4,0,4,0)},t)}
 function person(x,y,z,t,role=0,walk=0,point=0){
 at(x,y,z,()=>{
 let shirt=[red,teal,blue][role],face=[skin,'#985437','#f8bd89'][role],s=S(t*9)*walk
 dot(0,-1,2,ink)
 for(let side of [-1,1]){
 let foot=side*(15+24*s),lift=Math.max(0,side*C(t*9)*walk)*13
 line(t>=15&&t<20?"#4984a1":ink,19,side*10,-72,side*13+foot*.25,-39-lift,foot,-10-lift);line('#112132',13,foot-3,-7-lift,foot+10,-7-lift)}
 c.translate(0,-Math.abs(s)*5+S(t*3)*1.5)
 line(shirt,18,-20,-124,-35,-98,-29-s*15,-76);dot(-29-s*15,-73,9,face)
 box(-27,-143,54,82,shirt,15);box(-27,-90,54,7,yellow);box(-10,-153,21,21,face,6)
 box(-25,-196,56,55,face,20);box(-28,-194,17,39,ink,8);dot(-10,-166,7,face);dot(30,-164,5,face)
 if(!role){box(-4,-176,21,15,ink,5);box(-1,-173,15,9,white,3);line(ink,3,-12,-173,0,-171);box(20,-176,12,14,ink,4);box(22,-173,8,8,white,3)}
 if(t%3.3>.12){dot(10,-169,2.7,ink);dot(27,-169,2.4,ink)}
 line(ink,2,12,-154,18,-152,22,-154)
 let hat=[yellow,white,'#ff8154'][role]
 c.beginPath();c.arc(0,-186,31,pi,2*pi);c.fillStyle=hat;c.fill();box(-33,-190,73,9,hat,4);box(-6,-220,11,30,hat,4);line('#ffffff88',4,-19,-199,-12,-207)
 let h=point*(.85+.11*S(t*4)),ex=32+20*h,ey=-104-22*h,hx=34+49*h+15*s,hy=-79-71*h+4*S(t*4)
 line(shirt,19,17,-128,ex,ey,hx,hy);dot(hx,hy,10,face);if(point)line(face,6,hx,hy,hx+13,hy-8)
 }) }
 function mill(t){
 box(0,0,800,400,'#f8e6c6');dot(660,95,58,'#ffce77')
 for(let j=0;j<7;j++){let x=j*135;box(x,123,128,190,'#b3c9c4');line('#87aaa8',7,x,123,x+126,63,x+126,120);for(let n=0;n<3;n++)box(x+12+37*n,139,31,56,'#e1ede1',2)}
 box(0,259,800,141,'#789b9e');box(0,311,800,89,'#486873')
 for(let j=0;j<9;j++)line('#62828a',2,400+(j-4)*90,311,400+(j-4)*140,400)
 for(let j=0;j<3;j++){let x=380+j*155;box(x,202,139,110,ink,10);box(x+9,212,121,88,blue,6);for(let k=0;k<4;k++)box(x+22,227+10*k,45,4,ink,2);dot(x+97,232,8,j==1?yellow:'#75eac4')}
 box(0,78,800,14,ink);for(let j of [16,335,764])box(j,0,12,315,ink)
 }
 function belt(t,bad=false){
 for(let x of [300,675])box(x,293,20,65,ink)
 box(242,263,560,40,ink,18)
 for(let j=0;j<14;j++)at(264+40*j,283,1,()=>{dot(0,0,13,'#adc6c5');line(blue,4,-7,0,7,0)},t*3)
 for(let j=0;j<4;j++){let x=252+((j*158+t*56)%632);box(x,219,94,44,yellow,6);box(x,250,94,13,'#ce7039',3);box(x+39,219,14,19,cream);if(bad&&j==1)line(red,5,x+62,220,x+54,232,x+67,236,x+60,250)}
 }
 function frame(T){
 let k=Math.min(5,Math.floor(T/5)),u=T-k*5,b=Math.min(1,u/1.6),f=1-(1-b)**3
 c.setTransform(2,0,0,2,0,0);c.lineCap='round';c.lineJoin='round'
 if(k<3||k===5)mill(T)
 else{box(0,0,800,400,ink);for(let j=0;j<800;j+=32)for(let y=0;y<400;y+=32)dot(j,y,1.3,'#385566')}
 if(k===0){box(405,113,282,150,ink,15);cog(485,184,1.43,T);cog(582,183,1.05,-T*1.36+.2);belt(T);person(-34+193*Math.min(1,u/2.5),365,1.15,T,0,u<2.5?1:0,u>2.5?1:0)}
 if(k===1||k===5){
 belt(T);if(k===5){box(366,98,216,103,ink,10);line('#67dfc4',5,386,162,414,143,439,171,466,124,488,144,518,144);dot(546,145,20,teal);line(white,5,536,145,544,153,557,137)}
 person(74+22*f,365,.9,T,1,0,.5);person(222,372,1.13,T,0,0,1);c.save();c.translate(815-158*f,365);c.scale(-1,1);person(0,0,1.04,T,2,0,u>2?.9:.2);c.restore()
 if(k===1){box(346,112,218,82,white,12);for(let i=0;i<3;i++){dot(385+i*68,153,22,i<=u?teal:'#c0d0cc');if(i<=u)line(white,5,375+i*68,153,383+i*68,161,395+i*68,145)}}
 }
 if(k===2){
 let time=Math.min(1.7,u);belt(time,true);person(157,368,1.12,T,0,0,1)
 let x=300+264*f,y=140+90*f
 line(ink,21,x-62,y+48,x-152,y+117);dot(x,y,91,ink);dot(x,y,83,white);c.save();c.beginPath();c.arc(x,y,76,0,7);c.clip();c.translate(x,y);c.scale(2,2);c.translate(-x,-y);belt(time,true);c.restore();line(white,6,x-61,y-32,x-45,y-52)
 }
 if(k===3){
 box(21,358,213,10,blue,5);person(124,365,1.07,T,0,0,1)
 box(275,76,475,240,'#254658',18)
 for(let j=0;j<4;j++)line('#395c6e',2,303,116+j*52,720,116+j*52)
 let prev;for(let j=0;j<=Math.min(90,u*24);j++){let x=305+j*4.5,y=220+S(j/5)*17+S(j/2)*8-106*Math.exp(-((j-48)**2)/35);if(prev)line('#63e2c7',4,...prev,x,y);prev=[x,y];if(j%12===0)dot(x,y,j===48?10:5,yellow)}
 for(let j=0;j<6;j++){let x=320+j*72;box(x,338,45,23,yellow,4);dot(x+22,349-((T*69+j*20)%54),4,white)}
 }
 if(k===4){
 let nodes=[3,5,4,2].map((n,i)=>Array.from({length:n},(_,j)=>[94+i*165,209+(j-(n-1)/2)*61+S(T*2+j)*6]))
 nodes.forEach((cols,i)=>cols.forEach(([x,y],j)=>{if(i<3)for(let [X,Y] of nodes[i+1]){line('#3e6878',2,x,y,X,Y);let p=(u*.8+i*.25+j*.2)%1;dot(x+(X-x)*p,y+(Y-y)*p,3,yellow)}}))
 nodes.forEach((cols,i)=>cols.forEach(([x,y],j)=>{dot(x,y,16,teal);dot(x,y,8,S(T*4-i+j)>.35?yellow:white)}))
 box(650,148,114,124,white,12);box(669,173,76,74,yellow,5);line(red,6,712,174,698,197,721,211,709,231);dot(739,168,16,red);label(734,175,'?',21,white)
 }
 box(24,18,218,37,ink,18);label(41,42,'0'+(k+1)+'   /   '+chapters[k],15,white)
 if(u<.36&&k){box(0,0,800*(1-u/.36),400,teal)}
 q('.caption').textContent=captions[k];seek.value=T;q('output').textContent='0:'+String(Math.floor(T)).padStart(2,'0')+' / 0:30'
 }
 let raf
 function tick(){frame(Math.min(30,a.currentTime));if(!a.paused)raf=requestAnimationFrame(tick)}
 function sync(){cancelAnimationFrame(raf);play.textContent=a.ended?controls[0]:a.paused?controls[1]:controls[2];finish.hidden=!a.ended;tick()}
 a.onplay=a.onpause=a.onended=a.onseeked=sync
 play.onclick=()=>a.paused?a.play().catch(sync):a.pause()
 seek.oninput=()=>{a.currentTime=+seek.value;frame(+seek.value)}
 q('#mute').onclick=e=>{a.muted=!a.muted;e.target.textContent=a.muted?controls[3]:controls[4]}
 q('#endCV').onclick=()=>document.querySelector('#openCV').click()
 const pause=()=>{if(document.hidden||modal.open)a.pause()}
 document.addEventListener('visibilitychange',pause);const observer=new MutationObserver(pause);observer.observe(modal,{attributes:true,attributeFilter:['open']})
 sync();if(!matchMedia('(prefers-reduced-motion: reduce)').matches)a.play().catch(sync)

})()
