// Pose-state controller. Angles are aspect-corrected and require visible joints.
// A completed repetition requires an initial start position and two stable transitions.
export const EXERCISES = [
 {id:'squat',name:'Squats',area:'Lower body',icon:'SQ',joint:'Knee angle',start:160,turn:105,direction:'down',guide:'Stand side-on, with hips, knees and ankles in frame.',cue:'Lower with control; return to standing.'},
 {id:'pushup',name:'Push-ups',area:'Chest · Core',icon:'PU',joint:'Elbow angle',start:155,turn:95,direction:'down',guide:'Position the camera side-on with your entire body in frame.',cue:'Keep your shoulders, hips and ankles aligned.'},
 {id:'curl',name:'Biceps curls',area:'Arms',icon:'BC',joint:'Elbow angle',start:150,turn:55,direction:'down',guide:'Face slightly sideways with your arm and torso visible.',cue:'Keep your upper arm still; lower slowly.'},
 {id:'press',name:'Shoulder press',area:'Shoulders',icon:'SP',joint:'Elbow angle',start:100,turn:155,direction:'up',guide:'Keep shoulders, elbows and wrists visible as you press.',cue:'Press smoothly overhead and return with control.'},
 {id:'lunge',name:'Lunges',area:'Lower body',icon:'LU',joint:'Knee angle',start:155,turn:105,direction:'down',guide:'Stand side-on with both legs fully visible.',cue:'Step into a controlled lunge; return to standing.'},
 {id:'jack',name:'Jumping Jacks',area:'Full body cardio',start:0,turn:1,direction:'up',guide:'Face the camera with both wrists and ankles visible.',cue:'Jump out with arms overhead, then return with feet together.'},
 {id:'knees',name:'High Knees',area:'Cardio',start:0,turn:1,direction:'up',guide:'Stand facing slightly sideways. Show hips and both knees.',cue:'Lift one knee toward hip level, then lower it with control.'},
 {id:'raise',name:'Lateral Raises',area:'Shoulders',start:25,turn:70,direction:'up',guide:'Face the camera with shoulders, elbows and hips visible.',cue:'Raise arms toward shoulder level; lower smoothly.'},
 {id:'crunch',name:'Crunches',area:'Core',start:125,turn:95,direction:'down',guide:'Lie side-on with knees bent, showing shoulders, hips and knees.',cue:'Lift your shoulders with control and return to the floor.'},
 {id:'bridge',name:'Glute Bridges',area:'Lower body',start:135,turn:150,direction:'up',guide:'Lie side-on with knees bent, feet planted, full body visible.',cue:'Lift hips toward a straight shoulder-to-knee line, then lower.'},
 {id:'plank',name:'Plank',area:'Core',start:160,turn:170,direction:'up',timed:true,guide:'Side view, with shoulders, hips and ankles visible.',cue:'Keep a comfortable straight body line. The timer pauses when tracking is lost.'}
];
export function angle(a,b,c,ratio=1) {
 const x=(a.x-b.x)*ratio,y=a.y-b.y,u=(c.x-b.x)*ratio,v=c.y-b.y;
 const denom=Math.hypot(x,y)*Math.hypot(u,v);
 if(!Number.isFinite(denom)||denom<1e-6)return null;
 return Math.acos(Math.max(-1,Math.min(1,(x*u+y*v)/denom)))*180/Math.PI;
}
export function sessionProgress(reps,sets,perSet) {
 const total=sets*perSet, count=Math.min(total,Math.max(0,reps));
 return {reps:count,sets:Math.floor(count/perSet),current:count===total?perSet:count%perSet,total,done:count===total};
}
const visible=(p)=>!!p&&Number.isFinite(p.x)&&Number.isFinite(p.y)&&(p.visibility??0)>=.65;
const candidate=(p,ids,ratio)=>{
 if(!ids.every(i=>visible(p[i])))return null;
 const a=angle(...ids.map(i=>p[i]),ratio);
 return a===null?null:{angle:a,quality:Math.min(...ids.map(i=>p[i].visibility)),ids};
};
export function getPoseMetric(id,p,ratio=1){
 if(!Array.isArray(p)||p.length<33)return null;
 if(id==='jack'){
  const ids=[11,12,15,16,23,24,27,28];if(!ids.every(i=>visible(p[i])))return null;
  const width=Math.abs(p[11].x-p[12].x);if(width<.035)return null;
  const feet=Math.abs(p[27].x-p[28].x)/width;
  const overhead=p[15].y<p[11].y-.05&&p[16].y<p[12].y-.05;
  const down=p[15].y>p[11].y+.08&&p[16].y>p[12].y+.08;
  return {angle:Math.min(180,feet*75),zone:overhead&&feet>1.4?'turn':down&&feet<1.05?'start':'mid'};
 }
 if(id==='knees'){
  if(![23,24,25,26,27,28].every(i=>visible(p[i])))return null;
  const l=p[25].y-p[23].y,r=p[26].y-p[24].y;
  return {angle:Math.round(Math.min(l,r)*100),zone:Math.min(l,r)<.055&&Math.max(l,r)>.12?'turn':Math.min(l,r)>.13?'start':'mid'};
 }
 if(id==='raise'){
  const l=candidate(p,[23,11,13],ratio),r=candidate(p,[24,12,14],ratio);
  if(!l||!r)return null;return {angle:Math.min(l.angle,r.angle),form:null};
 }
 if(['crunch','bridge','plank'].includes(id)){
  const ids=id==='plank'?[[11,23,27],[12,24,28]]:[[11,23,25],[12,24,26]];
  const values=ids.map(i=>candidate(p,i,ratio)).filter(Boolean).sort((a,b)=>b.quality-a.quality);
  if(!values.length)return null;const best=values[0],s=p[best.ids[0]],h=p[best.ids[1]],k=p[best.ids[2]];
  // A standing body cannot satisfy the horizontal floor-exercise setup.
  if(Math.abs((s.x-k.x)*ratio)<Math.abs(s.y-k.y)*.7)return null;
  if(id==='plank')return {...best,hold:best.angle>=155,form:best.angle>=155?'Body aligned. Hold timer running.':'Adjust to a comfortable straight body line.'};
  return best;
 }

 const legs=id==='squat'||id==='lunge';
 const left=candidate(p,legs?[23,25,27]:[11,13,15],ratio),right=candidate(p,legs?[24,26,28]:[12,14,16],ratio);
 let best;if(id==='lunge'&&left&&right)best=left.angle<=right.angle?left:right;else best=!right||(left&&left.quality>=right.quality)?left:right;
 if(!best)return null;
 const side=best.ids[0]%2===0?1:0;
 if(id==='press'){
  const [s,e,w]=best.ids; 
  // A straight elbow held at the side is not an overhead press.
  if(best.angle>=155 && (p[w].y>=p[s].y-.04 || p[e].y>=p[s].y+.08))return null;
 }
 let form=null;
 if(id==='pushup'){
  const body=candidate(p,[11+side,23+side,27+side],ratio);
  if(!body)return null;
  form=body.angle>=150?'Body aligned':'Keep your body in a straight line.';
 }
 if(id==='curl'){
  const torso=candidate(p,[11+side,13+side,15+side],ratio);
  const shoulder=p[11+side],elbow=p[13+side],hip=p[23+side];
  if(torso&&visible(hip)){
   const scale=Math.hypot((shoulder.x-hip.x)*ratio,shoulder.y-hip.y);
   if(scale>.01)form=Math.abs((elbow.x-shoulder.x)*ratio)/scale<.24?'Upper arm steady':'Try keeping your upper arm still.';
  }
 }
 return {...best,form};
}
export class RepCounter {
 constructor(exercise,target=Infinity){this.config=typeof exercise==='string'?EXERCISES.find(x=>x.id===exercise):exercise;this.target=target;this.reps=0;this.phase='ready';this.stable=0;this.lastZone='';}
 losePose(){this.phase='ready';this.stable=0;this.lastZone='';}
 update(metric){
  if(!metric||!Number.isFinite(metric.angle)){this.losePose();return this.reps;}
  if(this.reps>=this.target)return this.reps;
  const c=this.config,a=metric.angle;
  const atStart=c.direction==='down'?a>=c.start:a<=c.start;
  const atTurn=c.direction==='down'?a<=c.turn:a>=c.turn;
  const zone=metric.zone??(atStart?'start':atTurn?'turn':'mid');
  this.stable=zone===this.lastZone?this.stable+1:1;this.lastZone=zone;
  if(this.stable<3)return this.reps;
  if(this.phase==='ready'&&zone==='start')this.phase='start';
  else if(this.phase==='start'&&zone==='turn')this.phase='turn';
  else if(this.phase==='turn'&&zone==='start'){this.reps++;this.phase='start';}
  return this.reps;
 }
}


export class HoldCounter{
 constructor(target){this.target=target;this.reps=0;this.ms=0;this.last=null;this.stable=0;}
 losePose(){this.last=null;this.stable=0;}
 update(metric,now=performance.now()){
  if(!metric?.hold){this.losePose();return this.reps;}
  this.stable++;if(this.last!==null&&this.stable>=3)this.ms+=Math.min(250,Math.max(0,now-this.last));this.last=now;this.reps=Math.min(this.target,Math.floor(this.ms/1000));return this.reps;
 }
 restore(n){this.reps=n;this.ms=n*1000;}
}

