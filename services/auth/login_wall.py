import streamlit as st
import time
from services.persistence.exercise_repository import register,authenticate

def render_login_wall():
    if st.session_state.get("user_id"):return True
    left,right=st.columns([1.2,1],vertical_alignment="center",gap="large")
    with left:
        st.markdown('<div class="eyebrow">AI-ASSISTED TRAINING</div><h1 class="hero-title">Train with intent.<br>Move with feedback.</h1><p class="muted">Track real-time repetitions and get simple form cues for five focused exercises. Build a workout plan and review your progress.</p><div class="feature-pills"><span>5 exercises</span><span>Live pose tracking</span><span>Voice cues</span></div>',unsafe_allow_html=True)
        st.caption("Camera access is requested only when you start tracking. Video and pose landmarks are processed in your browser and never sent to the server.")
    with right:
        with st.container(border=True):
            st.subheader("Your training space")
            mode=st.segmented_control("Account",["Sign in","Create account"],default="Sign in",label_visibility="collapsed")
            with st.form("auth"):
                username=st.text_input("Username",max_chars=40,placeholder="Your username")
                password=st.text_input("Password",type="password",max_chars=128)
                clicked=st.form_submit_button(mode or "Sign in",type="primary",width="stretch")
            if clicked:
                if time.monotonic()<st.session_state.get("auth_retry_after",0):
                    st.warning("Wait a few seconds before trying again.")
                    return False
                try:
                    user=register(username,password) if mode=="Create account" else authenticate(username,password)
                    if not user:
                        st.session_state.auth_retry_after=time.monotonic()+3
                        st.error("Username or password is incorrect.")
                    else:
                        st.session_state.user_id=user["id"];st.session_state.username=user["username"];st.rerun()
                except ValueError as e:st.error(str(e))
                except Exception:st.error("Could not access the account database. Try again shortly.")
    return False


