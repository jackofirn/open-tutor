# Open Tutor

A small study app that runs on your computer. It asks questions, **checks your answers in code**, and keeps track of which topics
you really know. If you like, you can add an AI tutor to talk to, but the AI only explains. It never decides whether you were
right, and it can't change your progress.

![A question page: a wrong answer with feedback, and hints](docs/screenshot.png)

Chatbots are good at explaining and unreliable at marking. They also tend to say "great, you've got it!" too early. So this
app splits the job:

- **Code marks.** `2x(x+1)` and `2x^2 + 2x` are the same answer, and any correct eigenvector counts.
- **Levels are computed** from what you solved, how much help you had, and whether you could still do it days later.
- **Mistakes come back.** A miss holds the topic's level down until you solve one alone.
- **The answer key is locked**, for you and for the AI, until you have tried the question that day.

It works without an account, an API key or an internet connection. Two short sample courses are included: introductory
mechanics and first steps in linear algebra, with 12 questions each. You can [write your own](docs/COURSES.md) as plain text files.

## Install

See the [step-by-step setup guide](docs/SETUP.md) for installation and configuration.

No programming needed. Works on Windows, Mac and Linux.

1. **Install Python** 3.10 or newer from [python.org/downloads](https://www.python.org/downloads/). On Windows, tick
   **Add python.exe to PATH** on the installer's first screen. On Ubuntu or Debian, run
   `sudo apt install python3 python3-venv` instead.
2. **Download this project:** [get the ZIP](https://github.com/jackofirn/open-tutor/archive/refs/heads/main.zip), or press the green **Code** button at the top of this page, then **Download ZIP**.
3. **Extract the ZIP.** On Windows, right-click it and choose **Extract All**; starting it from inside the ZIP doesn't work.
4. **Start it** from the extracted folder:

   | | |
   |---|---|
   | Windows | double-click `start.bat` |
   | Mac | double-click `start.command` |
   | Linux | open a terminal in the folder and run `./start.command` |

The first start sets everything up inside the project folder, which can take a minute and needs the internet. Then your
browser opens by itself. Keep the black window open while you use the page.

<details>
<summary><b>It doesn't start?</b></summary>

- **Windows shows a security warning.** Check where the download came from and review the startup scripts before running them. If you are unsure, cancel.
- **"Python is not installed yet"** on Windows, though it is: run Python's installer again, choose **Modify**, and turn on
  **Add Python to environment variables**.
- **macOS blocks the launcher.** Check the source of the download and review the scripts. If you trust the code, open Terminal in the extracted folder and run `python3 start.py`.
- **"Permission denied"** on Mac or Linux: run `python3 start.py` in the folder instead.
- **No page opens:** the black window shows the address, like `http://127.0.0.1:8000/`. Type it into your browser.
- **The setup stopped halfway:** check your internet connection and start it again. For a fresh install, rename the project’s hidden `.venv` folder to `.venv-backup` and restart.

</details>

### First steps

1. Open a sample course and press the next question. Hints and the solution open as you need them.
2. Optional: **turn on** at the top right adds an AI that explains, including a free one on your own computer.
3. To make your own course, see [docs/COURSES.md](docs/COURSES.md). Courses are text files.

### Stop, update, remove

- **Stop:** close the black window. **Start again:** the same way as the first time.
- **Your data:** in the folder `.open-tutor` in your home folder, so replacing the project folder doesn't touch it.
- **Update:** download the ZIP again and use the new folder instead of the old one.
- **Remove:** delete the project folder and `.open-tutor` in your home folder.

## With a terminal

The same without the start file, for people who are used to it. Open a terminal in the project folder.

You need Python 3.10 or newer. In a terminal, in this folder:

```bash
# macOS, Linux
python3 -m venv .venv && source .venv/bin/activate
pip install .
open-tutor
```

```bat
:: Windows (Command Prompt)
python -m venv .venv && .venv\Scripts\activate
pip install .
open-tutor
```

Then open <http://127.0.0.1:8000>.

## Commands

| Command | What it does |
|---|---|
| `open-tutor` | Start the app. `--port 8010` uses another port. |
| `open-tutor check [folder]` | Check courses: broken links between files, unreadable answers, answers that disagree with `verify`. |
| `open-tutor export mechanics` | Print your progress in a course as Markdown. |

## Settings

All optional. Set them as environment variables, or copy `.env.example` to `.env`.

| Variable | Meaning | Default |
|---|---|---|
| `OPEN_TUTOR_BASE_URL` | Address of an OpenAI-style server, such as Ollama on your computer | the provider's own |
| `OPEN_TUTOR_API_KEY` | Key for an online service | none |
| `OPEN_TUTOR_PROVIDER` | `openai` (also for local servers) or `anthropic` | `openai` |
| `OPEN_TUTOR_MODEL` | Name of the model; needed for the AI tutor | none |
| `OPEN_TUTOR_DATA` | Folder for your progress | `~/.open-tutor` |
| `OPEN_TUTOR_COURSES` | Folder with your own courses | `courses` in the data folder |
| `OPEN_TUTOR_HOSTS` | Extra host names the browser may use | none |

The AI tutor is off until you turn it on under **turn on** at the top right of the page, or set a key or an address here.
What is set here wins over the page. The app ignores keys that belong to other programs, such as `OPENAI_API_KEY`.

## How it works

```text
course files ──> questions ──> your answer ──> maths checker ──> attempts (SQLite)
     │                                         (own process)          │
     └──> notes, hints, solutions                       levels, reviews, next question
                    │                                                 │
                    └────────> AI tutor (optional, read-only) <───────┘
```

| File in `src/open_tutor/` | Job |
|---|---|
| `courses.py` | Reads course folders and marks answers |
| `mathparse.py`, `mathworker.py`, `mathcheck.py` | Reads maths without running it, and compares it with SymPy in a separate process |
| `mastery.py`, `store.py` | Levels, reviews and what comes next, all worked out from the list of attempts |
| `tutor.py` | What the AI is told, and its six read-only tools |
| `providers.py` | The one interface to a model: a single `reply` method |
| `web.py`, `cli.py` | The pages and the command |

- [How the teaching works](docs/ALGORITHM.md): the rules for levels and reviews
- [The maths sandbox](docs/SANDBOX.md): what it blocks and what it doesn't
- [Write your own course](docs/COURSES.md)

### Use another AI service

Write a class with a `name` and `reply(system, messages, tools, call_tool)` that returns text, and return it from `from_config` in
`providers.py`. The docstring there explains each part. The fake model in `tests/test_tutor.py` is a working example.

## Limits

- One student on one computer. There is no login, so don't put it on a network you don't control.
- It marks choices, numbers, formulas, matrices, sets and bases. It can't mark essays, proofs or your working.
- Formulas are compared at eight points. That catches ordinary mistakes but isn't a proof.
- An AI tutor can be wrong, and it can give an answer away even though it is told not to. Asking before you answer counts as help.
- The review schedule and level rules are common-sense choices. They haven't been tested in a study.
- The two AI providers are tested against a fake server only, not against the real services.
- So far it has been run on Linux with Python 3.10 and 3.14. The CI file also covers Windows and macOS, but hasn't run yet.

## Tests

```bash
pip install ".[test]"
python -m pytest
```

They use a fake model and never go online. They also work out every sample answer again and attack the maths checker with
hostile input.

## License

[MIT](LICENSE). See [THIRD_PARTY.md](THIRD_PARTY.md) for the packages it uses.
