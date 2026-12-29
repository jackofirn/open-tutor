# Write your own course

A course is a folder of text files. No programming is needed. The quickest way to start is to copy
`src/open_tutor/courses/mechanics` and change it.

1. Make the folder `courses` inside your data folder (`.open-tutor` in your home folder, unless you changed it).
2. Put your course in it, for example `courses/astronomy`.
3. Run `open-tutor check` and fix what it reports.
4. Reload the page. You don't need to restart.

```text
astronomy/
  course.md                         title and a short description
  topics/
    1-the-sky/                      a unit; the number sets the order and isn't shown
      1-seasons.md                  a topic, called "seasons" in other files
      2-moon-phases.md
  questions/
    tilt.md                         one question
```

Use lowercase letters, digits and dashes in names. Every file starts with settings between two `---` lines, then the text
in Markdown. Don't rename a question that students have answered: their answers are filed under its name.

## A topic

```markdown
---
title: Moon phases
needs: [seasons]
---
The Moon doesn't make light. We see the part that the Sun lights up...
```

`needs` lists topics that should come first. A topic opens for "Next" once each of those has a right answer, even one with
help. Give every topic **at least two questions**, so a mistake can be retested with a different one the same day.

## A question

```markdown
---
title: A light trip
topics: [moon-phases]
kind: number
answer: "1.28"
unit: s
verify: 384000/300000
hints:
  - Which two quantities give you a time?
  - "Divide the distance by the speed: \\(t = d / c\\)."
---
The Moon is about 384000 km away. Light travels 300000 km each second. How long does moonlight take to reach us?

## Solution
\(t = d / c = 384000 / 300000 = 1.28\) s.
```

| Setting | Meaning |
|---|---|
| `title`, `topics`, `kind`, `answer` | Needed. A question can belong to several topics. |
| `hints` | Shown one at a time, so go from a nudge to the first step. |
| `unit` | Shown beside the box. Students may type it or leave it out. |
| `tolerance` | For `number`: the allowed relative error. The default 0.01 is 1%. |
| `positive` | `true` compares formulas only for positive letters, so `sqrt(x^2)` equals `x`. |
| `variables` | Extra letters a student may use, besides those in the answer. |
| `verify` | The answer worked out another way. `open-tutor check` fails if the two disagree. |
| `choices`, `feedback` | For `choice`: the options by letter, and what to say about each wrong one. |

### Kinds of answer

| `kind` | Right when | Example of `answer` |
|---|---|---|
| `choice` | the letter matches | `B` |
| `number` | it is within the tolerance | `"9.8"` or `sqrt(2)/2` |
| `expression` | the two formulas have the same value | `sqrt(2*a*d)` |
| `matrix` | every entry is equal; also for vectors | `"[[1,0],[0,1]]"` or `"[3,4]"` |
| `set` | the same values, in any order | `2, 5` |
| `basis` | the vectors are a basis of the same space | `"[1,1]"` for an eigenvector |

Answers can use `+ - * / ^`, brackets, `pi`, `e`, `i`, Greek names such as `theta`, and the functions `sqrt exp ln abs factorial
sin cos tan asin acos atan sinh cosh tanh det inv transpose rref rank diff`. `log` means the natural logarithm. `2x` and
`x(x+1)` multiply. `1/2x` means (1/2)x.

## Writing maths

Put LaTeX between `\(` and `\)` inside a line, or between `\[` and `\]` on its own. In the settings, put text in double quotes
if it contains `: ` or starts with a symbol, and then write each backslash twice.

## Sharing

Only share material you wrote or may pass on. Slides, textbook problems and past exams usually belong to someone else.
