# Gym Coach AI

A responsive AI workout coach, based on the supplied exercise project. Original source attribution: PrinceKhunt16; source and publication permission confirmed by the project owner. Eleven exercises: squats, push-ups, biceps curls, shoulder press, lunges, jumping jacks, high knees, lateral raises, crunches, glute bridges, and timed planks.

Deployment uses the official MediaPipe full Pose Landmarker model in an on-device browser component. Camera video and pose landmarks stay in the browser; only rep counts and workout records are sent to the password-protected Streamlit/PostgreSQL application. No TURN provider, webcam streaming server, microphone or paid API is required. The previously verified server-side WebRTC implementation remains available in Git history and the local working copy, but the hosted camera no longer depends on it.

Local: `cd webcam`, pm ci`, download the official Pose Landmarker Full model to `public/models/pose_landmarker_full.task`, pm run build`; install Python requirements, then run `streamlit run main.py` from the project root. Use HTTPS or localhost for camera permissions. pm test` verifies repetition logic, `python -m unittest discover -s tests -v` verifies workout and account behavior (download the same model to `ml_models/pose_landmarker_full.task` for the legacy model test). Docker builds and verifies both portions, downloading Google's model with a pinned checksum. Configure `GYM_DATABASE_URL` on hosting for durable history, using verified TLS. Local SQLite records are separate.

Form guidance is approximate, not medical advice. Stop if painful or uncomfortable. Speech cues use an available local browser voice; text cues work independently. No camera footage is stored.


Personal dashboard, daily plans, progress calendar, streaks, optional height and weight, BMI, and approximate MET calorie estimates are saved per account. Legacy username accounts remain supported. Email/password registration and Google OIDC sign-in are supported. Google and password identities remain separate unless explicitly linked in a future authenticated flow. For hosted Google sign-in set GYM_GOOGLE_CLIENT_ID, GYM_GOOGLE_CLIENT_SECRET and GYM_GOOGLE_COOKIE_SECRET in Render, with the exact /oauth2callback redirect URI. Never commit these credentials. Calorie estimates are approximate and BMI is not a diagnosis.
