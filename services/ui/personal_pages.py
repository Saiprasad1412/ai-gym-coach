import calendar
from html import escape
from datetime import date,timedelta
import streamlit as st
import pandas as pd
from services.persistence.exercise_repository import get_profile,save_profile,get_users_exercises,get_day_plan,set_day_plan,get_routine_resume,clear_routine_resume,save_coach_voice
from services.tracking.fitness import bmi,today,streak
from services.ui.movement_guides import motion_image
from services.tracking.workout import Routine

def _title(kicker,title,subtitle=""):
    st.markdown(f'<header class="page-intro"><div class="eyebrow">{escape(kicker)}</div><h1 class="hero-title">{escape(title)}</h1><p class="page-description">{escape(subtitle)}</p></header>',unsafe_allow_html=True)
def _launch(exercise=None,sets=None,target=None):
    st.session_state.nav="Training"
    st.session_state.quick_requested=bool(exercise)
    if exercise:st.session_state.exercise=exercise;st.session_state.plan_sets=int(sets);st.session_state.plan_reps=int(target)
def _launch_plan(entries,completed_names=()):
    uid=st.session_state.user_id;day=today(get_profile(uid)["tz"]).isoformat()
    clear_routine_resume(uid,day)
    routine=Routine([(r["exercise_name"],r["sets"],r["target"]) for r in entries],completed_names=tuple(completed_names))
    st.session_state.pop("quick_requested",None);st.session_state.pop("routine_result",None)
    st.session_state.pop("rest_until",None);st.session_state.pop("auto_camera",None)
    st.session_state.routine_day=day
    st.session_state.routine=routine
    st.session_state.workout=routine.current_workout
    st.session_state.nav="Training"

def _resume_plan(payload,day):
    routine=Routine.from_checkpoint(payload)
    for key in ("quick_requested","routine_result","rest_until","auto_camera"):st.session_state.pop(key,None)
    st.session_state.routine_day=day
    st.session_state.routine=routine
    st.session_state.workout=routine.current_workout
    st.session_state.nav="Training"

def resume_for_today(uid):
    day=today(get_profile(uid)["tz"]).isoformat()
    return get_routine_resume(uid,day),day

def _plan_page():st.session_state.nav="Plan"
def _remove_plan_entry(uid,day,exercise):
    rows=get_day_plan(uid,day)
    set_day_plan(uid,day,[(r["exercise_name"],r["sets"],r["target"]) for r in rows if r["exercise_name"]!=exercise])
    st.session_state.pop(f"visual-plan-{uid}-{day}",None)
    st.session_state.plan_notice=f"{exercise} removed from today's plan. Workout history unchanged."
def _save_plan(uid,day,entries):
    try:
        set_day_plan(uid,day,entries)
        st.session_state.pop(f"visual-plan-{uid}-{day}",None)
        st.session_state.plan_notice="Daily plan saved."
        st.session_state.nav="Dashboard"
    except Exception:st.session_state.plan_error="Could not save your plan. Please retry."
def today_plan(uid):
    p=get_profile(uid);ref=today(p["tz"]);rows=get_users_exercises(uid);current,_=_stats(rows,ref);plan=get_day_plan(uid,ref.isoformat())
    completed=[i["exercise_name"] for i in plan if any(_complete(r,i) for r in current)]
    return plan,completed

def _coach_preference(uid):
    enabled=bool(st.session_state.profile_coach_voice)
    try:
        save_coach_voice(uid,enabled)
        st.session_state.coach_voice=enabled
        st.session_state.coach_pref_notice="Coaching preference saved."
    except Exception:
        st.session_state.profile_coach_voice=bool(st.session_state.get("coach_voice",True))
        st.session_state.coach_pref_error="Could not save preference. Please retry."

def profile(uid):
    _title("YOUR ACCOUNT","Profile & BMI","Keep your information up to date. Height and weight are optional.")
    p=get_profile(uid)
    name_label=p["display_name"] or "Athlete"
    initials="".join(part[0].upper() for part in name_label.split()[:2]) or "A"
    provider="Google account" if p["provider"]=="google" else "Email account" if p["email"] else "Username account"
    st.markdown(f'<div class="profile-identity"><span class="profile-avatar">{escape(initials)}</span><div class="profile-identity-copy"><span>YOUR PERSONAL TRAINING SPACE</span><strong>{escape(name_label)}</strong><small>{escape(p["email"] or "Legacy username account")}</small></div><div class="profile-provider">{escape(provider)}</div></div>',unsafe_allow_html=True)
    with st.container(border=True,key="profile-details"):
        st.markdown('<div class="section-kicker">01 / YOUR DETAILS</div>',unsafe_allow_html=True)
        st.subheader("Personal details")
        st.caption("Set your display name. Body measurements are optional.")
        with st.form("profile_form",border=False):
            name=st.text_input("Display name",value=p["display_name"],max_chars=60)
            st.markdown('<div class="profile-section-divider"><strong>Body measurements</strong><span>OPTIONAL</span></div>',unsafe_allow_html=True)
            use_metrics=st.checkbox("Save my height and weight to calculate BMI and approximate workout calories",value=bool(p["height_cm"] or p["weight_kg"]))
            a,b=st.columns(2,gap="medium")
            height=a.number_input("Height (cm)",80.0,250.0,float(p["height_cm"] or 170),.5)
            weight=b.number_input("Weight (kg)",20.0,350.0,float(p["weight_kg"] or 65),.5)
            st.caption("Your measurements are stored privately only if you enable the option above.")
            if st.form_submit_button("Save profile",type="primary",width="stretch"):
                try:
                    save_profile(uid,name,height if use_metrics else None,weight if use_metrics else None,p["tz"])
                    st.session_state.profile_notice="Profile saved."
                    st.rerun()
                except ValueError as e:st.error(str(e))
        if st.session_state.get("profile_notice"):st.markdown(f'<div class="profile-saved-notice" role="status">{escape(st.session_state.pop("profile_notice"))}</div>',unsafe_allow_html=True)
    p=get_profile(uid)
    with st.container(border=True,key="bmi-overview"):
        st.markdown('<div class="section-kicker">02 / BODY METRICS</div>',unsafe_allow_html=True)
        st.subheader("BMI overview")
        value=bmi(p["height_cm"],p["weight_kg"])
        if value is not None:
            metric,status=st.columns([1,1.5],vertical_alignment="center",gap="medium")
            metric.metric("Body mass index",f"{value:.1f}")
            category,_,_= _bmi_category(value)
            status.markdown(f'<div class="bmi-status"><span>ADULT BMI CATEGORY (20+)</span><strong>{category}</strong><small>BMI = weight (kg) ÷ height (m)²</small></div>',unsafe_allow_html=True)
        else:st.markdown('<div class="profile-empty-metric"><strong>Your BMI will appear here</strong><span>Enable body measurements and save your profile to see your result.</span></div>',unsafe_allow_html=True)
        st.markdown(_bmi_scale(value),unsafe_allow_html=True)
        st.caption("For adults aged 20+. BMI is a screening measure, not a diagnosis or measure of body composition. The small figure is symbolic, not a prediction of your body shape. [CDC BMI categories](https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html).")

    with st.container(border=True,key="profile-coaching"):
        info,action=st.columns([2.7,1.65],gap="medium",vertical_alignment="center")
        with info:
            st.markdown('<div class="section-kicker">03 / TRAINING PREFERENCES</div>',unsafe_allow_html=True)
            st.subheader("Spoken coaching")
            st.caption("Voice cues and recovery countdowns in every workout.")
        with action:st.toggle("Spoken coaching",value=bool(p["coach_voice"]),key="profile_coach_voice",on_change=_coach_preference,args=(uid,),label_visibility="visible")
        if st.session_state.get("coach_pref_notice"):st.markdown(f'<div class="profile-saved-notice" role="status">{escape(st.session_state.pop("coach_pref_notice"))}</div>',unsafe_allow_html=True)
        if st.session_state.get("coach_pref_error"):st.error(st.session_state.pop("coach_pref_error"))

def _bmi_category(value):
    if value<18.5:return "Underweight","#70b7e8",6
    if value<25:return "Healthy weight","#b8eb74",8
    if value<30:return "Overweight","#f0b75c",10
    return "Obesity range","#ed8c89",12

def _bmi_scale(value):
    # A proportional numeric reference spanning 12–40 kg/m². Values outside
    # the visible domain pin to the corresponding end, but retain their value.
    marker=""
    if value is not None:
        label,color,halfwidth=_bmi_category(value)
        percentage=100*min(1,max(0,(value-12)/28))
        symbol=f'<svg viewBox="0 0 34 38" aria-hidden="true"><circle cx="17" cy="7" r="4.5" fill="{color}"/><rect x="{17-halfwidth}" y="13" width="{2*halfwidth}" height="13" rx="6" fill="{color}"/><path d="M12 26v9M22 26v9" stroke="{color}" stroke-width="4" stroke-linecap="round"/></svg>'
        marker=f'<div class="bmi-marker" style="--pos:{percentage:.3f}%;--marker:{color}" aria-label="BMI {value:.1f}, {label}">{symbol}<b>{value:.1f}</b><i></i></div>'
    return f'''<div class="bmi-scale" aria-label="Adult BMI reference scale">
        <div class="bmi-scale-rail">{marker}<div class="bmi-track"><span></span><span></span><span></span><span></span></div>
        <div class="bmi-ticks"><span style="--tick:0%">≤12</span><span style="--tick:23.214%">18.5</span><span style="--tick:46.429%">25</span><span style="--tick:64.286%">30</span><span style="--tick:100%">40+</span></div></div>
        <div class="bmi-legend"><div><i style="--swatch:#70b7e8"></i><b>Underweight</b><small>&lt;18.5</small></div><div><i style="--swatch:#b8eb74"></i><b>Healthy weight</b><small>18.5–&lt;25</small></div><div><i style="--swatch:#f0b75c"></i><b>Overweight</b><small>25–&lt;30</small></div><div><i style="--swatch:#ed8c89"></i><b>Obesity range</b><small>≥30</small></div></div>
    </div>'''

def _stats(rows,ref):
    day=ref.isoformat();current=[r for r in rows if r["local_day"]==day];return current,streak({r["local_day"] for r in rows},ref)
def _complete(row,plan):
    return row["exercise_name"]==plan["exercise_name"] and row["sets"]>=plan["sets"] and row["hold_seconds" if plan["exercise_name"]=="Plank" else "reps"]>=plan["sets"]*plan["target"]
def dashboard(uid):
    p=get_profile(uid);rows=get_users_exercises(uid);ref=today(p["tz"]);current,run=_stats(rows,ref);plan=get_day_plan(uid,ref.isoformat());done=sum(any(_complete(r,i) for r in current) for i in plan)
    _title("TODAY","Your training dashboard","Your daily effort, routine, and progress in one place.")
    if st.session_state.get("plan_notice"):st.success(st.session_state.pop("plan_notice"))
    st.markdown(f'<div class="day-welcome"><strong>Welcome, {escape(p["display_name"] or "athlete")}!</strong><span>{ref.strftime("%A, %d %B")}</span></div>',unsafe_allow_html=True)
    with st.container(key="dashboard-metrics"):
        c1,c2,c3=st.columns(3);c1.metric("Today's workouts",len(current));c2.metric("🔥 Day streak",run);values=[r["kcal"] for r in current if r["kcal"] is not None];c3.metric("Est. calories today",f"{sum(values):.0f} kcal" if values else "—")
    checkpoint=get_routine_resume(uid,ref.isoformat()) if plan else None
    a,b=st.columns([1.15,1],gap="large")
    with a:
        with st.container(border=True,key="daily-summary"):
            st.markdown('<div class="section-kicker">YOUR ROUTINE</div>',unsafe_allow_html=True)
            st.subheader("Today's plan")
            if not plan:
                st.button("**Make today count**\n\nChoose exercises to build your routine",icon=":material/add:",key="plan-add-hero",help="Choose exercises and create today's plan",on_click=_plan_page,width="stretch")
            else:
                st.progress(done/len(plan),text=f"{done} of {len(plan)} planned exercises complete")
                for i in plan:
                    completed=any(_complete(r,i) for r in current)
                    with st.container(key="dash-routine-"+str(i["exercise_name"]).replace(" ","-")):
                        pic,c,d,remove=st.columns([.9,2.3,1,.65],vertical_alignment="center",gap="small")
                        with pic:motion_image(i["exercise_name"],compact=True)
                        with c:st.markdown(f'<div class="routine-title"><strong>{("✓ " if completed else "")+escape(i["exercise_name"])}</strong><small>{i["sets"]} sets × {i["target"]} {"sec" if i["exercise_name"]=="Plank" else "reps"}</small></div>',unsafe_allow_html=True)
                        d.button("Train",key="dash-"+i["exercise_name"],on_click=_launch,args=(i["exercise_name"],i["sets"],i["target"]),width="stretch")
                        remove.button("",icon=":material/delete_outline:",key="dash-delete-"+i["exercise_name"],help=f"Remove {i['exercise_name']} from today's plan",on_click=_remove_plan_entry,args=(uid,ref.isoformat(),i["exercise_name"]),width="content")
                st.button("Edit today's plan",on_click=_plan_page,width="stretch")
    with b:
        with st.container(border=True,key="dashboard-start"):
            st.markdown('<div class="section-kicker">QUICK START</div>',unsafe_allow_html=True)
            st.subheader("Ready to move?")
            motion_image(plan[0]["exercise_name"] if plan else "Jumping Jacks",animate=not bool(plan))
            st.write("Start a guided session with private on-device pose tracking.")
            remaining=[i for i in plan if not any(_complete(r,i) for r in current)]
            if checkpoint:
                name=checkpoint["entries"][checkpoint["index"]][0];reps=checkpoint["workout"]["reps"]
                st.button("Resume today's routine",type="primary",width="stretch",on_click=_resume_plan,args=(checkpoint,ref.isoformat()))
                st.caption(f"Continue {name} from {reps} {'seconds' if name=='Plank' else 'reps'}.")
            elif remaining:
                st.button("Start today's routine",type="primary",width="stretch",on_click=_launch_plan,args=(plan,[i["exercise_name"] for i in plan if i not in remaining]))
                st.caption(f"{len(remaining)} exercises in saved order. No repeated setup.")
            elif plan:
                st.success("Today's routine is complete!")
                st.button("Repeat today's routine",type="primary",width="stretch",on_click=_launch_plan,args=(plan,))
            else:
                st.caption("Choose your exercises using the plus in Today's plan.")
    st.caption("Train at your own pace. Rest days are part of a healthy routine.")
def _toggle_planned(key,exercise):
    chosen=list(st.session_state[key])
    if exercise in chosen:chosen.remove(exercise)
    else:chosen.append(exercise)
    st.session_state[key]=chosen

def planner(uid,exercises):
    p=get_profile(uid);ref=today(p["tz"])
    _title("PLAN YOUR TRAINING","Daily workout plan","Choose your exercises once. Your saved routine is ready every day until you edit it.")
    day=ref
    saved=get_day_plan(uid,day.isoformat());default=[r["exercise_name"] for r in saved];targets={r["exercise_name"]:r for r in saved}
    key=f"visual-plan-{uid}-{day}"
    if key not in st.session_state:st.session_state[key]=default
    chosen=st.session_state[key]
    st.subheader("Choose exercises")
    st.caption("Choose movements in your preferred order. Tap a selected card again to remove it.")
    for base in range(0,len(exercises),4):
        cols=st.columns(4,gap="small")
        for offset,ex in enumerate(exercises[base:base+4]):
            with cols[offset]:
                selected=ex in chosen
                with st.container(border=True,key=f"plan-choice-{base+offset}"):
                    motion_image(ex)
                    st.markdown(f'<div class="plan-choice-name"><strong>{escape(ex)}</strong><small>{f"Selected #{chosen.index(ex)+1}" if selected else "Tap to add"}</small></div>',unsafe_allow_html=True)
                    st.button("Selected" if selected else "Add exercise",icon=":material/check:" if selected else ":material/add:",type="primary" if selected else "secondary",width="stretch",key=f"plan-toggle-{ex}",help=f"{'Remove' if selected else 'Add'} {ex}",on_click=_toggle_planned,args=(key,ex))

    entries=[]
    if chosen:st.subheader("Set your targets")
    for index,ex in enumerate(chosen):
        with st.container(border=True,key=f"plan-exercise-{index}"):
            pic,info,a,b,remove=st.columns([.9,1.3,1,1,.35],vertical_alignment="center",gap="medium")
            with pic:motion_image(ex,compact=True)
            with info:
                st.markdown(f'<div class="routine-title"><strong>{escape(ex)}</strong><small>Set your goal</small></div>',unsafe_allow_html=True)
            old=targets.get(ex,{})
            sets=a.number_input("Sets",1,20,int(old.get("sets",3)),1,key=f"p-s-{day}-{ex}")
            target=b.number_input("Seconds per set" if ex=="Plank" else "Reps per set",1,180 if ex=="Plank" else 50,int(old.get("target",30 if ex=="Plank" else 10)),1,key=f"p-r-{day}-{ex}")
            remove.button("",icon=":material/delete_outline:",key=f"plan-target-remove-{ex}",help=f"Remove {ex} from the draft plan",width="content",on_click=_toggle_planned,args=(key,ex))
            entries.append((ex,int(sets),int(target)))
    if st.session_state.get("plan_error"):st.error(st.session_state.pop("plan_error"))
    st.button("Save daily plan",type="primary",width="stretch",on_click=_save_plan,args=(uid,day.isoformat(),entries))
def progress(uid):
    p=get_profile(uid);rows=get_users_exercises(uid);ref=today(p["tz"])
    _title("YOUR PROGRESS","Workout progress","Your activity, calendar, and saved training history.")
    with st.container(key="progress-metrics"):
        c1,c2,c3,c4=st.columns(4);c1.metric("Workouts",len(rows));c2.metric("Total reps",sum(r["reps"] for r in rows));c3.metric("Plank seconds",sum(r["hold_seconds"] for r in rows));c4.metric("🔥 Day streak",streak({r["local_day"] for r in rows},ref))
    with st.container(key="calendar-section"):
        header,month_col=st.columns([1.65,1],gap="medium",vertical_alignment="center")
        with header:st.subheader("Activity calendar")
        with month_col:month=st.date_input("Calendar month",ref.replace(day=1),width="stretch")
        by_day={}
        for r in rows:
            entry=by_day.setdefault(r["local_day"],{"n":0,"kcal":[]});entry["n"]+=1
            if r["kcal"] is not None:entry["kcal"].append(r["kcal"])
        st.markdown(f'<div class="calendar-month-heading"><strong>{month.strftime("%B %Y")}</strong><span>Workout days · estimated calories</span></div>',unsafe_allow_html=True)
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
    if not rows:
        st.markdown('<div class="history-empty"><strong>Your first workout starts here.</strong><p>Completed sessions, exercise totals and approximate calories will appear in this history.</p></div>',unsafe_allow_html=True);return
    df=pd.DataFrame(rows)[["local_day","exercise_name","reps","hold_seconds","sets","active_seconds","kcal"]].rename(columns={"local_day":"Date","exercise_name":"Exercise","reps":"Reps","hold_seconds":"Hold seconds","sets":"Sets","active_seconds":"Tracked seconds","kcal":"Est. kcal"})
    st.dataframe(df,hide_index=True,width="stretch")
    st.download_button("Download CSV",df.to_csv(index=False).encode(),file_name="gymcoach-workouts.csv",mime="text/csv")

