// Joint order and limits follow ora/ora_guard.py. All observations are simulated.
function initial(){return [0,.785,.785,0,0,0,1, 0,.785,.785,0,0,0,1];}
const tools = {};
for (const [side, offset] of [['左',0],['右',7]]) {
  tools[side+'臂抬高'] = {offset, values:[1.25,1.25]};
  tools[side+'臂放低'] = {offset, values:[0,0]};
  tools[side+'臂复位'] = {offset, values:[.785,.785]};
  tools[side+'夹爪打开'] = {offset, opening:1};
  tools[side+'夹爪闭合'] = {offset, opening:0};
}
function trajectory(q, action) {
  if (!Object.hasOwn(tools,action)) throw Error('不支持该动作');
  const {offset,values,opening} = tools[action];
  const target = q.slice();
  if (values) target.splice(offset+1,2,...values);
  else target[offset+6] = opening;
  const bounds = [[-2.61799,3.05433],[0,3.65],[0,3.66519],[-1.5708,1.5708],
                  [-1.5708,1.5708],[-2.0944,2.0944],[0,1]];
  for (const row of [q,target]) {
    if (row.length!==14 || row.some((v,i)=>!Number.isFinite(v) ||
        v<bounds[i%7][0] || v>bounds[i%7][1])) throw Error('关节状态超限');
  }
  const steps = Math.max(...q.map((v,i)=>Math.ceil(Math.abs(target[i]-v)*30/(i%7===6?.4:.3))));
  return Array.from({length:steps},(_,k)=>q.map((v,i)=>
    k===steps-1 ? target[i] : v+(target[i]-v)*(k+1)/steps));
}
function observe(q) {
  return [0,7].map((i,j)=>{
    const height=q[i+1]===1.25?'抬高':q[i+1]===0?'放低':q[i+1]===.785?'复位':'中间位置';
    const grip=q[i+6]===0?'闭合':q[i+6]===1?'打开':'半开';
    const mm=pose(q,j)[6].map(v=>Math.round(1000*v));
    return {arm:j?'右':'左',height,grip,mm};
  });
}
function splitTask(text){
  const clauses=text.trim().split(/(?:然后|接着|再|[，。；、,;\n])+/).map(s=>s.trim()).filter(Boolean);
  const steps=clauses.flatMap(s=>/双臂|双夹爪/.test(s)?['左','右'].map(side=>s.replaceAll('双',side)):s);
  if (!steps.length || steps.length>8) throw Error('请输入 1–8 步动作');
  return steps.map(s=>{
    const sides=['左','右'].filter(side=>s.includes(side));
    if (sides.length!==1 || /不要|别|禁止|不许|不能|停止/.test(s)) throw Error('请逐步指定单侧正向动作：'+s);
    return s;
  });
}
async function decide(task, q, signal) {
  const side=task.includes('左')?'左':'右';
  const actions=Object.keys(tools).filter(a=>a.startsWith(side)).concat('无法执行');
  const schema={type:'object',properties:{action:{type:'string',enum:actions}},
                required:['action'],additionalProperties:false};
  const arm=observe(q)[side==='左'?0:1];
  const messages=[
    {role:'system',content:'将用户的单步指令匹配到一个机械臂动作。只输出JSON。无法匹配时选无法执行。可选动作：'+actions.join('、')},
    {role:'user',content:'当前状态：'+side+'臂'+arm.height+'，夹爪'+arm.grip+'。\n用户指令：'+task}
  ];
  const response=await fetch('/v1/chat/completions',{method:'POST',signal,
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({messages,temperature:0,max_tokens:64,
      response_format:{type:'json_object',schema}})});
  if (!response.ok) throw Error('本地推理失败 HTTP '+response.status);
  const data=await response.json();
  const action=JSON.parse(data.choices[0].message.content).action;
  const intents=[[/抬|升|举|向上/,'抬高'],[/降|放低|向下/,'放低'],[/复位|重置|回到初始/,'复位'],
                 [/张开|打开|松开/,'打开'],[/合拢|关闭|闭合|夹紧/,'闭合']].filter(([re])=>re.test(task));
  if (!actions.includes(action) || intents.length!==1 || !action.endsWith(intents[0][1]) ||
      (/夹爪/.test(task)&&!action.includes('夹爪'))) throw Error('无法核对指令「'+task+'」与模型动作「'+action+'」，已暂停');
  return action;
}
function verifyFeedback(q,action){
  if (trajectory(q,action).length) throw Error('反馈未达到目标，已暂停');
}
