"""Personal fitness statistics: approximate, not medical advice."""
from datetime import date,datetime,timedelta,timezone
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
import math
MET={"Squats":5.0,"Push-ups":3.5,"Biceps Curls (Dumbbell)":3.5,"Shoulder Press":3.5,"Lunges":3.5,"Jumping Jacks":7.0,"High Knees":7.0,"Lateral Raises":3.5,"Crunches":3.5,"Glute Bridges":3.5,"Plank":3.5}
TIMEZONES=["Asia/Kolkata","UTC","Asia/Singapore","Asia/Dubai","Europe/London","America/New_York","America/Los_Angeles","Australia/Sydney"]
def bmi(height_cm,weight_kg):
    if not height_cm or not weight_kg:return None
    return round(weight_kg/(height_cm/100)**2,1)
def kcal_estimate(exercise,weight,active_seconds):
    if not weight or not active_seconds or exercise not in MET:return None
    # Approximate total energy expenditure during valid tracked movement, not measured calories.
    return round(MET[exercise]*3.5*weight/200*(active_seconds/60),1)
def valid_timezone(tz):
    if not isinstance(tz,str) or not tz or len(tz)>100:return False
    try:ZoneInfo(tz);return True
    except (ZoneInfoNotFoundError,ValueError,TypeError):return False
def today(tz="Asia/Kolkata"):
    return datetime.now(ZoneInfo(tz if valid_timezone(tz) else "Asia/Kolkata")).date()
def workout_day(timestamp,tz):
    return datetime.fromisoformat(timestamp).astimezone(ZoneInfo(tz)).date().isoformat()
def streak(days,reference):
    unique={date.fromisoformat(str(x)) if not isinstance(x,date) else x for x in days}
    d=reference if reference in unique else reference-timedelta(days=1)
    n=0
    while d in unique:n+=1;d-=timedelta(days=1)
    return n

