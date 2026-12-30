import unittest
from services.ui.personal_pages import _bmi_category, _bmi_scale

class BmiScaleTest(unittest.TestCase):
    def test_category_boundaries(self):
        for value,expected in ((18.4,"Underweight"),(18.5,"Healthy weight"),(24.9,"Healthy weight"),(25,"Overweight"),(29.9,"Overweight"),(30,"Obesity range")):
            with self.subTest(value=value):
                self.assertEqual(_bmi_category(value)[0],expected)
                self.assertIn(f"BMI {value:.1f}, {expected}",_bmi_scale(value))
    def test_marker_endpoints_and_missing(self):
        self.assertIn("--pos:0.000%",_bmi_scale(10))
        self.assertIn("--pos:100.000%",_bmi_scale(45))
        self.assertNotIn("bmi-marker",_bmi_scale(None))
