from datetime import timedelta

from open_tutor import mastery, store


def level(course, topic):
    return mastery.states(course)[topic].level


def do(course, question, right=True):
    store.add_attempt(course.id, question, "x", right)


def test_levels_and_the_mistake_cap(clock, mechanics):
    c, t = mechanics, "constant-velocity"
    assert level(c, t) == "not started"
    do(c, "tram-velocity", right=False)
    assert level(c, t) == "learning"
    do(c, "tram-velocity")                      # same question, same day: helped by the first try
    assert level(c, t) == "assisted" and mastery.states(c)[t].mistake
    do(c, "falling-line")                       # another question, alone
    assert level(c, t) == "independent" and not mastery.states(c)[t].mistake
    clock.days(1)
    do(c, "tram-velocity")
    assert level(c, t) == "independent"         # one day apart isn't enough
    clock.days(1)
    do(c, "falling-line")
    assert level(c, t) == "retained"
    do(c, "tram-velocity", right=False)
    assert level(c, t) == "assisted"            # an open mistake holds the level down


def test_help_before_an_answer_counts(clock, mechanics):
    for kind in ("hint", "tutor"):
        store.add_help(mechanics.id, "tram-velocity", kind)
        do(mechanics, "tram-velocity")
        assert store.attempts(mechanics.id)[-1]["help"] >= 1
        assert level(mechanics, "constant-velocity") == "assisted"
        clock.days(1)
    do(mechanics, "tram-velocity")              # help on another day doesn't count
    assert level(mechanics, "constant-velocity") == "independent"


def test_reviews_after_1_3_and_7_days(clock, mechanics):
    t = "constant-velocity"

    def due():
        d = mastery.states(mechanics)[t].due
        return d and (d - clock.now.date()).days
    do(mechanics, "tram-velocity")
    assert due() == 1
    do(mechanics, "falling-line")               # early practice doesn't move the review
    assert due() == 1
    for wait, following in ((1, 3), (3, 7), (7, None)):
        clock.days(wait)
        do(mechanics, "tram-velocity")
        assert due() == following
    do(mechanics, "falling-line", right=False)  # a miss starts over
    assert due() == 1


def test_what_comes_next(clock, mechanics):
    q, why = mastery.next_question(mechanics)
    assert q.topics == ["constant-velocity"] and why.startswith("New topic")
    do(mechanics, q.id, right=False)
    other, why = mastery.next_question(mechanics)
    assert other.id != q.id and other.topics == q.topics and "missed" in why
    do(mechanics, other.id)
    assert mastery.next_question(mechanics)[0].topics == ["constant-acceleration"]
    clock.days(1)
    assert mastery.next_question(mechanics)[1] == "Review: Constant velocity"


def test_a_perfect_student_finishes_the_day_and_later_the_course(clock, mechanics):
    for _day in range(15):
        while found := mastery.next_question(mechanics):
            do(mechanics, found[0].id)
        clock.days(1)
    s = mastery.summary(mechanics)
    assert s["percent"] == 100 and not s["due"]


def test_later_attempts_never_rewrite_earlier_ones(clock, mechanics):
    do(mechanics, "tram-velocity")
    first = store.attempts(mechanics.id)
    clock.now += timedelta(hours=1)
    do(mechanics, "tram-velocity", right=False)
    assert store.attempts(mechanics.id)[:1] == first


def test_attempts_at_deleted_questions_are_ignored(mechanics):
    do(mechanics, "no-longer-here")
    assert mastery.summary(mechanics)["percent"] == 0
