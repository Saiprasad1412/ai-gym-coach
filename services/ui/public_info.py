import streamlit as st

def render_public_info(page):
    st.markdown('[Back to GymCoach](/)')
    if page == 'privacy':
        st.title('GymCoach AI privacy policy')
        st.write('GymCoach AI is a personal workout tracking and pose-coaching project.')
        st.subheader('Information used')
        st.write('Email/password accounts store the email and a salted password hash. Google sign-in uses your Google account identifier and verified email to create or access your account; basic profile claims can be returned by Google. We do not request access to Gmail, Drive, contacts, or other Google services. Optional display name, height, weight and timezone, exercise plans, workout counts, tracked times and estimated calories are stored in the account database.')
        st.subheader('Camera and storage')
        st.write('Camera access is optional. Video and pose landmarks are processed on your device, not uploaded or saved by GymCoach. Workout totals are sent to the hosted application. The app uses Render hosting, a Neon PostgreSQL database, and Google for optional sign-in. Hosting and authentication providers may process standard request and security information under their own policies. Authentication cookies maintain Google sign-in.')
        st.subheader('Your choices')
        st.write('Height and weight are optional and can be cleared from your profile. You may sign out and revoke GymCoach access in your Google account settings. Account records remain stored to provide saved progress. To request access or deletion of stored account records, contact the project maintainer privately using the support email listed in the Google sign-in consent screen. Do not post private details in public GitHub issues.')
        st.write('Google account data is used for sign-in and account identity only, not advertising or sale. Access to workout records is restricted to the signed-in account and authorized maintenance of the service.')
    else:
        st.title('GymCoach AI terms of use')
        st.write('GymCoach is an experimental fitness project for personal practice, not a medical service or professional trainer. Pose feedback, repetitions, BMI and calorie estimates may be inaccurate. Exercise at your own pace and stop if you feel pain or discomfort. Do not rely on this app for medical, nutrition or emergency decisions.')
        st.write('Use your own account, protect your credentials, and do not attempt to access another person’s records. Camera permission and profile measurements are optional. Service availability and features may change; export important workout history when needed.')
        st.markdown('[Privacy policy](?page=privacy)')