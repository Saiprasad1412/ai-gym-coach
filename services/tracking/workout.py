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
    def seconds(self):return max(0,int(time.monotonic()-self.started_at))





@dataclass
class Routine:
    """A fixed, ordered snapshot of today's selected exercises."""
    entries: list
    index: int=0
    completed: int=0
    skipped: int=0
    current_workout: Workout=None
    id: str=""
    def __post_init__(self):
        if not self.entries:raise ValueError("Choose an exercise first")
        self.entries=list(self.entries)
        if not self.id:self.id=secrets.token_hex(16)
        self.current_workout=Workout(*self.entries[0])
    def advance(self):
        if self.current_workout is None:return None
        if self.current_workout.complete:self.completed+=1
        else:self.skipped+=1
        self.index+=1
        self.current_workout=Workout(*self.entries[self.index]) if self.index<len(self.entries) else None
        return self.current_workout
