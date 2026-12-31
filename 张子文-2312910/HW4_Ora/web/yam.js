// NUC2 yam_linear_4310_fixed_gripper.urdf to grasp_site. Units: metres, radians.
const chain=[
 [[0,0,.067],[0,0,-1.57080056944]],
 [[-.0329,.02,.0455],[1.57080032679,0,-1.57080032679]],
 [[.264,.000000408431,-.06375],[-3.14159,0,1.57080056944]],
 [[.0600003,-.244999,-.00205],[0,0,-3.14159000001]],
 [[-.0403003,.0703851,-.0323887],[.000002326795,-1.57079208417,-3.14159232679]],
 [[.000000239858,-.0419481,.0404996],[1.57079432684,-1.57079232684,3.14159065358]],
 [[0,0,-.1347],[0,0,0]]
]
function pose(q,arm){
 const rot=(v,i,j,t)=>{let a=v[i],b=v[j];v[i]=a*Math.cos(t)-b*Math.sin(t);v[j]=a*Math.sin(t)+b*Math.cos(t)}
 let points=[];for(let j=0;j<7;j++){let v=[0,0,0]
 for(let k=j;k>=0;k--){
  const [offset,[r,p,y]]=chain[k]
  if(k<6)rot(v,0,1,q[arm*7+k]*(k===5?-1:1))
  rot(v,1,2,r);rot(v,2,0,p);rot(v,0,1,y)
  v=v.map((x,i)=>x+offset[i])
  }
  points.push(v)
 }
 return points
}
function drawMotion(q,rows,step){
 const c=$('motion').getContext('2d'),w=1200,h=304
 c.clearRect(0,0,w,h)
 c.fillStyle='#97aaba';c.font='20px monospace'
 for(let arm=0;arm<2;arm++){
  let x=300+600*arm
  c.strokeStyle='#24313e';c.lineWidth=1
  for(let i=-4;i<=4;i++){
   c.beginPath();c.moveTo(x+i*60,20);c.lineTo(x+i*60,280);c.stroke()
  }
  for(let i=0;i<5;i++){c.beginPath();c.moveTo(x-240,40+i*60);c.lineTo(x+240,40+i*60);c.stroke()}
  c.fillText(arm?'R':'L',x-284,44)
  if(!q.length)continue
  const old=pose(q,arm),poses=rows.map(r=>pose(r,arm))
  const point=([f,l,z])=>[x+270*f-65*l,214-218*z+42*l]
  function draw(path,color,width){
   c.lineJoin=c.lineCap='round';c.strokeStyle=color;c.fillStyle=color;c.lineWidth=width;c.beginPath()
   for(let p of path)c.lineTo(...point(p))
   c.stroke()
   for(let p of path){c.beginPath();c.arc(...point(p),width*.86,0,2*Math.PI);c.fill()}
  }
  draw([[0,0,0],...old],'#a1b3c9',8)
  if(poses.length){
    draw([[0,0,0],...poses[step-1]],'#65e1bd',4)
    draw([old[6],...poses.map(a=>a[6])],'#65e1bd',5)
    const delta=poses[step-1][6].map((t,k)=>1000*(t-old[6][k]))
    c.fillStyle='#65e1bd';c.fillText('Δ XYZ  '+delta.map(t=>t.toFixed(1)).join('  ')+' mm',x-216,300)
  }
 }
}
