# Gym Coach AI

Enhanced working copy of the supplied Streamlit/WebRTC gym coach. Original source reference: PrinceKhunt16 (preserve attribution). Existing five exercises only. MediaPipe pose landmarker full model, WebRTC, session planning, live counts, form guidance and voice cues retained. Password-protected accounts, per-user workout history, CSV export, and responsive UI. Raw camera frames are processed on server in memory and not stored. No microphone or generative AI key is required. Browser speech synthesis is optional; cues are approximate.

Local: install requirements in a Python 3.12 environment, acquire the official full Pose Landmarker model, place in ml_models/pose_landmarker_full.task, run `streamlit run main.py`. Use secure HTTPS for remote webcam access. For hosted persistence configure `GYM_DATABASE_URL` (TLS-enabled PostgreSQL). Without cloud DB, SQLite stores locally; hosted ephemeral files are not durable. For networks that require relay, configure a TURN service and credentials using the three GYM_TURN_* variables. STUN alone is not a guarantee of connection on every network.

Source and publication permission confirmed by the project owner. Original source attribution retained. No source credentials, raw frames, course assets or custom fonts included.


