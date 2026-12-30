from pathlib import Path
from datetime import date
import streamlit as st
import time,math
from html import escape
from services.vision.browser_camera import camera,EXERCISE_IDS
from services.auth.login_wall import render_login_wall,change_password_dialog
from services.persistence.exercise_repository import init_db,save_workout,save_routine_resume,clear_routine_resume,save_browser_timezone,get_profile
from services.tracking.workout import Workout
from services.ui.personal_pages import dashboard,planner,progress,profile,_launch,_title,_launch_plan,_plan_page,today_plan,_resume_plan,resume_for_today
from services.ui.movement_guides import motion_image,exercise_demo,DEMO_STEPS,narrated_demo_html
from streamlit.components.v1 import html as component_html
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
def database_ready(schema_version):init_db();return True
def _save_current():
    w=st.session_state.get("workout")
    if w and not w.saved:
        if w.reps:save_workout(st.session_state.user_id,w.id,w.exercise,0 if w.exercise=="Plank" else w.reps,w.completed_sets,w.seconds(),w.active_seconds,w.reps if w.exercise=="Plank" else 0,resume=w.resumed)
        w.saved=True
    return w
def finish():
    w=_save_current()
    routine=st.session_state.get("routine")
    if routine:
        uid=st.session_state.user_id;day=st.session_state.routine_day
        payload=routine.checkpoint()
        if payload:save_routine_resume(uid,day,payload)
        else:clear_routine_resume(uid,day)
    st.session_state.pop("quick_requested",None);st.session_state.pop("routine",None);st.session_state.pop("routine_result",None)
    st.session_state.pop("rest_until",None);st.session_state.pop("auto_camera",None)
    st.session_state.workout=None;st.session_state.notice="Workout saved." if w and w.reps else "Workout ended."
def advance_routine(auto=False):
    w=_save_current()
    routine=st.session_state.routine
    st.session_state.workout=routine.advance()
    st.session_state.pop("rest_until",None)
    st.session_state.auto_camera=bool(auto)
    if st.session_state.workout is None:
        clear_routine_resume(st.session_state.user_id,st.session_state.routine_day)
        st.session_state.routine_result={"completed":routine.completed,"skipped":routine.skipped,"total":len(routine.entries)}
        st.session_state.workout=w
    else:st.session_state.notice=f"{w.exercise} {'complete' if w.complete else 'skipped'}. Next: {st.session_state.workout.exercise}."
def dismiss_routine():
    st.session_state.pop("routine_result",None);st.session_state.pop("routine",None);st.session_state.pop("rest_until",None);st.session_state.pop("auto_camera",None)
    st.session_state.workout=None;st.session_state.nav="Dashboard"

@st.fragment(run_every="1s")
def rest_timer():
    until=st.session_state.get("rest_until")
    if not until:return
    remaining=max(0,math.ceil(until-time.time()))
    routine=st.session_state.get("routine")
    next_index=routine.next_pending() if routine else None
    next_name=escape(routine.entries[next_index][0]) if next_index is not None else "Next exercise"
    st.markdown(f'<div class="rest-visual"><span>EXERCISE COMPLETE</span><strong>{remaining:02d}<small> SEC</small></strong><small class="rest-next">Next: {next_name}</small></div>',unsafe_allow_html=True)
    if remaining==0:
        try:advance_routine(auto=True);st.rerun(scope="app")
        except Exception:st.error("Could not save yet. Use Continue next exercise to retry.")

def jump_routine(index):
    _save_current()
    routine=st.session_state.routine
    st.session_state.workout=routine.jump(index)
    st.session_state.pop("rest_until",None);st.session_state.pop("routine_result",None)
    st.session_state.notice=f"Ready: {st.session_state.workout.exercise}. Previous tracked progress was saved."

def _queue_card(exercise,sets,target,status):
    style={"Completed":"done","Skipped":"skipped","Current":"current"}.get(status,"pending")
    st.markdown(f'<div class="queue-info queue-{style}"><span>{escape(status.upper())}</span><strong>{escape(exercise)}</strong><small>{sets} sets · {target} {"sec" if exercise=="Plank" else "reps"}</small></div>',unsafe_allow_html=True)

def training_home(uid):
    plan,completed=today_plan(uid)
    checkpoint,day=resume_for_today(uid)
    _title("TRAINING STUDIO","Your workout","Your saved routine, ready in the order you chose.")
    if not plan:
        a,b=st.columns(2,gap="large")
        with a:
            with st.container(border=True,key="training-ready"):
                st.subheader("Ready when you are")
                st.write("Create a workout plan to choose your movements, sets, and rep targets. Your private camera and movement guide will be ready here.")
                st.button("Create workout plan",type="primary",width="stretch",on_click=_plan_page)
        with b:
            with st.container(border=True,key="training-home-guide"):
                st.markdown('<div class="section-kicker">MOVEMENT PREVIEW</div>',unsafe_allow_html=True)
                motion_image("Jumping Jacks",animate=True)
                st.caption("Your chosen exercise guide will appear here when your routine starts.")
        return
    pending=[e for e in plan if e["exercise_name"] not in completed]
    first=(pending or plan)[0]
    if checkpoint:
        name,sets,target=checkpoint["entries"][checkpoint["index"]];first={"exercise_name":name,"sets":sets,"target":target}
    a,b=st.columns(2,gap="large")
    with a:
        with st.container(border=True,key="training-ready"):
            st.subheader("Today's saved routine")
            if checkpoint:
                entry=checkpoint["entries"][checkpoint["index"]];statuses=checkpoint["statuses"]
                fraction=(statuses.count("completed")+(min(1,checkpoint["workout"]["reps"]/(entry[1]*entry[2])) if statuses[checkpoint["index"]]!="completed" else 0))/len(statuses)
                st.progress(fraction,text=f"{round(fraction*100)}% complete")
                st.caption(f"{statuses.count('completed')} of {len(statuses)} exercises complete · {statuses.count('skipped')} skipped")
            else:
                fraction=len(completed)/len(plan)
                st.progress(fraction,text=f"{round(fraction*100)}% complete")
                st.caption(f"{len(completed)} of {len(plan)} exercises complete")
            if checkpoint:
                for i,(name,sets,target) in enumerate(checkpoint["entries"]):
                    status="Current" if i==checkpoint["index"] else checkpoint["statuses"][i].title() if checkpoint["statuses"][i]!="pending" else "Upcoming"
                    _queue_card(name,sets,target,status)
            else:
                for r in plan:_queue_card(r["exercise_name"],r["sets"],r["target"],"Completed" if r["exercise_name"] in completed else "Upcoming")
            if checkpoint:
                st.markdown(f'<div class="resume-progress-note"><strong>Saved progress</strong><span>{checkpoint["workout"]["reps"]} {"seconds" if first["exercise_name"]=="Plank" else "reps"} of {first["sets"]*first["target"]} in {escape(first["exercise_name"])}</span></div>',unsafe_allow_html=True)
                st.button("Resume today's routine",type="primary",width="stretch",on_click=_resume_plan,args=(checkpoint,day))
            else:st.button("Start today's routine" if pending else "Repeat today's routine",type="primary",width="stretch",on_click=_launch_plan,args=(plan,completed if pending else ()))
            st.button("Edit today's plan",width="stretch",on_click=_plan_page)
    with b:
        with st.container(border=True,key="training-home-guide"):
            st.markdown('<div class="section-kicker">NEXT UP</div>',unsafe_allow_html=True)
            st.subheader(first["exercise_name"])
            motion_image(first["exercise_name"],animate=True)
            st.caption(f"{first['sets']} sets · {first['target']} per set")

def render_routine_navigation(routine):
    prev,nxt=st.columns(2,gap="small")
    if prev.button("Previous exercise",width="stretch",disabled=routine.index==0):
        try:jump_routine(routine.index-1);st.rerun()
        except Exception:st.error("Could not save yet. Please retry.")
    if nxt.button("Next exercise",width="stretch",disabled=routine.index+1>=len(routine.entries)):
        try:jump_routine(routine.index+1);st.rerun()
        except Exception:st.error("Could not save yet. Please retry.")
    with st.expander("Edit routine · upcoming exercises"):
        st.caption("Change this session's upcoming exercises and targets. Current, completed and skipped attempts remain intact; the saved daily plan is unchanged.")
        pending={e[0]:e for i,e in enumerate(routine.entries) if i!=routine.index and routine.statuses[i]=="pending"}
        locked={e[0] for i,e in enumerate(routine.entries) if i==routine.index or routine.statuses[i]!="pending"}
        key=f"{routine.id}-{routine.revision}"
        chosen=st.multiselect("Upcoming exercises",[e for e in EXERCISE_OPTIONS if e not in locked],default=list(pending),key=f"routine-edit-{key}")
        entries=[]
        for ex in chosen:
            old=pending.get(ex,(ex,3,30 if ex=="Plank" else 10));name,sets,target=st.columns([1.5,1,1],vertical_alignment="center")
            name.write(ex)
            a=sets.number_input("Sets",1,20,old[1],1,key=f"routine-sets-{key}-{ex}")
            b=target.number_input("Seconds per set" if ex=="Plank" else "Reps per set",1,180 if ex=="Plank" else 50,old[2],1,key=f"routine-reps-{key}-{ex}")
            entries.append((ex,int(a),int(b)))
        if st.button("Apply session changes",type="primary",width="stretch"):
            routine.edit_upcoming(entries);st.session_state.notice="Upcoming session exercises updated.";st.rerun()
def start(exercise,sets,reps):st.session_state.workout=Workout(exercise,int(sets),int(reps))
@st.dialog("Exercise guide",width="large")
def library_demo(exercise):
    area,_=GUIDE[exercise]
    st.markdown(f'<div class="library-demo-heading"><span>{escape(area)} · MOVEMENT GUIDE</span><strong>{escape(exercise)}</strong><small>18-second narrated demonstration · no camera needed</small></div>',unsafe_allow_html=True)
    component_html(narrated_demo_html(exercise),height=430,scrolling=False)
    with st.container(key="library-demo-steps"):
        st.subheader("How to perform")
        for i,step in enumerate(DEMO_STEPS[exercise],1):
            st.markdown(f'<div class="library-demo-step"><span>{i}</span><p>{escape(step)}</p></div>',unsafe_allow_html=True)
    st.caption("Practice at a comfortable pace; stop if you experience pain or discomfort.")
    close,train=st.columns(2,gap="medium")
    if close.button("Back to library",width="stretch"):st.rerun()
    if train.button("Train this exercise",type="primary",width="stretch"):
        _launch(exercise,3,30 if exercise=="Plank" else 10);st.rerun()

def guide():
    _title("MOVEMENT LIBRARY","Exercise library","Find a movement, view its form reference, and start training.")
    exercises=list(GUIDE.items())
    for base in range(0,len(exercises),3):
        cols=st.columns(3,gap="medium")
        for j,(exercise,(area,text)) in enumerate(exercises[base:base+3]):
            with cols[j]:
                with st.container(border=True,key=f"exercise-card-{base+j}"):
                    motion_image(exercise)
                    st.markdown(f'<div class="exercise-tile-info"><div class="exercise-category">{area}</div><h3>{exercise}</h3><p>{text}</p></div>',unsafe_allow_html=True)
                    if st.button("View guide",icon=":material/play_circle:",key="library-guide-"+exercise,type="primary",width="stretch"):library_demo(exercise)
                    st.button("Train",key="library-"+exercise,on_click=_launch,args=(exercise,3,30 if exercise=="Plank" else 10),width="stretch")
    st.caption("Pose estimates are not medical assessments. Stop if you experience pain or discomfort.")
def render_site():
    st.set_page_config(page_title="Gym Coach AI",page_icon="🏋",layout="wide",initial_sidebar_state="collapsed")
    css()
    if st.query_params.get("page") in ("privacy","terms"):
        from services.ui.public_info import render_public_info
        render_public_info(st.query_params.get("page"));return
    try:database_ready("security-v1")
    except Exception:st.error("Workout database is temporarily unavailable. Please retry.");return
    if not render_login_wall():return
    st.markdown('<div class="app-brand-bar"><div class="brand"><span>G</span> GymCoach <small>AI</small></div><div class="brand-tagline">YOUR TRAINING STUDIO <i>•</i> MOVE WITH INTENT</div></div>',unsafe_allow_html=True)
    w=st.session_state.get("workout")
    nav=st.segmented_control("Navigation",["Dashboard","Training","Plan","Progress","Library","Profile"],default="Dashboard",disabled=bool(w),label_visibility="collapsed",key="nav",width="stretch") or "Dashboard"
    uid=st.session_state.user_id
    if st.session_state.get("coach_voice_uid")!=uid:
        st.session_state.coach_voice=bool(get_profile(uid)["coach_voice"]);st.session_state.coach_voice_uid=uid
    if not w:
        tz=st.context.timezone
        if tz and st.session_state.get("browser_timezone_synced")!=(uid,tz):
            try:
                if save_browser_timezone(uid,tz):st.session_state.browser_timezone_synced=(uid,tz)
            except Exception:pass

        if nav!="Training":st.session_state.pop("quick_requested",None)
        if nav=="Training" and not st.session_state.get("quick_requested"):training_home(uid);return
        if nav=="Dashboard":dashboard(uid);return
        if nav=="Plan":planner(uid,EXERCISE_OPTIONS);return
        if nav=="Progress":progress(uid);return
        if nav=="Library":guide();return
        if nav=="Profile":
            profile(uid)
            with st.container(border=True,key="account-actions"):
                account=get_profile(uid)
                info,action=st.columns([2.7,1.65],gap="medium",vertical_alignment="center")
                with info:
                    st.markdown('<div class="section-kicker">ACCOUNT & SECURITY</div>',unsafe_allow_html=True)
                    st.subheader("Your session")
                    st.caption("Your saved workouts stay in your account after sign-out.")
                with action:
                    if account["provider"]!="google":
                        change,logout=st.columns(2,gap="small")
                        if change.button("Change password",key="change-password",width="stretch"):change_password_dialog(uid)
                    else:logout=st
                    if logout.button("Sign out",icon=":material/logout:",key="signout",width="stretch"):
                        logged=bool(st.user.get("is_logged_in",False));st.session_state.clear()
                        if logged:st.logout()
                        else:st.rerun()
                if st.session_state.get("password_notice"):st.markdown(f'<div class="profile-saved-notice" role="status">{escape(st.session_state.pop("password_notice"))}</div>',unsafe_allow_html=True)
            return
    if w or st.session_state.get("quick_requested"):
        st.markdown('<header class="active-training-title"><div><span>TRAINING STUDIO</span><div class="active-training-heading" role="heading" aria-level="1">Train with intent.</div></div><p>Private camera · Real-time coaching</p></header>',unsafe_allow_html=True)
    else:_title("TRAINING STUDIO","Train with intent.","Set a goal, switch on your private camera, and follow real-time pose cues.")
    notice_slot=st.empty()
    if st.session_state.get("notice"):notice_slot.success(st.session_state.pop("notice"))
    routine=st.session_state.get("routine")
    final_result=st.session_state.get("routine_result")
    if routine and w:
        next_index=routine.next_pending() if not final_result else None
        next_text=f"Next: {escape(routine.entries[next_index][0])}" if next_index is not None else "Final exercise"
        st.markdown(f'<div class="active-routine-line"><strong>Today&#39;s routine: Exercise {min(routine.index+1,len(routine.entries))} of {len(routine.entries)}</strong><span>{next_text}</span></div>',unsafe_allow_html=True)
        with st.container(key="routine-rest-slot"):
            if final_result:
                with st.container(border=True,key="routine-finish"):
                    success=final_result["completed"]==final_result["total"]
                    headline="Workout completed successfully!" if success else "Routine finished"
                    symbol="✓" if success else "•"
                    st.markdown(f'<div class="finish-visual"><div class="finish-medal">{symbol}</div><span>SESSION SUMMARY</span><h2>{headline}</h2><p>{final_result["completed"]} of {final_result["total"]} exercises completed</p><small>{final_result["skipped"]} skipped · Your tracked progress is saved.</small></div>',unsafe_allow_html=True)
                    st.button("OK",type="primary",width="stretch",key="routine-ok",on_click=dismiss_routine)
            elif st.session_state.get("rest_until"):
                with st.container(border=True,key="routine-rest"):
                    countdown,extend,skip=st.columns([1.2,1,1],gap="small",vertical_alignment="center")
                    with countdown:rest_timer()
                    with extend:
                        if st.button("+10 seconds",width="stretch",key="rest-extend"):
                            st.session_state.rest_until=max(time.time(),st.session_state.rest_until)+10;st.rerun()
                    with skip:
                        if st.button("Continue now",width="stretch",key="rest-skip"):
                            try:advance_routine();st.rerun()
                            except Exception:st.error("Could not save yet. Retry.")
    if w:
        with st.container(border=True,key="training-active-controls"):
            if routine:summary,skip,end=st.columns([2.6,1,1],gap="small",vertical_alignment="center")
            else:summary,end=st.columns([2.6,1.4],gap="small",vertical_alignment="center")
            units="seconds" if w.exercise=="Plank" else "reps"
            with summary:st.markdown(f'<div class="active-exercise-summary"><span>CURRENT EXERCISE</span><strong>{escape(w.exercise)}</strong><small>{w.sets} sets × {w.reps_per_set} {units}</small></div>',unsafe_allow_html=True)
            if routine:
                with skip:
                    if st.button(("Continue next exercise" if routine.next_pending() is not None else "Finish routine") if w.complete else "Skip exercise",type="primary" if w.complete else "secondary",width="stretch",key="routine-next",disabled=bool(final_result)):
                        try:advance_routine();st.rerun()
                        except Exception:st.error("Could not save yet. Retry before leaving.");return
                with end:
                    if st.button("End routine",width="stretch",disabled=bool(final_result)):
                        try:finish();st.rerun()
                        except Exception:st.error("Could not save yet. Retry before leaving.");return
            elif end.button("Finish & save workout",type="primary",width="stretch"):
                try:finish();st.rerun()
                except Exception:st.error("Could not save yet. Retry before leaving.");return
            exercise=w.exercise
    else:
        with st.container(border=True,key="training-quick-controls"):
            exercise=st.session_state.get("exercise")
            if exercise not in GUIDE:
                st.button("Choose from library",on_click=lambda:st.session_state.update(nav="Library"),width="stretch")
                return
            summary,c,d,action=st.columns([1.75,1,1.2,1.2],gap="small",vertical_alignment="center")
            with summary:
                st.markdown(f'<div class="active-exercise-summary"><span>QUICK WORKOUT</span><strong>{escape(exercise)}</strong><small>Set your target</small></div>',unsafe_allow_html=True)
            sets=c.number_input("Sets",1,20,3,1,key="plan_sets")
            timed=exercise=="Plank"
            if "plan_reps" in st.session_state:st.session_state.plan_reps=max(1,min(180 if timed else 50,int(st.session_state.plan_reps)))
            reps=d.number_input("Seconds per set" if timed else "Reps per set",1,180 if timed else 50,30 if timed else 10,1,key="plan_reps")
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
                result=camera(w,voice=st.session_state.get("coach_voice",True),rest_until=st.session_state.get("rest_until",0),auto_start=False,routine_id=routine.id if routine else None,next_name=routine.entries[routine.next_pending()][0] if routine and not final_result and routine.next_pending() is not None else "",finished=("Workout completed successfully! Great work." if final_result["completed"]==final_result["total"] else f"Routine finished. {final_result['completed']} of {final_result['total']} exercises completed.") if final_result else "")
                w.sync_browser(result)
                if routine and not final_result and isinstance(result,dict) and result.get("session_id")==w.id and result.get("state")=="skip" and not w.complete:
                    try:advance_routine();st.rerun()
                    except Exception:st.error("Could not save yet. Use Skip exercise to retry.")
                if routine and not final_result and w.complete and isinstance(result,dict) and result.get("session_id")==w.id and result.get("state")=="complete":
                    if not st.session_state.get("rest_until"):
                        try:
                            _save_current()
                            if routine.next_pending() is None:advance_routine();st.rerun()
                            st.session_state.rest_until=time.time()+15
                            st.session_state.auto_camera=False
                            st.rerun()
                        except Exception:st.error("Could not save yet. Retry using Continue next exercise.")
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
        if routine and w and not final_result:
            added=int(bool(w.complete and routine.statuses[routine.index]!="completed"))
            st.progress(min(1,(routine.completed+routine.skipped+added)/len(routine.entries)),text=f"{routine.completed+added} completed | {routine.skipped} skipped | {w.exercise}")
            render_routine_navigation(routine)
    st.caption("AI coaching is approximate, not medical advice. Take breaks and stop if uncomfortable.")
def site_footer():
    st.markdown(f'<footer class="gym-footer" aria-label="GymCoach footer"><div class="footer-identity"><span class="footer-logo">G</span><div><strong>GymCoach AI</strong><small>Move with intent.</small></div></div><div class="footer-private">Camera processing stays on your device.</div><div class="footer-links"><a href="?page=privacy" target="_self">Privacy policy</a><a href="?page=terms" target="_self">Terms of use</a><small>&copy; {date.today().year} GymCoach AI</small></div></footer>',unsafe_allow_html=True)
def main():
    render_site()
    site_footer()
if __name__=="__main__":main()


