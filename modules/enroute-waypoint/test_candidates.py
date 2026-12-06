import unittest

import intelligence.candidates as candidates


def place(place_id, detour=100, known_chain=False):
    return {
        candidates.PLACE_ID: place_id,
        candidates.NAME: place_id,
        candidates.CATEGORY: "cafe",
        candidates.DETOUR_SECONDS: detour,
        candidates.IS_KNOWN_CHAIN: known_chain,
    }


class Candidates(unittest.TestCase):
    def test_known_chain_excluded(self):
        local = place("local")
        chain = place("chain", known_chain=True)
        self.assertEqual(candidates.filter_candidates([chain, local]), [local])

    def test_detour_limit_and_override(self):
        boundary = place("boundary", 300)
        over = place("over", 301)
        self.assertEqual(candidates.filter_candidates([boundary, over]), [boundary])
        settings = {candidates.MAX_DETOUR_SECONDS: 301}
        self.assertEqual(candidates.filter_candidates([over], settings), [over])

    def test_previously_suggested_id_excluded(self):
        previous = place("seen")
        fresh = place("fresh")
        self.assertEqual(candidates.filter_candidates([previous, fresh], {}, {"seen"}), [fresh])

    def test_batch_keeps_first_eligible_record_for_each_place_id(self):
        ineligible = place("same", detour=301)
        first = place("same", detour=200)
        duplicate = place("same", detour=100)
        other = place("other", detour=150)
        options = [ineligible, first, duplicate, other]
        self.assertEqual(candidates.filter_candidates(options), [first, other])
        self.assertEqual(candidates.pick_suggestions(options), [other])

    def test_missing_required_fields_excluded(self):
        complete = place("complete")
        for field in complete:
            with self.subTest(field=field):
                incomplete = complete.copy()
                del incomplete[field]
                self.assertEqual(candidates.filter_candidates([incomplete]), [])

    def test_missing_rating_allowed_and_ranked_after_present_rating(self):
        unrated = place("unrated")
        rated = {**place("rated"), candidates.RATING: 4.5}
        eligible = candidates.filter_candidates([unrated, rated])
        self.assertEqual(eligible, [unrated, rated])
        self.assertEqual(candidates.rank_candidates(eligible), [rated, unrated])

    def test_rank_priorities_and_stable_ties(self):
        chain = {**place("chain", 1, True), candidates.RATING: 5}
        farther = {**place("farther", 150), candidates.RATING: 5}
        lower = {**place("lower"), candidates.RATING: 3}
        first = {**place("first"), candidates.RATING: 4}
        second = {**place("second"), candidates.RATING: 4}
        self.assertEqual(
            candidates.rank_candidates([chain, farther, first, lower, second]),
            [first, second, lower, farther, chain],
        )

    def test_empty_input(self):
        self.assertEqual(candidates.pick_suggestions([]), [])

    def test_returns_one_suggestion_from_ranked_eligible_places(self):
        options = [place(str(index), 300 - index) for index in range(8)]
        options.append(place("chain", 1, True))
        self.assertEqual(candidates.pick_suggestions(options), [options[7]])
