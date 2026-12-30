"""Deterministic workout progress; camera disconnects cannot invent or erase repetitions."""
from dataclasses import dataclass
import time, secrets
@dataclass
class Workout:
    exercise: str
    sets: int
    reps_per_set: int
    id: str=""
    reps: int=0
    elapsed: float=0
    active_seconds: int=0
    started_at: float=0
    previous: int=0
    processor_id: int=0
    paused: bool=False
    saved: bool=False
    resumed: bool=False
    def __post_init__(self):
        if not (1<=self.sets<=20 and 1<=self.reps_per_set<=(180 if self.exercise=="Plank" else 50)):raise ValueError("Invalid target")
        if not self.id:self.id=secrets.token_hex(16)
        if not self.started_at:self.started_at=time.monotonic()
    @property
    def total(self):return self.sets*self.reps_per_set
    @property
    def complete(self):return self.reps>=self.total
    @property
    def completed_sets(self):return self.reps//self.reps_per_set
    @property
    def current(self):return self.reps_per_set if self.complete else self.reps%self.reps_per_set
    def sync(self,processor_id,metrics):
        if processor_id!=self.processor_id:self.processor_id=processor_id;self.previous=0
        if not metrics or not metrics.get("pose_detected",False):return self.reps
        current=max(0,int(metrics.get("reps",0)))
        delta=max(0,current-self.previous)
        self.previous=current
        self.reps=min(self.total,self.reps+delta)
        return self.reps
    def sync_browser(self, result):
        if not isinstance(result,dict) or result.get("session_id")!=self.id:return self.reps
        value=result.get("reps")
        if type(value) is not int or value<0:return self.reps
        active=result.get("active_seconds",0)
        if type(active) is int and active>=0:self.active_seconds=max(self.active_seconds,min(self.seconds(),active))
        self.reps=max(self.reps,min(self.total,value))
        return self.reps
    def seconds(self):return max(0,int(self.elapsed+time.monotonic()-self.started_at))





@dataclass
class Routine:
    """An ordered plan with independent attempts and honest per-exercise status."""
    entries: list
    index: int=0
    completed: int=0
    skipped: int=0
    current_workout: Workout=None
    id: str=""
    completed_names: tuple=()
    statuses: list=None
    revision: int=0
    def __post_init__(self):
        if not self.entries:raise ValueError("Choose an exercise first")
        self.entries=list(self.entries)
        if not self.id:self.id=secrets.token_hex(16)
        self.statuses=["completed" if e[0] in self.completed_names else "pending" for e in self.entries]
        self._counts()
        self.index=next((i for i,x in enumerate(self.statuses) if x=="pending"),0)
        self.current_workout=Workout(*self.entries[self.index])
    def _counts(self):
        self.completed=self.statuses.count("completed")
        self.skipped=self.statuses.count("skipped")
    def mark_current(self,skip=False):
        if self.current_workout is None:return
        if self.current_workout.complete:self.statuses[self.index]="completed"
        elif skip and self.statuses[self.index]!="completed":self.statuses[self.index]="skipped"
        self._counts()
    def next_pending(self):
        order=list(range(self.index+1,len(self.entries)))+list(range(self.index))
        return next((i for i in order if self.statuses[i]=="pending"),None)
    def jump(self,index):
        if not 0<=index<len(self.entries):raise ValueError("Invalid routine position")
        self.mark_current()
        self.index=index;self.revision+=1;self.current_workout=Workout(*self.entries[index]);return self.current_workout
    def advance(self):
        if self.current_workout is None:return None
        self.mark_current(skip=True)
        following=self.next_pending()
        if following is None:self.index=len(self.entries);self.current_workout=None;return None
        self.index=following;self.revision+=1;self.current_workout=Workout(*self.entries[following]);return self.current_workout
    def edit_upcoming(self,entries):
        locked=[(e,s,i==self.index) for i,(e,s) in enumerate(zip(self.entries,self.statuses)) if s!="pending" or i==self.index]
        names={e[0] for e,_,_ in locked};new=[]
        for e in entries:
            if e[0] in names:raise ValueError("Duplicate exercise")
            Workout(*e);names.add(e[0]);new.append(tuple(e))
        self.index=next(i for i,(_,_,current) in enumerate(locked) if current)
        self.entries=[e for e,_,_ in locked]+new
        self.statuses=[s for _,s,_ in locked]+["pending"]*len(new)
        self.revision+=1;self._counts()

    def checkpoint(self):
        self.mark_current()
        if self.current_workout.complete:
            if self.next_pending() is None:return None
            self.advance()
        w=self.current_workout
        return {"entries":self.entries,"statuses":self.statuses,"index":self.index,"id":self.id,
                "workout":{"id":w.id,"reps":w.reps,"active_seconds":w.active_seconds,"elapsed":w.seconds()}}
    @classmethod
    def from_checkpoint(cls,payload):
        r=cls([tuple(e) for e in payload["entries"]],id=payload["id"])
        r.statuses=list(payload["statuses"]);r.index=int(payload["index"]);r._counts()
        w=payload["workout"]
        r.current_workout=Workout(*r.entries[r.index],id=w["id"],reps=w["reps"],active_seconds=w["active_seconds"],elapsed=w["elapsed"],resumed=True)
        return r
