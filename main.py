from pathlib import Path
import streamlit as st
from services.vision.browser_camera import camera,EXERCISE_IDS
from services.auth.login_wall import render_login_wall
from services.persistence.exercise_repository import init_db,save_workout
from services.tracking.workout import Workout
from services.ui.personal_pages import dashboard,planner,progress,profile,_launch
from services.ui.movement_guides import motion_image,exercise_demo
ROOT=Path(__file__).resolve().parent
GUIDE={
 "Squats":("LOWER BODY","Stand side-on with hips, knees and ankles visible."),
 "Push-ups":("CHEST / CORE","Side view with shoulders, hips and ankles visible."),
 "Biceps Curls (Dumbbell)":("ARMS","Show shoulder, elbow, wrist and torso."),
 "Shoulder Press":("SHOULDERS","Keep shoulders, elbows and wrists visible."),
 "Lunges":("LOWER BODY","Show both legs from hip to ankle."),
 "Jumping Jacks":("CARDIO","Face forward with wrists and ankles visible."),
 "High Knees":("CARDIO","Show both knees and hips, with adequate space."),
 "Lateral Raises":("SHOULDERS","Face forward with both elbows, shoulders and hips visible."),
 "Crunches":("CORE","Side-on on a mat, knees bent."),
 "Glute Bridges":("LOWER BODY","Side-on on a mat with feet planted."),
 "Plank":("CORE / TIMED","Side view with shoulders, hips and ankles visible. Hold timer pauses if the pose is lost.")}
EXERCISE_OPTIONS=list(GUIDE)
def css():st.markdown("<style>"+(ROOT/"static"/"style.css").read_text(encoding="utf-8-sig")+"</style>",unsafe_allow_html=True)
@st.cache_resource
def database_ready():init_db();return True
def finish():
    w=st.session_state.get("workout")
    if w and not w.saved:
        if w.reps:save_workout(st.session_state.user_id,w.id,w.exercise,0 if w.exercise=="Plank" else w.reps,w.completed_sets,w.seconds(),w.active_seconds,w.reps if w.exercise=="Plank" else 0)
        w.saved=True
    st.session_state.workout=None;st.session_state.notice="Workout saved." if w and w.reps else "Workout ended."
def start(exercise,sets,reps):st.session_state.workout=Workout(exercise,int(sets),int(reps))
def guide():
    st.markdown('<div class="eyebrow">MOVEMENT LIBRARY</div><h1 class="hero-title">Exercise library</h1>',unsafe_allow_html=True)
    st.caption("Find a movement, view its form reference, and start training.")
    exercises=list(GUIDE.items())
    for base in range(0,len(exercises),3):
        cols=st.columns(3,gap="medium")
        for j,(exercise,(area,text)) in enumerate(exercises[base:base+3]):
            with cols[j]:
                with st.container(border=True,key=f"exercise-card-{base+j}"):
                    motion_image(exercise)
                    st.markdown(f'<div class="exercise-tile-info"><div class="exercise-category">{area}</div><h3>{exercise}</h3><p>{text}</p></div>',unsafe_allow_html=True)
                    st.button("Train",key="library-"+exercise,on_click=_launch,args=(exercise,3,30 if exercise=="Plank" else 10),width="stretch")
    st.caption("Pose estimates are not medical assessments. Stop if you experience pain or discomfort.")
def main():
    st.set_page_config(page_title="Gym Coach AI",page_icon="🏋",layout="wide",initial_sidebar_state="collapsed")
    css()
    if st.query_params.get("page") in ("privacy","terms"):
        from services.ui.public_info import render_public_info
        render_public_info(st.query_params.get("page"));return
    try:database_ready()
    except Exception:st.error("Workout database is temporarily unavailable. Please retry.");return
    if not render_login_wall():return
    st.markdown('<div class="app-brand-bar"><div class="brand"><span>G</span> GymCoach <small>AI</small></div><div class="brand-tagline">YOUR TRAINING STUDIO <i>•</i> MOVE WITH INTENT</div></div>',unsafe_allow_html=True)
    w=st.session_state.get("workout")
    nav=st.segmented_control("Navigation",["Dashboard","Training","Plan","Progress","Library","Profile"],default="Dashboard",disabled=bool(w),label_visibility="collapsed",key="nav")
    uid=st.session_state.user_id
    if not w:
        if nav=="Dashboard":dashboard(uid);return
        if nav=="Plan":planner(uid,EXERCISE_OPTIONS);return
        if nav=="Progress":progress(uid);return
        if nav=="Library":guide();return
        if nav=="Profile":
            profile(uid)
            with st.container(border=True,key="account-actions"):
                st.markdown('<div class="section-kicker">ACCOUNT & SECURITY</div>',unsafe_allow_html=True)
                st.subheader("Your session")
                st.caption("Sign out when you are finished training. Your saved workouts and plan remain in your account.")
                if st.button("Sign out",key="signout"):
                    logged=bool(st.user.get("is_logged_in",False));st.session_state.clear()
                    if logged:st.logout()
                    else:st.rerun()
            return
    st.markdown('<div class="eyebrow">TRAINING STUDIO</div><h1 class="hero-title">Train with intent.</h1><p class="muted">Set a goal, switch on your private camera, and follow real-time pose cues.</p>',unsafe_allow_html=True)
    if st.session_state.get("notice"):st.success(st.session_state.pop("notice"))
    with st.container(border=True,key="training-controls"):
        st.markdown('<div class="section-kicker">01 / SESSION SETUP</div>',unsafe_allow_html=True)
        st.subheader("Build your workout")
        if w:
            summary,coach,action=st.columns([1.4,1,1],vertical_alignment="center")
            summary.write(w.exercise);summary.caption(f"{w.sets} sets × {w.reps_per_set} "+("seconds" if w.exercise=="Plank" else "reps"))
            with coach:st.toggle("Spoken coach cues",key="voice",value=False)
            with action:
                if st.button("Finish & save workout",type="primary",width="stretch"):
                    try:finish();st.rerun()
                    except Exception:st.error("Could not save yet. Retry before leaving.");return
            exercise=w.exercise
        else:
            ex,c,d=st.columns([2,1,1],vertical_alignment="bottom")
            exercise=ex.selectbox("Exercise",EXERCISE_OPTIONS,key="exercise")
            sets=c.number_input("Sets",1,20,3,1,key="plan_sets")
            timed=exercise=="Plank"
            if "plan_reps" in st.session_state:st.session_state.plan_reps=max(1,min(180 if timed else 50,int(st.session_state.plan_reps)))
            reps=d.number_input("Seconds per set" if timed else "Reps per set",1,180 if timed else 50,30 if timed else 10,1,key="plan_reps")
            coach,action=st.columns([2,1],vertical_alignment="center")
            with coach:st.toggle("Spoken coach cues",key="voice",value=False)
            with action:
                if st.button("Start workout",type="primary",width="stretch"):start(exercise,sets,reps);st.rerun()
    live,reference=st.columns([1.25,1],gap="medium")
    with live:
        with st.container(border=True,key="training-camera"):
            st.markdown('<div class="section-kicker">02 / LIVE TRACKING</div>',unsafe_allow_html=True)
            st.subheader("Live workout")
            if not w:
                st.markdown('<div class="camera-placeholder"><div class="camera-icon">◉</div><h3>Ready when you are</h3><p>Start your workout above, then enable the camera.<br>No microphone needed.</p></div>',unsafe_allow_html=True)
                st.caption("Your camera stays on this device. Only workout totals and tracked time are saved.")
            else:
                st.caption(GUIDE[w.exercise][1])
                w.sync_browser(camera(w,voice=st.session_state.get("voice",False)))
    with reference:
        with st.container(border=True,key="training-guide"):
            st.markdown('<div class="section-kicker">03 / FORM REFERENCE</div>',unsafe_allow_html=True)
            st.subheader(exercise)
            exercise_demo(exercise,active=bool(w))
            st.caption(GUIDE[exercise][0]+" / "+GUIDE[exercise][1])
    with st.container(border=True,key="training-progress"):
        st.markdown('<div class="section-kicker">04 / SESSION PROGRESS</div>',unsafe_allow_html=True)
        if not w:
            c1,c2,c3=st.columns(3);c1.metric("Hold time (s)" if exercise=="Plank" else "Total reps",0);c2.metric("Sets",0);c3.metric("Current set",0)
            st.progress(0,text="Waiting for workout")
        else:
            timed=w.exercise=="Plank"
            c1,c2,c3=st.columns(3);c1.metric("Hold time (s)" if timed else "Total reps",f"{w.reps} / {w.total}");c2.metric("Sets",f"{w.completed_sets} / {w.sets}");c3.metric("Current set (s)" if timed else "Current set",f"{w.current} / {w.reps_per_set}")
            st.progress(w.reps/w.total,text="Workout complete" if w.complete else f"{int(w.reps/w.total*100)}% complete")
            if w.complete:st.success("Target reached! Finish and save your workout.")
    st.caption("AI coaching is approximate, not medical advice. Take breaks and stop if uncomfortable.")
if __name__=="__main__":main()


