const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const sandbox={fetch:(path,params)=>fetch('http://127.0.0.1:8104'+path,params)};
for (const file of ['yam','agent']) vm.runInNewContext(fs.readFileSync(__dirname+'/web/'+file+'.js','utf8'),sandbox);
const {initial,trajectory,observe,decide}=sandbox;
const start=initial();
assert.throws(()=>trajectory(start,'未知'));
assert.throws(()=>trajectory(start.map(()=>NaN),'左臂抬高'));
const path=trajectory(start,'左臂抬高');
assert.ok(observe(path.at(-1))[0].mm[2]>observe(start)[0].mm[2]);
assert.deepEqual(path.at(-1).slice(7),start.slice(7));
for(const [i,row] of path.entries()) assert.ok(row.every((v,j)=>Math.abs(v-(path[i-1]||start)[j])<=.010001));
console.log('运动学与限位测试通过');
assert.throws(()=>sandbox.splitTask('不要抬高左臂'));
assert.throws(()=>sandbox.verifyFeedback(start,'左臂抬高'));
(async()=>{
 for (const task of process.argv.slice(2)){
   let q=initial();
   for (const step of sandbox.splitTask(task)){
     const a=await decide(step,q);
     q=trajectory(q,a).at(-1)||q;
     sandbox.verifyFeedback(q,a);
     console.log(step,'→',a,JSON.stringify(observe(q)));
   }
 }
})().catch(e=>{console.error(e);process.exitCode=1});
