const $=id=>document.getElementById(id);
let q=initial(), active=null;
function render(origin=q,rows=[],step=0){
  drawMotion(origin,rows,step);
  observe(q).forEach(({arm,height,grip,mm},i)=>{
    const xyz=document.createElement('small');
    xyz.textContent=mm.join('  /  ')+' mm';
    $(i?'right':'left').replaceChildren(arm+'臂 · '+height+' · 夹爪'+grip,xyz);
  });
}
function record(text){
  const item=document.createElement('li');
  item.textContent=text;
  $('log').append(item);
}
async function animate(action,signal){
  const before=q,rows=trajectory(q,action);
  const start=performance.now();
  let index=0;
  while(index<rows.length){
    await new Promise(requestAnimationFrame);
    signal.throwIfAborted();
    index=Math.min(rows.length,1+Math.floor((performance.now()-start)*.03));
    q=rows[index-1];
    render(before,rows,index);
  }
  verifyFeedback(q,action);
  render();
  return rows.length;
}
for(const button of $('examples').children) button.onclick=()=>{
  if(!active) $('task').value=button.textContent;
};
$('stop').onclick=()=>active?.abort();
$('reset').onclick=()=>{
  if(active) return;
  q=initial();
  render();
  $('log').replaceChildren();
  $('status').textContent='已恢复初始姿态';
};
document.querySelector('form').onsubmit=async event=>{
  event.preventDefault();
  if(active) return;
  active=new AbortController();
  const {signal}=active;
  $('stop').disabled=false;
  $('task').disabled=$('reset').disabled=$('run').disabled=true;
  $('log').replaceChildren();
  try{
    const steps=splitTask($('task').value);
    for(const [i,task] of steps.entries()){
      $('status').textContent='本地规划中 · '+(i+1)+' / '+steps.length;
      const action=await decide(task,q,signal);
      signal.throwIfAborted();
      $('status').textContent='正在模拟 · '+action;
      const count=await animate(action,signal);
      const arm=observe(q)[action.startsWith('左')?0:1];
      record(task+' → '+action+' · '+(count?count+' 帧':'已在目标状态')+
        ' · XYZ ['+arm.mm.join(', ')+'] mm · 夹爪'+arm.grip);
    }
    $('status').textContent='任务完成 · '+steps.length+' 步反馈已核对';
  }catch(error){
    $('status').textContent=signal.aborted?'已暂停，保留当前位置':error.message;
    render();
  }finally{
    active=null;
    $('stop').disabled=true;
    $('task').disabled=$('reset').disabled=$('run').disabled=false;
  }
};
render();
