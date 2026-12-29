import calendar
from datetime import date,timedelta
import streamlit as st
import pandas as pd
from services.persistence.exercise_repository import get_profile,save_profile,get_users_exercises,get_day_plan,set_day_plan
from services.tracking.fitness import bmi,today,streak,TIMEZONES

def _title(kicker,title,subtitle=""):
    st.markdown(f'<div class="eyebrow">{kicker}</div><h1 class="hero-title">{title}</h1>',unsafe_allow_html=True)
    if subtitle:st.caption(subtitle)
def _launch(exercise=None,sets=None,target=None):
    st.session_state.nav="Training"
    if exercise:st.session_state.exercise=exercise;st.session_state.plan_sets=int(sets);st.session_state.plan_reps=int(target)
def _plan_page():st.session_state.nav="Plan"
def profile(uid):
    _title("YOUR ACCOUNT","Profile & BMI","Keep your information up to date. Height and weight are optional.")
    p=get_profile(uid)
    with st.container(border=True):
        st.subheader("Personal details")
        st.write("Email: ",p["email"] or "Legacy username account")
        if p["provider"]=="google":st.caption("Signed in using Google.")
        with st.form("profile_form"):
            name=st.text_input("Display name",value=p["display_name"],max_chars=60)
            use_metrics=st.checkbox("Save my height and weight to calculate BMI and approximate workout calories",value=bool(p["height_cm"] or p["weight_kg"]))
            a,b=st.columns(2);height=a.number_input("Height (cm)",80.0,250.0,float(p["height_cm"] or 170),.5);weight=b.number_input("Weight (kg)",20.0,350.0,float(p["weight_kg"] or 65),.5)
            tz=st.selectbox("Timezone",TIMEZONES,index=TIMEZONES.index(p["tz"]) if p["tz"] in TIMEZONES else 0)
            if st.form_submit_button("Save profile",type="primary"):
                try:save_profile(uid,name,height if use_metrics else None,weight if use_metrics else None,tz);st.success("Profile saved.");st.rerun()
                except ValueError as e:st.error(str(e))
    p=get_profile(uid)
    with st.container(border=True):
        st.subheader("BMI overview")
        value=bmi(p["height_cm"],p["weight_kg"])
        if value is not None:st.metric("Body mass index",f"{value:.1f}")
        else:st.info("Save your height and weight to calculate BMI.")
        st.caption("Adult BMI is a screening measure, not a diagnosis or measure of body composition. [CDC BMI information](https://www.cdc.gov/bmi/about/).")
def _stats(rows,ref):
    day=ref.isoformat();current=[r for r in rows if r["local_day"]==day];return current,streak({r["local_day"] for r in rows},ref)
def _complete(row,plan):
    return row["exercise_name"]==plan["exercise_name"] and row["sets"]>=plan["sets"] and row["hold_seconds" if plan["exercise_name"]=="Plank" else "reps"]>=plan["sets"]*plan["target"]
def dashboard(uid):
    p=get_profile(uid);rows=get_users_exercises(uid);ref=today(p["tz"]);current,run=_stats(rows,ref);plan=get_day_plan(uid,ref.isoformat());done=sum(any(_complete(r,i) for r in current) for i in plan)
    _title("TODAY","Your training dashboard","A focused space for what matters today.")
    st.write(f"Welcome, {p['display_name'] or 'athlete'}!")
    c1,c2,c3=st.columns(3);c1.metric("Today's workouts",len(current));c2.metric("🔥 Day streak",run);values=[r["kcal"] for r in current if r["kcal"] is not None];c3.metric("Est. calories today",f"{sum(values):.0f} kcal" if values else "—")
    a,b=st.columns([1.4,1],gap="large")
    with a:
        with st.container(border=True):
            st.subheader("Today's plan")
            if not plan:st.info("Choose the exercises you want to train today.")
            else:
                st.progress(done/len(plan),text=f"{done} of {len(plan)} planned exercises complete")
                for i in plan:
                    completed=any(_complete(r,i) for r in current)
                    c,d=st.columns([2,1]);c.write(("✅ " if completed else "")+i["exercise_name"]);c.caption(f"{i['sets']} sets × {i['target']} "+("sec" if i["exercise_name"]=="Plank" else "reps"))
                    d.button("Train",key="dash-"+i["exercise_name"],on_click=_launch,args=(i["exercise_name"],i["sets"],i["target"]))
            st.button("Edit today's plan",on_click=_plan_page,width="stretch")
    with b:
        with st.container(border=True):
            st.subheader("Ready to move?")
            st.write("Start a guided session with private on-device pose tracking.")
            st.button("Start a workout",type="primary",width="stretch",on_click=_launch)
            st.caption("Train at your own pace. Rest days are part of a healthy routine.")
def planner(uid,exercises):
    p=get_profile(uid);ref=today(p["tz"])
    _title("PLAN YOUR TRAINING","Daily workout plan","Choose any combination, set a goal, and save your routine.")
    day=st.date_input("Plan date",ref)
    saved=get_day_plan(uid,day.isoformat());default=[r["exercise_name"] for r in saved];targets={r["exercise_name"]:r for r in saved}
    chosen=st.multiselect("Choose exercises",exercises,default=default,key=f"plan-{day}")
    entries=[]
    for ex in chosen:
        with st.container(border=True):
            st.write(ex);a,b=st.columns(2);old=targets.get(ex,{});sets=a.number_input("Sets",1,20,int(old.get("sets",3)),1,key=f"p-s-{day}-{ex}");target=b.number_input("Seconds per set" if ex=="Plank" else "Reps per set",1,180 if ex=="Plank" else 50,int(old.get("target",30 if ex=="Plank" else 10)),1,key=f"p-r-{day}-{ex}");entries.append((ex,int(sets),int(target)))
    if st.button("Save daily plan",type="primary",width="stretch"):
        set_day_plan(uid,day.isoformat(),entries);st.success("Daily plan saved.")
    if saved:
        st.divider();st.subheader("Your saved routine")
        for r in saved:
            a,b=st.columns([2,1]);a.write(r["exercise_name"]);a.caption(f"{r['sets']} sets × {r['target']} "+("sec" if r["exercise_name"]=="Plank" else "reps"))
            b.button("Train",key=f"plan-launch-{day}-{r['exercise_name']}",on_click=_launch,args=(r["exercise_name"],r["sets"],r["target"]))
def progress(uid):
    p=get_profile(uid);rows=get_users_exercises(uid);ref=today(p["tz"])
    _title("YOUR PROGRESS","Workout progress","Your activity, calendar, and saved training history.")
    c1,c2,c3,c4=st.columns(4);c1.metric("Workouts",len(rows));c2.metric("Total reps",sum(r["reps"] for r in rows));c3.metric("Plank seconds",sum(r["hold_seconds"] for r in rows));c4.metric("🔥 Day streak",streak({r["local_day"] for r in rows},ref))
    month=st.date_input("Calendar month",ref.replace(day=1))
    by_day={}
    for r in rows:
        entry=by_day.setdefault(r["local_day"],{"n":0,"kcal":[]});entry["n"]+=1
        if r["kcal"] is not None:entry["kcal"].append(r["kcal"])
    st.subheader(month.strftime("%B %Y"))
    cells=['<div class="cal-head">'+d+'</div>' for d in ("Mon","Tue","Wed","Thu","Fri","Sat","Sun")]
    for week in calendar.Calendar().monthdayscalendar(month.year,month.month):
        for d in week:
            if not d:cells.append('<div class="cal-cell blank"></div>');continue
            day=date(month.year,month.month,d).isoformat();record=by_day.get(day)
            c="cal-cell "+("active" if record else "")+(" today" if day==ref.isoformat() else "")
            label=f"<small>🔥 {record['n']}</small><small>~{sum(record['kcal']):.0f} kcal</small>" if record and record["kcal"] else (f"<small>🔥 {record['n']}</small><small>—</small>" if record else "")
            cells.append(f'<div class="{c}"><b>{d}</b>{label}</div>')
    st.markdown('<div class="cal-grid">'+''.join(cells)+'</div>',unsafe_allow_html=True)
    st.caption("Calories are approximate adult MET-based estimates using your saved weight and valid tracked activity time. Older workouts or workouts without weight display no estimate. [Reference: Adult Compendium](https://pacompendium.com/conditioning-exercise/).")
    st.subheader("Workout history")
    if not rows:st.info("Your completed sessions will appear here.");return
    df=pd.DataFrame(rows)[["local_day","exercise_name","reps","hold_seconds","sets","active_seconds","kcal"]].rename(columns={"local_day":"Date","exercise_name":"Exercise","reps":"Reps","hold_seconds":"Hold seconds","sets":"Sets","active_seconds":"Tracked seconds","kcal":"Est. kcal"})
    st.dataframe(df,hide_index=True,width="stretch")
    st.download_button("Download CSV",df.to_csv(index=False).encode(),file_name="gymcoach-workouts.csv",mime="text/csv")

