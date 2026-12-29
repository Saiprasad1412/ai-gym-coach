import unittest,numpy as np,av
from services.vision.exercise_video_processor import VideoProcessorClass
class ModelTest(unittest.TestCase):
 def test_real_model_blank_frames(self):
  p=VideoProcessorClass("Squats",5)
  for _ in range(5):
   frame=av.VideoFrame.from_ndarray(np.full((480,640,3),221,dtype=np.uint8),format="bgr24")
   result=p.recv(frame)
   self.assertEqual(result.width,640)
  m=p.get_latest_metrics();self.assertFalse(m["pose_detected"]);self.assertEqual(m["reps"],0)
if __name__=="__main__":unittest.main()

