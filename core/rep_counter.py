"""Rep validation independent of MediaPipe or Streamlit."""
from math import acos,hypot,degrees,isfinite
RULES={
 "Squats":(160,100,False),
 "Push-ups":(160,90,False),
 "Biceps Curls (Dumbbell)":(155,55,False),
 "Shoulder Press":(100,160,True),
 "Lunges":(155,100,False)}
def angle(a,b,c,ratio=1):
 x,y=(a.x-b.x)*ratio,a.y-b.y
 u,v=(c.x-b.x)*ratio,c.y-b.y
 denom=hypot(x,y)*hypot(u,v)
 return None if denom<1e-8 or not isfinite(denom) else degrees(acos(max(-1,min(1,(x*u+y*v)/denom))))
def valid(p):return isfinite(p.x) and isfinite(p.y) and p.visibility>=.7
def measure(exercise,points,ratio=1):
 if len(points)<33:return None
 legs=exercise in ("Squats","Lunges")
 ids=[(23,25,27),(24,26,28)] if legs else [(11,13,15),(12,14,16)]
 results=[]
 for n,triple in enumerate(ids):
  p=[points[i] for i in triple]
  if not all(valid(x) for x in p):continue
  if exercise=="Push-ups" and not all(valid(points[i+n]) for i in (23,27)):continue
  a=angle(*p,ratio)
  if a is None:continue
  if exercise=="Shoulder Press" and a>=160 and (p[2].y>=p[0].y or p[1].y>p[0].y+.08):continue
  results.append((a,min(x.visibility for x in p)))
 if not results:return None
 return min(results,key=lambda r:r[0])[0] if exercise=="Lunges" else max(results,key=lambda r:r[1])[0]
class RepCounter:
 def __init__(self,exercise,target):
  self.start,self.turn,self.up=RULES[exercise]
  self.target=target;self.reps=0;self.phase="ready";self.last=None;self.stable=0
 def lose(self):self.phase="ready";self.last=None;self.stable=0
 def update(self,value):
  if value is None or not isfinite(value):self.lose();return self.reps
  if self.reps>=self.target:return self.reps
  a=value<=self.start if self.up else value>=self.start
  b=value>=self.turn if self.up else value<=self.turn
  zone="start" if a else "turn" if b else "mid"
  self.stable=self.stable+1 if zone==self.last else 1
  self.last=zone
  if self.stable<3:return self.reps
  if self.phase=="ready" and zone=="start":self.phase="start"
  elif self.phase=="start" and zone=="turn":self.phase="turn"
  elif self.phase=="turn" and zone=="start":self.reps+=1;self.phase="start"
  return self.reps

