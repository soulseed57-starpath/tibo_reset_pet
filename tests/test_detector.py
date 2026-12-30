import unittest

from tibo_reset_pet.detector import classify

samples = {
    "scheduled": [
        "Reset lands by 6pm PST",
        "We will reset tomorrow",
        "Global reset by EOD",
        "We will be reseting rate limits in a bit.",
        "明天重置",
    ],
    "pressed": ["Reset button pressed"],
    "implicit_press": ["At noon something was pressed", "按下了一个按钮"],
    "context": ["Done", "When is a good time?", "By midnight PST", "Back to 100%"],
    "propagating": ["Mostly propagated"],
    "completed": ["Reset landed", "We have reset usage limits across all plans"],
    "banked": ["One banked reset for everyone"],
    "excluded": [
        "No reset tomorrow",
        "We will not reset tomorrow",
        "Reset your password",
        "I demand a reset",
        "Generate sound for my reset button",
    ],
    "none": [
        "The button is blue",
        "I was impressed",
        "Which plugin?",
        "Try GPT today",
        "Usage limits increased",
    ],
    "question": ["Should we reset today?"],
}


class ClassificationTests(unittest.TestCase):
    def test_examples(self):
        for expected, texts in samples.items():
            for text in texts:
                with self.subTest(text=text):
                    self.assertEqual(classify(text)["id"], expected)
