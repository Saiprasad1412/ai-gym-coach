import os,time,streamlit as st
from services.persistence.exercise_repository import register_email,authenticate,google_user
from pathlib import Path
from base64 import b64encode

def _google_enabled():
    return bool(os.getenv("GYM_GOOGLE_CLIENT_ID") and os.getenv("GYM_GOOGLE_CLIENT_SECRET") and os.getenv("GYM_GOOGLE_COOKIE_SECRET"))
def _session(user):
    st.session_state.user_id=user["id"];st.session_state.username=user["username"]
def render_login_wall():
    if st.session_state.get("user_id"):return True
    if _google_enabled() and st.user.is_logged_in:
        try:
            _session(google_user(st.user.get("sub"),st.user.get("email"),st.user.get("email_verified")))
            return True
        except ValueError as e:st.error(str(e));st.button("Sign out of Google session",on_click=st.logout);return False
        except Exception:st.error("Could not sign in. Try again.");st.button("Sign out of Google session",on_click=st.logout);return False
    hero=Path(__file__).resolve().parents[2]/"static"/"gym-hero.webp"
    uri="data:image/webp;base64,"+b64encode(hero.read_bytes()).decode() if hero.is_file() else ""
    st.markdown('<div class="app-brand-bar"><div class="brand"><span>G</span> GymCoach <small>AI</small></div><div class="brand-tagline">PERSONAL TRAINING STUDIO</div></div>',unsafe_allow_html=True)
    left,right=st.columns([1.15,1],vertical_alignment="center",gap="large")
    with left:
        st.markdown(f'<section class="login-photo-hero" style="--gym-photo:url({uri})"><div class="login-photo-copy"><div class="eyebrow">YOUR PERSONAL TRAINING SPACE</div><h1 class="hero-title">Move with purpose.<br>Build your routine.</h1><p class="muted">AI-assisted training, personal daily goals and progress you can see. Practice at your own pace.</p><div class="feature-pills"><span>11 exercises</span><span>Private camera</span><span>Daily progress</span></div></div></section>',unsafe_allow_html=True)
        st.caption("Video and pose landmarks stay on your device. Your selected profile and workout records are saved privately to your account.")
    with right:
        with st.container(border=True,key="login-card"):
            st.markdown('<div class="auth-header"><span class="auth-kicker">MEMBER ACCESS</span><h2>Welcome to GymCoach</h2><p>Sign in to your account or start a new training routine.</p></div>',unsafe_allow_html=True)
            mode=st.segmented_control("Account",["Sign in","Create account"],default="Sign in",label_visibility="collapsed",key="auth_mode",width="stretch")
            google_active=_google_enabled()
            icon=Path(__file__).resolve().parents[2]/"static"/"google-g-logo.png"
            if icon.is_file():
                icon_uri="data:image/png;base64,"+b64encode(icon.read_bytes()).decode()
                st.markdown(f'<style>.st-key-google_login button::before{{content:"";display:inline-block;width:18px;height:18px;flex:0 0 18px;background:url("{icon_uri}") center / contain no-repeat}}</style>',unsafe_allow_html=True)
            if st.button("Continue with Google",width="stretch",key="google_login",disabled=not google_active):
                st.login()
            if not google_active:st.caption("Google sign-in is enabled on the hosted website, not this local preview.")
            st.markdown('<div class="auth-divider"><span></span><small>OR CONTINUE WITH EMAIL</small><span></span></div>',unsafe_allow_html=True)
            with st.form("auth",border=False):
                identifier=st.text_input("Email" if mode=="Create account" else "Email or username",max_chars=254,placeholder="you@example.com")
                password=st.text_input("Password",type="password",max_chars=128,placeholder="Enter your password")
                clicked=st.form_submit_button(mode or "Sign in",type="primary",width="stretch")
            if mode=="Create account":st.caption("Use an email you can access. Email recovery is not currently available.")
            else:st.caption("Existing username accounts can still sign in here.")
            st.markdown('<div class="auth-trust"><span>✓</span><strong>PRIVATE BY DESIGN</strong><small>Your training records stay in your account.</small></div>',unsafe_allow_html=True)
            if clicked:
                if time.monotonic()<st.session_state.get("auth_retry_after",0):st.warning("Wait a few seconds before trying again.");return False
                try:
                    user=register_email(identifier,password) if mode=="Create account" else authenticate(identifier,password)
                    if not user:st.session_state.auth_retry_after=time.monotonic()+3;st.error("Email or password is incorrect.")
                    else:_session(user);st.rerun()
                except ValueError as e:st.error(str(e))
                except Exception:st.error("Could not access the account database. Try again shortly.")
    st.caption("[Privacy policy](?page=privacy) | [Terms of use](?page=terms) · [Gym photo by Andrea Piacquadio](https://www.pexels.com/photo/determined-muscular-sportsman-exercising-with-dumbbell-3836878/)")
    return False

