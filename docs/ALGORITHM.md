# How the teaching works

## Who decides what

| Job | Done by |
|---|---|
| Is this answer right? | `courses.grade`: exact maths, never a language model |
| How well is a topic known? | `mastery.states`: computed from the list of attempts |
| What comes next? | `mastery.next_question` |
| Explaining, and answering questions | the course files, and a language model if one is set up |

A model gets six tools, and all of them only read: `get_topic`, `get_question`, `get_key`, `search_notes`, `calculate` and
`check_math`. It has no way to record an attempt, change a level, open a file or run a command. `get_key` refuses until
the student has answered that question today, and the instructions sent to the model leave the key out until then too.

A model can still work out an answer by itself and give it away; it is only told not to. That is why asking the tutor before
answering counts as help.

## Levels

Each attempt has one of three outcomes: **wrong**, **right with help**, or **right alone**. It counts as help if, today and
since the last answer, the student opened a hint, asked the tutor or opened the solution. A second try at the same question on
the same day also counts as help, because the first try gave feedback.

| Level | Rule |
|---|---|
| not started | no attempts |
| learning | an attempt, but none right |
| assisted | right with help, **or** a higher level with an open mistake |
| independent | right alone at least once |
| retained | right alone twice, at least 2 days apart |

A wrong answer opens a mistake on the question's topics. It closes at the next right-alone answer on that topic: a different
question the same day, or any question on a later day.

## Reviews

The first attempt schedules a review for the next day. Passing reviews alone moves the next one to 3 days, then 7, then none.
A right answer with help on a review day asks again the next day. A wrong answer starts over at 1 day. Practice before the
review date changes nothing, so cramming doesn't push reviews away.

## What comes next

1. Topics with a review due, oldest first.
2. Topics with an open mistake.
3. The first topic, in course order, that isn't independent yet and whose `needs` are met.

Within a topic it picks the question answered longest ago, and never one already answered today. If nothing is left, the
day is done.

These numbers (2 days; 1, 3 and 7 days) are common-sense settings at the top of `mastery.py`. They haven't been tested in a study.

## Why nothing is stored but attempts

Levels and reviews are worked out again each time by replaying the attempts. They can't get out of step with what happened, and
changing a rule applies it to the whole history at once.
