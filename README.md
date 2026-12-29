# Gym Coach AI

A responsive AI workout coach, based on the supplied exercise project. Original source attribution: PrinceKhunt16; source and publication permission confirmed by the project owner. Keep the five supported exercises: squats, push-ups, biceps curls, shoulder press, lunges.

Deployment uses the official MediaPipe full Pose Landmarker model in an on-device browser component. Camera video and pose landmarks stay in the browser; only rep counts and workout records are sent to the password-protected Streamlit/PostgreSQL application. No TURN provider, webcam streaming server, microphone or paid API is required. The previously verified server-side WebRTC implementation remains available in Git history and the local working copy, but the hosted camera no longer depends on it.

Local: `cd webcam`, `npm ci`, download the official Pose Landmarker Full model to `public/models/pose_landmarker_full.task`, `npm run build`; install Python requirements, then run `streamlit run main.py` from the project root. Use HTTPS or localhost for camera permissions. `npm test` verifies repetition logic, `python -m unittest discover -s tests -v` verifies workout and account behavior (download the same model to `ml_models/pose_landmarker_full.task` for the legacy model test). Docker builds and verifies both portions, downloading Google's model with a pinned checksum. Configure `GYM_DATABASE_URL` on hosting for durable history, using verified TLS. Local SQLite records are separate.

Form guidance is approximate, not medical advice. Stop if painful or uncomfortable. Speech cues use an available local browser voice; text cues work independently. No camera footage is stored.
