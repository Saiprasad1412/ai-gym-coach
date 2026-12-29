import os,time
from pathlib import Path
import streamlit as st
import pandas as pd
from streamlit_webrtc import webrtc_streamer,WebRtcMode
from services.auth.login_wall import render_login_wall
from services.config.workout_config import EXERCISE_OPTIONS
from services.persistence.exercise_repository import init_db,save_workout,get_users_exercises
from services.tracking.workout import Workout
from services.vision.exercise_video_processor import VideoProcessorClass
from services.coaching.local_coach import feedback,speak_browser

ROOT=Path(__file__).resolve().parent
GUIDE={
 "Squats":("LOWER BODY","Stand side-on with hips, knees and ankles visible."),
 "Push-ups":("CHEST · CORE","Use a side view with shoulders, hips and ankles visible."),
 "Biceps Curls (Dumbbell)":("ARMS","Show your shoulder, elbow and wrist, with your torso visible."),
 "Shoulder Press":("SHOULDERS","Keep shoulders, elbows and wrists visible throughout the press."),
 "Lunges":("LOWER BODY","Keep both legs visible from hip to ankle.")}
def css():st.markdown("<style>"+(ROOT/"static"/"style.css").read_text(encoding="utf-8-sig")+"</style>",unsafe_allow_html=True)
@st.cache_resource
def database_ready():init_db();return True
def save(w):
    if not w.saved:
        if w.reps:save_workout(st.session_state.user_id,w.id,w.exercise,w.reps,w.completed_sets,w.seconds())
        w.saved=True
def finish():
    w=st.session_state.get("workout")
    if w:save(w)
    st.session_state.workout=None
    st.session_state.last_metrics={}
    st.session_state.last_feedback=""
    st.session_state.notice="Workout saved." if w and w.reps else "Workout ended."
def start(exercise,sets,reps):
    st.session_state.workout=Workout(exercise,int(sets),int(reps))
    st.session_state.last_metrics={};st.session_state.last_feedback="";st.session_state.last_spoken=0
def history():
    st.markdown('<div class="eyebrow">YOUR PROGRESS</div><h1 class="hero-title">Workout history</h1>',unsafe_allow_html=True)
    rows=get_users_exercises(st.session_state.user_id)
    cols=st.columns(3)
    cols[0].metric("Workouts",len(rows));cols[1].metric("Total reps",sum(x["reps"] for x in rows));cols[2].metric("Completed sets",sum(x["sets"] for x in rows))
    if not rows:st.info("Your saved workouts will appear here.");return
    df=pd.DataFrame(rows).rename(columns={"exercise_name":"Exercise","reps":"Reps","sets":"Sets","time":"Seconds","created_at":"Date (UTC)"})
    st.dataframe(df,hide_index=True,width="stretch")
    st.download_button("Download CSV",df.to_csv(index=False).encode(),file_name="gymcoach-workouts.csv",mime="text/csv")
def guide():
    st.markdown('<div class="eyebrow">MOVEMENT LIBRARY</div><h1 class="hero-title">Exercise guide</h1>',unsafe_allow_html=True)
    for exercise,(area,text) in GUIDE.items():
        with st.container(border=True):
            st.caption(area);st.subheader(exercise);st.write(text)
    st.caption("Pose estimates are not medical assessment. Stop if you experience pain or discomfort.")
def main():
    st.set_page_config(page_title="Gym Coach AI",page_icon="🏋️",layout="wide",initial_sidebar_state="collapsed")
    css()
    try:database_ready()
    except Exception:st.error("Workout database is temporarily unavailable. Please retry.");return
    if not render_login_wall():return
    a,b=st.columns([4,1],vertical_alignment="center")
    with a:st.markdown('<div class="brand"><span>G</span> GymCoach <small>AI</small></div>',unsafe_allow_html=True)
    with b:
        if st.button("Sign out",key="signout",width="stretch",disabled=bool(st.session_state.get("workout"))):
            st.session_state.clear();st.rerun()
    w=st.session_state.get("workout")
    nav=st.segmented_control("Navigation",["Training","History","Exercise guide"],default="Training",disabled=bool(w),label_visibility="collapsed",key="nav")
    if nav=="History" and not w:history();return
    if nav=="Exercise guide" and not w:guide();return
    st.markdown('<div class="eyebrow">YOUR PERSONAL TRAINING SPACE</div><h1 class="hero-title">Train with intent.</h1><p class="muted">Choose a movement, set your goal and train with real-time pose feedback.</p>',unsafe_allow_html=True)
    if st.session_state.pop("notice",None):st.success("Workout ended. Check History for any saved repetitions.")
    live,plan=st.columns([1.6,1],gap="large")
    with plan:
        with st.container(border=True):
            st.caption("WORKOUT PLAN")
            st.subheader("Build your workout")
            if w:
                st.write(w.exercise);st.caption(f"{w.sets} sets × {w.reps_per_set} reps")
                st.toggle("Spoken coach cues",key="voice",value=False)
                if st.button("Finish & save workout",type="primary",width="stretch"):
                    try:finish();st.rerun()
                    except Exception:st.error("Could not save yet. Retry before leaving.");return
            else:
                exercise=st.selectbox("Exercise",EXERCISE_OPTIONS, key="exercise")
                st.caption(GUIDE[exercise][0]+"  •  "+GUIDE[exercise][1])
                c,d=st.columns(2)
                sets=c.number_input("Sets",1,20,3,1);reps=d.number_input("Reps per set",1,50,10,1)
                st.toggle("Spoken coach cues",key="voice",value=False)
                if st.button("Start workout",type="primary",width="stretch"):
                    start(exercise,sets,reps);st.rerun()
            st.divider();st.caption("Privacy")
            st.write("Your webcam feed is processed by the server only while the camera is active. Frames are not recorded.")
    with live:
        with st.container(border=True):
            st.subheader("Live workout")
            if not w:
                st.markdown('<div class="camera-placeholder"><div class="camera-icon">◎</div><h3>Ready when you are</h3><p>Set your workout plan, then start the camera.<br>No microphone is needed.</p></div>',unsafe_allow_html=True)
                c1,c2,c3=st.columns(3);c1.metric("Total reps",0);c2.metric("Sets",0);c3.metric("Current set",0)
                st.progress(0,text="Waiting for workout")
                st.info("Coach feedback appears here when tracking starts.")
            else:
                st.caption(GUIDE[w.exercise][1]+" Click START below to grant camera access.")
                ice=[{"urls":["stun:stun.l.google.com:19302"]}]
                turn=os.getenv("GYM_TURN_URL")
                if turn and os.getenv("GYM_TURN_USERNAME") and os.getenv("GYM_TURN_PASSWORD"):
                    ice.append({"urls":[turn],"username":os.environ["GYM_TURN_USERNAME"],"credential":os.environ["GYM_TURN_PASSWORD"]})
                ctx=webrtc_streamer(key="tracking-"+w.id,mode=WebRtcMode.SENDRECV,video_processor_factory=lambda: VideoProcessorClass(w.exercise,w.total),rtc_configuration={"iceServers":ice},media_stream_constraints={"video":{"width":{"ideal":640},"height":{"ideal":480},"frameRate":{"ideal":20,"max":24}},"audio":False},async_processing=True)
                @st.fragment(run_every=.4)
                def metrics_panel():
                    processor=ctx.video_processor
                    if ctx.state.playing and processor:
                        metrics=processor.get_latest_metrics() or {}
                        prior=w.reps
                        w.sync(id(processor),metrics);st.session_state.last_metrics=metrics
                        if prior//w.reps_per_set<w.completed_sets:
                            st.session_state.last_feedback=f"Set {w.completed_sets} complete!"
                    else:metrics={}
                    c1,c2,c3=st.columns(3)
                    c1.metric("Total reps",f"{w.reps} / {w.total}");c2.metric("Sets",f"{w.completed_sets} / {w.sets}");c3.metric("Current set",f"{w.current} / {w.reps_per_set}")
                    st.progress(w.reps/w.total,text="Workout complete" if w.complete else f"{int(w.reps/w.total*100)}% complete")
                    msg=feedback(w.exercise,metrics,w)
                    if not ctx.state.playing and not w.complete:msg="Camera is off. Press START in the video panel to begin or resume."
                    if w.complete:st.success(msg)
                    else:st.info(msg)
                    if metrics.get("pose_detected"):
                        labels={"knee_angle":"Knee angle","elbow_angle":"Elbow angle","back_angle":"Back angle","front_knee_angle":"Front knee angle","torso_angle":"Torso angle"}
                        for k,label in labels.items():
                            if k in metrics:st.caption(f"{label}: {metrics[k]}°")
                    if st.session_state.get("voice") and msg!=st.session_state.get("last_feedback") and time.monotonic()-st.session_state.get("last_spoken",0)>6:
                        speak_browser(msg);st.session_state.last_feedback=msg;st.session_state.last_spoken=time.monotonic()
                metrics_panel()
    st.caption("AI coaching provides approximate fitness cues, not medical advice. Stop if uncomfortable.")
if __name__=="__main__":main()


