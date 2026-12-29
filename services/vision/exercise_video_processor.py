import time
from pathlib import Path
from types import SimpleNamespace
import cv2,av,numpy as np,mediapipe as mp,threading
from streamlit_webrtc import VideoProcessorBase
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from detectors.squat import SquatDetector
from detectors.pushup import PushUpDetector
from detectors.biceps_curl import BicepsCurlDetector
from detectors.shoulder_press import ShoulderPressDetector
from detectors.lunges import LungesDetector
from services.config.workout_config import POSE_CONNECTIONS
from core.rep_counter import RepCounter,measure

class VideoProcessorClass(VideoProcessorBase):
    def __init__(self,exercise_type="Squats",target=1000):
        self._lock=threading.Lock()
        self._process_lock=threading.Lock()
        self._latest_metrics=None
        self._exercise_type=exercise_type
        model_path=Path(__file__).resolve().parents[2]/"ml_models"/"pose_landmarker_full.task"
        base=python.BaseOptions(model_asset_path=str(model_path))
        options=vision.PoseLandmarkerOptions(base_options=base,running_mode=vision.RunningMode.VIDEO,min_pose_detection_confidence=.7,min_pose_presence_confidence=.7,min_tracking_confidence=.7,output_segmentation_masks=False)
        self._landmarker=vision.PoseLandmarker.create_from_options(options)
        self._detectors={"Squats":SquatDetector(),"Push-ups":PushUpDetector(),"Biceps Curls (Dumbbell)":BicepsCurlDetector(),"Shoulder Press":ShoulderPressDetector(),"Lunges":LungesDetector()}
        self._counter=RepCounter(exercise_type,target)
        self._ts=0
    def get_latest_metrics(self):
        with self._lock:return None if self._latest_metrics is None else self._latest_metrics.copy()
    def _set(self,metrics):
        with self._lock:self._latest_metrics=metrics
    def _draw(self,img,points):
        h,w=img.shape[:2]
        for a,b in POSE_CONNECTIONS:
            p,q=points[a],points[b]
            if p.visibility>=.7 and q.visibility>=.7:
                cv2.line(img,(int(p.x*w),int(p.y*h)),(int(q.x*w),int(q.y*h)),(105,239,168),3,cv2.LINE_AA)
        for p in points:
            if p.visibility>=.7:cv2.circle(img,(int(p.x*w),int(p.y*h)),4,(238,249,240),-1,cv2.LINE_AA)
    def recv(self,frame):
        # Serialize inference and use monotonic timestamps even during dropped frames.
        with self._process_lock:
            img=np.ascontiguousarray(cv2.flip(frame.to_ndarray(format="bgr24"),1))
            rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
            self._ts=max(self._ts+1,time.monotonic_ns()//1_000_000)
            result=self._landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb),self._ts)
            metrics={"pose_detected":False,"reps":self._counter.reps}
            if result.pose_landmarks:
                pts=result.pose_landmarks[0]; ratio=img.shape[1]/max(1,img.shape[0])
                value=measure(self._exercise_type,pts,ratio)
                self._counter.update(value)
                if value is not None:
                    # Existing detector-specific metrics are kept, with corrected coordinate aspect.
                    corrected=[SimpleNamespace(x=p.x*ratio,y=p.y,visibility=p.visibility) for p in pts]
                    metrics=self._detectors[self._exercise_type].process(corrected)
                    metrics["pose_detected"]=True
                    self._draw(img,pts)
                metrics["reps"]=self._counter.reps
            else:self._counter.lose()
            if not metrics["pose_detected"]:
                cv2.putText(img,"MOVE INTO FRAME",(12,32),cv2.FONT_HERSHEY_SIMPLEX,.75,(105,239,168),2,cv2.LINE_AA)
            else:
                cv2.putText(img,f"REPS: {metrics['reps']}",(12,32),cv2.FONT_HERSHEY_SIMPLEX,.85,(105,239,168),2,cv2.LINE_AA)
            self._set(metrics)
            return av.VideoFrame.from_ndarray(img,format="bgr24")

