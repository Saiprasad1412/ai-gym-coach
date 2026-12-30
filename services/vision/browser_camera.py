from pathlib import Path
from streamlit.components.v1 import declare_component
_CAMERA = declare_component("gym_camera",path=str(Path(__file__).resolve().parents[2]/"webcam"/"dist"))
EXERCISE_IDS={"Squats":"squat","Push-ups":"pushup","Biceps Curls (Dumbbell)":"curl","Shoulder Press":"press","Lunges":"lunge","Jumping Jacks":"jack","High Knees":"knees","Lateral Raises":"raise","Crunches":"crunch","Glute Bridges":"bridge","Plank":"plank"}
def camera(workout,voice=False,rest_until=0,auto_start=False,routine_id=None,finished="",next_name=""):
    return _CAMERA(session_id=workout.id,exercise=EXERCISE_IDS[workout.exercise],total=workout.total,sets=workout.sets,reps_per_set=workout.reps_per_set,routine=bool(routine_id),finished=finished,next_name=next_name,initial_reps=workout.reps,active_seconds=workout.active_seconds,voice=bool(voice),rest_until=float(rest_until),auto_start=bool(auto_start),key="camera-"+(routine_id or workout.id),default=None)


