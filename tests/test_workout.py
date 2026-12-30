import unittest,tempfile,os
from pathlib import Path
from types import SimpleNamespace
from core.rep_counter import RepCounter,RULES,measure,angle
from services.tracking.workout import Workout,Routine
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
 def test_personal_profile_plan_identity_and_calories(self):
  from services.tracking.fitness import bmi,streak,kcal_estimate
  from datetime import date
  self.assertEqual(bmi(170,65),22.5)
  self.assertEqual(streak(["2026-12-28","2026-12-29"],date(2026,12,30)),2)
  self.assertAlmostEqual(kcal_estimate("Squats",60,120),10.5)
  original=db._DB_PATH
  with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/".local") as tmp:
   db._DB_PATH=Path(tmp)/"test.db"
   try:
    db.init_db()
    a=db.register_email("fake-a@example.invalid","SyntheticPass1")
    b=db.register_email("fake-b@example.invalid","SyntheticPass2")
    self.assertEqual(db.authenticate("FAKE-A@example.invalid","SyntheticPass1")["id"],a["id"])
    self.assertIsNone(db.authenticate("fake-a@example.invalid","WrongPass"))
    with self.assertRaises(ValueError):db.register_email("fake-a@example.invalid","UnrelatedPass")
    google=db.google_user("test-subject-1","fake-a@example.invalid",True)
    self.assertNotEqual(google["id"],a["id"])
    self.assertEqual(db.google_user("test-subject-1","fake-a@example.invalid",True)["id"],google["id"])
    with self.assertRaises(ValueError):db.google_user("not-verified","fake-a@example.invalid",False)
    db.save_profile(a["id"],"Tester A",170,60,"Asia/Kolkata")
    self.assertIsNone(db.get_profile(b["id"])["weight_kg"])
    self.assertEqual(db.get_profile(a["id"])["weight_kg"],60)
    db.set_day_plan(a["id"],"2026-12-29",[("Squats",3,10),("Plank",2,30)])
    self.assertEqual([r["exercise_name"] for r in db.get_day_plan(a["id"],"2026-12-29")],["Squats","Plank"])
    self.assertEqual(len(db.get_day_plan(a["id"],"2026-12-29")),2)
    self.assertEqual(db.get_day_plan(b["id"],"2026-12-29"),[])
    db.save_workout(a["id"],"hold-session","Plank",0,1,45,30,30)
    db.save_workout(a["id"],"hold-session","Plank",0,1,45,30,30)
    rows=db.get_users_exercises(a["id"])
    self.assertEqual(len(rows),1);self.assertEqual(rows[0]["hold_seconds"],30);self.assertEqual(rows[0]["reps"],0);self.assertGreater(rows[0]["kcal"],0)
    self.assertEqual(db.get_users_exercises(b["id"]),[])
    self.assertEqual(db.get_users_exercises(google["id"]),[])
   finally:db._DB_PATH=original

 def test_routine_order_and_progress(self):
  r=Routine([("Squats",1,3),("Plank",1,5),("Push-ups",2,4)])
  self.assertEqual(r.current_workout.exercise,"Squats")
  r.current_workout.reps=3
  previous=r.current_workout.id
  self.assertEqual(r.advance().exercise,"Plank")
  self.assertNotEqual(r.current_workout.id,previous)
  self.assertEqual(r.current_workout.total,5)
  self.assertEqual(r.completed,1)
  self.assertEqual(r.advance().exercise,"Push-ups")
  self.assertEqual(r.completed,1)
  self.assertEqual(r.skipped,1)
  self.assertEqual(r.current_workout.total,8)
  r.current_workout.reps=8
  self.assertIsNone(r.advance());self.assertEqual(r.completed,2)
 def test_routine_repeat_and_session_edit(self):
  r=Routine([("Squats",1,3),("Plank",1,5),("Push-ups",2,4)],completed_names=("Squats",))
  self.assertEqual(r.current_workout.exercise,"Plank")
  self.assertEqual(r.completed,1)
  r.current_workout.reps=2
  old=r.current_workout.id
  self.assertEqual(r.jump(0).exercise,"Squats")
  self.assertEqual(r.completed,1)
  self.assertNotEqual(r.current_workout.id,old)
  self.assertEqual(r.current_workout.reps,0)
  r.edit_upcoming([("Plank",2,6),("Lunges",1,4)])
  self.assertEqual(r.completed,1)
  self.assertEqual([e[0] for e in r.entries],["Squats","Plank","Lunges"])
  r.current_workout.reps=3
  self.assertEqual(r.advance().exercise,"Plank")
  self.assertEqual(r.completed,1)
  self.assertEqual(r.current_workout.total,12)
  self.assertEqual(r.advance().exercise,"Lunges")
  self.assertEqual(r.skipped,1)
 def test_routine_checkpoint_and_resume(self):
  r=Routine([("Squats",2,5),("Plank",1,10)])
  r.current_workout.reps=4;r.current_workout.active_seconds=1
  state=r.checkpoint();again=Routine.from_checkpoint(state)
  self.assertEqual(again.current_workout.id,r.current_workout.id)
  self.assertEqual(again.current_workout.reps,4)
  self.assertTrue(again.current_workout.resumed)
  again.current_workout.sync_browser({"session_id":again.current_workout.id,"reps":10})
  state=again.checkpoint();self.assertEqual(state["statuses"],["completed","pending"])
  self.assertEqual(Routine.from_checkpoint(state).current_workout.exercise,"Plank")
 def test_saved_resume_isolation_and_no_double_count(self):
  original=db._DB_PATH
  with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/".local") as tmp:
   db._DB_PATH=Path(tmp)/"test.db"
   try:
    db.init_db();a=db.register("resume-tester","LongPass123");b=db.register("other-tester","LongPass456")
    aid,bid=a["id"],b["id"];day="2026-12-30"
    db.set_day_plan(aid,day,[("Squats",2,5)])
    r=Routine([("Squats",2,5)]);r.current_workout.reps=4
    w=r.current_workout
    db.save_workout(aid,w.id,w.exercise,4,0,10)
    db.save_routine_resume(aid,day,r.checkpoint())
    self.assertIsNone(db.get_routine_resume(bid,day))
    restored=Routine.from_checkpoint(db.get_routine_resume(aid,day))
    restored.current_workout.reps=10
    db.save_workout(aid,w.id,w.exercise,10,2,20,resume=True)
    rows=db.get_users_exercises(aid);self.assertEqual(len(rows),1);self.assertEqual(rows[0]["reps"],10)
    self.assertIsNone(restored.checkpoint())
    db.set_day_plan(aid,day,[("Squats",1,5)])
    self.assertIsNone(db.get_routine_resume(aid,day));self.assertEqual(len(db.get_users_exercises(aid)),1)
   finally:db._DB_PATH=original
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



