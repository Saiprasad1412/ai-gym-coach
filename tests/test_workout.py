import unittest,tempfile,os
from pathlib import Path
from types import SimpleNamespace
from core.rep_counter import RepCounter,RULES,measure,angle
from services.tracking.workout import Workout
from services.persistence import exercise_repository as db

class Tests(unittest.TestCase):
 def test_complete_cycles(self):
  for exercise,(start,turn,up) in RULES.items():
   with self.subTest(exercise=exercise):
    r=RepCounter(exercise,2);a=start-5 if up else start+5;b=turn+5 if up else turn-5
    def phase(v):
     for _ in range(3):r.update(v)
    phase(b);phase(a);self.assertEqual(r.reps,0)
    phase(b);phase(a);self.assertEqual(r.reps,1)
    phase(b);r.lose();phase(a);self.assertEqual(r.reps,1)
    phase(b);phase(a);phase(b);phase(a);self.assertEqual(r.reps,2)
 def test_lost_pose_no_count(self):
  r=RepCounter("Squats",5);r.update(180);r.update(70);r.update(180);self.assertEqual(r.reps,0)
  p=[SimpleNamespace(x=.5,y=.5,visibility=.1)]*33;self.assertIsNone(measure("Squats",p))
 def test_workout_restart_and_cap(self):
  w=Workout("Squats",2,3)
  self.assertEqual(w.sync(100,{"pose_detected":True,"reps":2}),2)
  self.assertEqual(w.sync(100,{"pose_detected":True,"reps":2}),2)
  self.assertEqual(w.sync(100,{"pose_detected":False,"reps":0}),2)
  self.assertEqual(w.sync(101,{"pose_detected":True,"reps":1}),3)
  self.assertEqual(w.sync(101,{"pose_detected":True,"reps":12}),6)
  self.assertTrue(w.complete);self.assertEqual(w.current,3)
 def test_browser_counts_are_scoped_monotonic_and_capped(self):
  w=Workout("Squats",2,3)
  self.assertEqual(w.sync_browser({"session_id":"other","reps":5}),0)
  self.assertEqual(w.sync_browser({"session_id":w.id,"reps":True}),0)
  self.assertEqual(w.sync_browser({"session_id":w.id,"reps":3}),3)
  self.assertEqual(w.sync_browser({"session_id":w.id,"reps":1}),3)
  self.assertEqual(w.sync_browser({"session_id":w.id,"reps":50}),6)
  self.assertTrue(w.complete)
 def test_invalid_targets(self):
  with self.assertRaises(ValueError):Workout("Squats",0,10)
 def test_accounts_history_deduplicate(self):
  original=db._DB_PATH
  with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/".local") as tmp:
   db._DB_PATH=Path(tmp)/"test.db"
   try:
    db.init_db()
    a=db.register("tester-a","LongPass123")
    b=db.register("tester-b","LongPass456")
    self.assertIsNone(db.authenticate("tester-a","WrongPass"))
    self.assertEqual(db.authenticate("TESTER-A","LongPass123")["id"],a["id"])
    with self.assertRaises(ValueError):db.register("tester-a","DifferentPass")
    db.save_workout(a["id"],"session-one","Squats",5,1,20)
    db.save_workout(a["id"],"session-one","Squats",5,1,20)
    self.assertEqual(len(db.get_users_exercises(a["id"])),1)
    self.assertEqual(db.get_users_exercises(b["id"]),[])
   finally:db._DB_PATH=original

if __name__=="__main__":unittest.main()


