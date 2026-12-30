import unittest

from telugu_text import normalize, number_to_words


class TeluguText(unittest.TestCase):
    def test_numbers(self):
        for n, words in {
            0: "సున్నా", 19: "పంతొమ్మిది", 20: "ఇరవై", 45: "నలభై ఐదు", 100: "వంద",
            101: "నూట ఒకటి", 250: "రెండు వందల యాభై", 300: "మూడు వందలు", 1000: "వెయ్యి",
            2026: "రెండు వేల ఇరవై ఆరు", 100000: "లక్ష",
            125450: "లక్షా ఇరవై ఐదు వేల నాలుగు వందల యాభై", 30000000: "మూడు కోట్లు",
        }.items():
            self.assertEqual(number_to_words(n), words)

    def test_in_context(self):
        for raw, spoken in {
            "₹500": "ఐదు వందల రూపాయలు",
            "3000 మంది": "మూడు వేల మంది",
            "మొత్తం 500.": "మొత్తం ఐదు వందలు.",
            "₹2,00,00,000": "రెండు కోట్ల రూపాయలు",
            "35%": "ముప్పై ఐదు శాతం",
            "2026లో": "రెండు వేల ఇరవై ఆరులో",
            "15వ తేదీ": "పదిహేనవ తేదీ",
            "3.14": "మూడు పాయింట్ ఒకటి నాలుగు",
            "౧౦": "పది",
            "10:30": "పది ముప్పై",
            "0401": "సున్నా నాలుగు సున్నా ఒకటి",
            "అంకెలు లేవు.": "అంకెలు లేవు.",
        }.items():
            self.assertEqual(normalize(raw), spoken)

    def test_phone_is_read_digit_by_digit(self):
        self.assertEqual(len(normalize("9876543210").split()), 10)


if __name__ == "__main__":
    unittest.main()
