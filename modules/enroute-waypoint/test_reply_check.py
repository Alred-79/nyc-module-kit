"""Chat replies: plain text, and claims that match the tools. No keys, no network."""
import unittest

from backend.reply_check import ELEVATOR_NOTE, NOT_LOOKED_UP, check_reply, is_transit_claim, plain_text, with_facts

PLACES = [{"name": "Joe's Cafe", "inspection_grade": "A", "detour_seconds": 180},
          {"name": "Thai Villa", "inspection_grade": "B", "detour_seconds": 60},
          {"name": "Pending Pho", "inspection_grade": "Z", "detour_seconds": None},
          {"name": "No Grade Deli", "inspection_grade": None, "detour_seconds": 240}]
WAITING = " is not on your route yet. Confirm it in the app to add it."


class PlainText(unittest.TestCase):
    def test_markdown_is_removed(self):
        for text, want in (
                ("**Bold** and *soft* and __strong__ and `code`", "Bold and soft and strong and code"),
                ("## Options\n* One\n* Two", "Options\n- One\n- Two"),
                ("See [the menu](https://example.com/a_(b)).", "See the menu."),
                ("1. **Joe's Cafe** – nice", "1. Joe's Cafe – nice"),
                ("an unclosed ** mark", "an unclosed  mark"),
                ("```\ntext\n```", "text")):
            self.assertEqual(plain_text(text), want)

    def test_ordinary_text_is_untouched(self):
        for text in ("5 * 3 = 15, rated 4.5", "snake_case_name", "#1 pick: E 16 St & Broadway", "A-B-C Deli - 3 min"):
            self.assertEqual(plain_text(text), text)


class Claims(unittest.TestCase):
    def check(self, text, want, **state):
        self.assertEqual(check_reply(text, PLACES, **state), want)

    def test_grades_match_the_city_record(self):
        self.check("Joe's Cafe has an A+ grade.", "Joe's Cafe has an A grade.")
        self.check("Joe's Cafe is graded A+.", "Joe's Cafe is graded A.")
        self.check("Thai Villa has an A inspection grade.", "Thai Villa has a B inspection grade.")
        self.check("1. Joe's Cafe: Grade A\n2. Thai Villa: Grade A", "1. Joe's Cafe: Grade A\n2. Thai Villa: Grade B")

    def test_a_grade_that_is_not_on_record_is_flagged(self):
        self.check("No Grade Deli has an A grade.", "No Grade Deli has an unconfirmed grade. "
                                                    "City records I checked show no current grade for No Grade Deli.")
        self.check("Pending Pho has an A grade.", "Pending Pho has an unconfirmed grade. "
                                                  "City records show Pending Pho as grade pending.")

    def test_detours_match_the_route(self):
        self.check("Thai Villa is a 5-minute detour.", "Thai Villa is a 1-minute detour.")
        self.check("Joe's Cafe is a 3 min detour.", "Joe's Cafe is a 3 min detour.")
        for text in ("Joe's Cafe is 10 minutes from here.", "Joe's Cafe is within your 5-minute detour limit.",
                     "Joe's Cafe is under a 5-minute detour."):
            self.check(text, text)

    def test_a_stop_is_never_called_added_before_it_is_confirmed(self):
        for text in ("I've added Joe's Cafe to your route!", "Joe's Cafe has been added to your route.",
                     "Joe's Cafe is now on your route.", "Your route now includes Joe's Cafe.",
                     "Done! Added Joe's Cafe."):
            self.assertIn("Joe's Cafe" + WAITING, check_reply(text, PLACES, pending="Joe's Cafe"))
            self.assertEqual(check_reply(text, PLACES, on_route=["Joe's Cafe"]), text)
        self.check("It has been added. Enjoy!", "Joe's Cafe" + WAITING + " Enjoy!", pending="Joe's Cafe")

    def test_true_sentences_about_stops_are_kept(self):
        for text in ("Joe's Cafe will be added once you confirm.", "Joe's Cafe is a cafe on your route.",
                     "Joe's Cafe has not been added yet.", "Want me to add Thai Villa?"):
            self.check(text, text, pending="Joe's Cafe")

    def test_an_elevator_is_never_called_working(self):
        for text in ("The elevator at Jay St is working.", "The elevators are currently in service."):
            self.check(text, ELEVATOR_NOTE)
        for text in ("The elevator is not working.", "No outage is listed, but that doesn't prove the elevator is working.",
                     "I can't confirm the elevator is working."):
            self.check(text, text)

    def test_other_letters_are_left_alone(self):
        for text in ("Take the A train to W 4 St.", "Joe's Cafe is on Avenue B.", "Vitamin C is sold there."):
            self.check(text, text)


class TransitFacts(unittest.TestCase):
    """Wrong answers the model really gave, without calling a tool."""
    MADE_UP = ("That report is verified against the MTA data and other riders.",
               "The latest time to leave Jay St-MetroTech is 23:45.", "Your trip is saved.",
               "I have reported EL708 at Jay St-MetroTech out of service.",
               "The report is now checked against MTA data and rider reports.")

    def test_claims_without_a_lookup_are_removed(self):
        for text in self.MADE_UP:
            self.assertTrue(is_transit_claim(text), text)
            self.assertEqual(with_facts("Thanks! " + text, []), "Thanks! " + NOT_LOOKED_UP)

    def test_looked_up_facts_replace_what_the_model_wrote(self):
        self.assertEqual(with_facts("Leave by 23:45. Have a good night!", ["Leave by 23:52."]),
                         "Leave by 23:52.\nHave a good night!")

    def test_other_replies_are_untouched(self):
        for text in ("Joe's Cafe opens at 8 am.", "Joe's Cafe is waiting for your confirmation on this trip.",
                     "Which station do you want to reach by 00:30?", "Grade A, inspected July 23, 2026."):
            self.assertEqual(with_facts(text, []), text)


if __name__ == "__main__":
    unittest.main()
