// Pose-state controller. Angles are aspect-corrected and require visible joints.
// A completed repetition requires an initial start position and two stable transitions.
export const EXERCISES = [
 {id:'squat',name:'Squats',area:'Lower body',icon:'SQ',joint:'Knee angle',start:160,turn:105,direction:'down',guide:'Stand side-on, with hips, knees and ankles in frame.',cue:'Lower with control; return to standing.'},
 {id:'pushup',name:'Push-ups',area:'Chest · Core',icon:'PU',joint:'Elbow angle',start:155,turn:95,direction:'down',guide:'Position the camera side-on with your entire body in frame.',cue:'Keep your shoulders, hips and ankles aligned.'},
 {id:'curl',name:'Biceps curls',area:'Arms',icon:'BC',joint:'Elbow angle',start:150,turn:55,direction:'down',guide:'Face slightly sideways with your arm and torso visible.',cue:'Keep your upper arm still; lower slowly.'},
 {id:'press',name:'Shoulder press',area:'Shoulders',icon:'SP',joint:'Elbow angle',start:100,turn:155,direction:'up',guide:'Keep shoulders, elbows and wrists visible as you press.',cue:'Press smoothly overhead and return with control.'},
 {id:'lunge',name:'Lunges',area:'Lower body',icon:'LU',joint:'Knee angle',start:155,turn:105,direction:'down',guide:'Stand side-on with both legs fully visible.',cue:'Step into a controlled lunge; return to standing.'}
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
  const zone=atStart?'start':atTurn?'turn':'mid';
  this.stable=zone===this.lastZone?this.stable+1:1;this.lastZone=zone;
  if(this.stable<3)return this.reps;
  if(this.phase==='ready'&&zone==='start')this.phase='start';
  else if(this.phase==='start'&&zone==='turn')this.phase='turn';
  else if(this.phase==='turn'&&zone==='start'){this.reps++;this.phase='start';}
  return this.reps;
 }
}

