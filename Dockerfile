FROM node:20-bookworm-slim AS camera_build
WORKDIR /camera
COPY webcam/package*.json ./
RUN npm ci
COPY webcam/ ./
RUN npm test && npm run build
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/matplotlib OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libportaudio2 libgomp1 ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=camera_build /camera/dist /app/webcam/dist
RUN mkdir -p ml_models && curl -fSL --retry 3 https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task -o ml_models/pose_landmarker_full.task && echo "5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1  ml_models/pose_landmarker_full.task" | sha256sum -c - && mkdir -p webcam/dist/models && cp ml_models/pose_landmarker_full.task webcam/dist/models/pose_landmarker_full.task
RUN python -c "import numpy, pyarrow, pyarrow.compute, streamlit, streamlit_webrtc; print(pyarrow.__version__)" && mkdir -p .local && env -u GYM_DATABASE_URL -u RENDER python -m unittest discover -s tests -v
EXPOSE 10000
CMD ["sh","-c","exec streamlit run main.py --server.address=0.0.0.0 --server.port=${PORT:-10000} --server.headless=true"]





