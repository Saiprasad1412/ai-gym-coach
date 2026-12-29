"""Fast deterministic guidance; avoids API keys, transmitted metrics and network stalls."""
import json
import streamlit.components.v1 as components

def feedback(exercise,metrics,workout):
    if workout.complete:return "Workout complete. Nice work! You can finish and save this session."
    if not metrics or not metrics.get("pose_detected",False):return "Position your whole body in view. Good lighting helps the model track your movement."
    if exercise=="Squats":
        if metrics.get("back_angle",180)<120:return "Try a controlled descent and keep your torso comfortable."
        return "Squat with control and stand back up to complete the rep."
    if exercise=="Push-ups":
        if metrics.get("body_alignment")=="Poor Form":return "Try keeping your shoulders, hips and ankles aligned."
        return "Lower and press back up smoothly."
    if exercise=="Biceps Curls (Dumbbell)":
        if metrics.get("shoulder_status")=="ELBOW DRIFTING":return "Keep your upper arm steady."
        return "Curl and lower slowly; avoid swinging."
    if exercise=="Shoulder Press":return "Press overhead smoothly, then return to a comfortable start position."
    return "Step into a controlled lunge and return to standing."

def speak_browser(message):
    safe=json.dumps(message).replace("<","\\u003c")
    components.html(f"""<script>
    if ("speechSynthesis" in window) {{
      const msg=new SpeechSynthesisUtterance({safe});
      msg.lang="en"; msg.rate=1;
      window.speechSynthesis.cancel();window.speechSynthesis.speak(msg);
    }}
    </script>""",height=0)

