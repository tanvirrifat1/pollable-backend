# Poll Feed Mini Doc

This project does not use a pure newest-first feed for the main poll timeline.

The main feed is built by `FeedAlgorithm.get_ranked_feed()` in `polls/feed_algorithm.py`.

## What goes into the main feed

Only polls that match all of these rules are considered:

- `is_draft = False`
- `privacy` is `everyone` or `only_following`
- `poll_of_the_day = False`

Anonymous polls are not treated specially by the ranking code. If an anonymous poll is above another poll, it is because of score and feed mixing, not because it is anonymous.

## How ranking works

Each candidate poll gets a score from these factors:

1. `recency`
   - Weight: `RECENCY_WEIGHT = 400`
   - Polls created within the first 24 hours all get the same recency score of `100`.
   - That means a brand-new poll and a 12-hour-old poll both get the same recency contribution.

2. `engagement`
   - Weight: `ENGAGEMENT_WEIGHT = 30`
   - Engagement formula:
   - `votes * 2 + reactions * 1.5 + comments * 1`

3. `interest match`
   - Weight: `INTEREST_WEIGHT = 50`
   - The system looks at topics the current user has interacted with before.
   - Matching topics increase the score.

4. `boost`
   - Weight: `BOOST_WEIGHT = 500`
   - If a poll has an active `PollBoost`, it gets an extra score bump.
   - The bump is `500 * boost_multiplier`.
   - Current default `boost_multiplier` is `2.0`, so the default boost bonus is `1000`.

5. `discovery/randomization`
   - After base scoring, the algorithm applies a random bonus between `0%` and `15%`.
   - This means feed order can vary between requests.

## Why a new poll may not appear first

If your new poll appeared second under a poll from 12 hours earlier, that is expected under the current algorithm.

The most likely reason is this:

- both polls were still inside the first 24 hours, so both got the same full recency score
- the older poll may have had more engagement
- or it matched the viewer's interests better
- or random discovery slightly lifted it above your poll

So the main feed is not strict chronological ordering.

## How boosts affect position

Boosted polls do get a score increase, but the code does not simply pin all boosted polls to the top.

After scoring, the feed is mixed using `_mix_feed()`:

- regular polls and boosted polls are separated
- then boosted polls are inserted through the feed at intervals
- the current target ratio is about `25%` boosted and `75%` regular
- in practice, that means roughly one boosted post every four positions when enough boosted polls exist

## Will boosted polls always go to the top?

No.

Boosted polls are favored, but they are intended to be distributed through the feed, not stacked at the very top.

A boosted poll can still appear near the top if:

- it already has a high base score
- it is recent
- it has engagement
- its boost bonus pushes it above other candidates

But the current implementation is designed to mix boosted polls into the feed rather than forcing all of them into positions 1, 2, 3.

## Practical summary

- Main feed = score-based, not newest-first
- First 24 hours = full recency score for all polls in that window
- Boosts help visibility, but do not guarantee the top slot
- Boosted polls are mixed through the feed, not grouped at the top
- Engagement, interest match, and random discovery can all change order

## Files to check

- `polls/feed_algorithm.py`
- `polls/consumers.py`
- `billing/models.py`