// Vector shield with a curved wire mesh and orbital traces.
(() => {
 const c=document.querySelector('#shield'), g=c.getContext('2d');
 const line=(pts,color,width=1)=>{g.beginPath();pts.forEach(([x,y])=>g.lineTo(x,y));g.strokeStyle=color;g.lineWidth=width;g.stroke()};
 const rgba=(a)=>'rgba(89,246,220,'+a+')';
 const circle=(x,y,r,col)=>{g.fillStyle=col;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fill()};
 const range=(n,f)=>Array.from({length:n},(_,i)=>f(i/(n-1)));
 g.translate(260,208);
 const halo=g.createRadialGradient(0,0,6,0,0,202);
 halo.addColorStop(0,rgba(.20));halo.addColorStop(.62,rgba(.07));halo.addColorStop(1,rgba(0));circle(0,0,202,halo);
 const orbit=(t,r,tilt)=>[r*Math.cos(t),r*Math.sin(t)*.31+tilt*r*Math.cos(t)];
 for(const slope of [-.31,.31]){
   for(const r of [187,212,235])line(range(160,f=>orbit(f*6.29,r,slope)),rgba(r===212?.32:.13),1.4);
 }
 for(let j=0;j<72;j++){
   const t=j*Math.PI/36;
   line([151,151+(j%6===0?12:4)].map(r=>[Math.cos(t)*r,Math.sin(t)*r]),rgba(.38),2);
 }
 const point=(u,t)=>[u*116*(1-Math.pow(t,3.4))**.64, -135+44*Math.abs(u)*(1-t)+279*t-18*(1-u*u)*Math.sin(Math.PI*t)];
 const edge=[...range(55,t=>point(1,t)),...range(55,t=>point(-1,1-t)),[0,-135],[116,-91]];
 for(const [scale,col] of [[1.1,rgba(.24)],[1.045,rgba(.45)],[1,rgba(.97)]]){
   g.save();g.scale(scale,scale);g.shadowColor='#2dffc6';g.shadowBlur=18;line(edge,col,scale===1?4:1.6);g.restore()
 }
 const surface=g.createLinearGradient(-120,-135,90,140);
 surface.addColorStop(0,'#196e71');surface.addColorStop(.44,'#092c3e');surface.addColorStop(1,'#0a192e');
 g.fillStyle=surface;g.fill();
 for(let j=-10;j<=10;j++)line(range(50,t=>point(j/10,t)),rgba(.3),1);
 for(let j=1;j<=15;j++){
   const t=j/16;line(range(33,f=>point(2*f-1,t)),rgba(.32),1);
   for(let i=-10;i<=10;i+=2)circle(...point(i/10,t),1.6,rgba(.58));
 }
 g.shadowColor='#41ffe8';g.shadowBlur=22;g.lineJoin='round';
 for(const y of [-48,-12])line([[-52,y+40],[0,y],[52,y+40]],'#96ffed',13);
 for(const [t,d] of [[.21,-.31],[3.54,.31],[5.82,.31],[2.2,-.31]])circle(...orbit(t,212,d),5,'#b0fff0');
})();
