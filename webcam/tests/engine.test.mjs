import test from 'node:test';import assert from 'node:assert/strict';import {EXERCISES,RepCounter,angle,getPoseMetric,sessionProgress} from '../src/engine.js';
const move=(r,a)=>{for(let i=0;i<3;i++)r.update({angle:a});};
for(const e of EXERCISES.filter(x=>!x.timed&&!['jack','knees'].includes(x.id))){test(e.name+' counts only a full controlled cycle',()=>{const r=new RepCounter(e,2);const a=e.direction==='down'?e.start+5:e.start-5,b=e.direction==='down'?e.turn-5:e.turn+5;move(r,b);move(r,a);assert.equal(r.reps,0);move(r,b);move(r,a);assert.equal(r.reps,1);move(r,b);r.update(null);move(r,a);assert.equal(r.reps,1);move(r,b);move(r,a);move(r,b);move(r,a);assert.equal(r.reps,2);});}
test('no visible joints never count',()=>{const p=Array.from({length:33},()=>({x:.5,y:.5,visibility:.1}));assert.equal(getPoseMetric('squat',p,1.5),null);});
test('degenerate angle is rejected',()=>assert.equal(angle({x:0,y:0},{x:0,y:0},{x:1,y:1}),null));
test('aspect-corrected right angle',()=>assert.equal(Math.round(angle({x:1,y:0},{x:0,y:0},{x:0,y:1},1.7)),90));
test('completion caps progress',()=>assert.deepEqual(sessionProgress(100,3,5),{reps:15,sets:3,current:5,total:15,done:true}));
test('short noise never counts',()=>{const r=new RepCounter('squat');move(r,170);r.update({angle:85});move(r,170);assert.equal(r.reps,0);});


import {HoldCounter} from '../src/engine.js';
test('jumping jacks requires open and closed phases',()=>{const r=new RepCounter('jack');for(let i=0;i<3;i++)r.update({angle:0,zone:'start'});for(let i=0;i<3;i++)r.update({angle:90,zone:'turn'});for(let i=0;i<3;i++)r.update({angle:0,zone:'start'});assert.equal(r.reps,1);});
test('plank timer advances only while aligned and pauses when lost',()=>{const c=new HoldCounter(4);for(let t=0;t<=1600;t+=100)c.update({hold:true},t);assert.equal(c.reps,1);c.update(null,5000);assert.equal(c.reps,1);for(let t=5000;t<=6300;t+=100)c.update({hold:true},t);assert.equal(c.reps,2);c.restore(3);assert.equal(c.reps,3);});


test('high knees requires full raise and reset',()=>{const r=new RepCounter('knees');for(const zone of ['start','turn','start'])for(let i=0;i<3;i++)r.update({angle:10,zone});assert.equal(r.reps,1);});

