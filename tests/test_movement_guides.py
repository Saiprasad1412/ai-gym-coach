import unittest
from xml.etree import ElementTree as ET
from services.ui.movement_guides import MOVES,svg,image_uri,DEMO_STEPS,narrated_demo_html
from services.vision.browser_camera import EXERCISE_IDS

class MovementGuidesTest(unittest.TestCase):
    def test_catalog_and_svg(self):
        self.assertEqual(set(MOVES),set(EXERCISE_IDS))
        self.assertEqual(len(MOVES),11)
        ns={'s':'http://www.w3.org/2000/svg'}
        for exercise in MOVES:
            with self.subTest(exercise=exercise):
                static=ET.fromstring(svg(exercise))
                animated=ET.fromstring(svg(exercise,True))
                self.assertIsNone(static.find('.//s:animate',ns))
                self.assertIsNotNone(animated.find('.//s:animate',ns))
                self.assertTrue(image_uri(exercise).startswith('data:image/svg+xml;base64,'))
                self.assertNotIn('http',svg(exercise).replace('http://www.w3.org/2000/svg',''))

    def test_every_library_demo_has_voice_and_written_steps(self):
        self.assertEqual(set(DEMO_STEPS),set(MOVES))
        for exercise,steps in DEMO_STEPS.items():
            self.assertEqual(len(steps),3)
            demo=narrated_demo_html(exercise)
            self.assertIn("SpeechSynthesisUtterance",demo)
            self.assertIn("Play narrated demo",demo)
            self.assertIn("data:image/svg+xml;base64,",demo)
            self.assertNotIn("youtube.com",demo)
