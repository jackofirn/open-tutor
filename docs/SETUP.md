# Setting up Open Tutor

> **The easy way is the start file:** see [Install](../README.md#install) in the README. This page covers
> manual installation in a terminal and troubleshooting. If you used the start file, skip the parts that install it.

## Install and start

1. **Get Python 3.10 or newer.** Type `python --version` (Windows) or `python3 --version` (macOS, Linux) in a terminal. If
   it is missing or older, install it from <https://www.python.org/downloads/>. On Windows, tick "Add python.exe to PATH".
2. Choose **Code → Download ZIP** on GitHub and extract the archive.
3. **Open a terminal in that folder**: `cd open-tutor`.
4. **Make a private place for its packages**, so nothing else on your computer changes:
   - Windows: `python -m venv .venv` and then `.venv\Scripts\activate`
   - macOS, Linux: `python3 -m venv .venv` and then `source .venv/bin/activate`
5. **Install:** `pip install .`
6. **Start:** `open-tutor`, then open <http://127.0.0.1:8000>. Press Ctrl+C in the terminal to stop.

Next time, repeat steps 3, 4 (only the second command) and 6.

## Add an AI tutor

This is optional. It adds an "Ask the tutor" box. Your question, the course text for that page and your answers to it today
are sent to the model. An online service may charge you.

1. Copy `.env.example` to a new file called `.env`.
2. Remove the `#` in front of the lines you need and fill them in:
   - **A model on your own computer:** start a server with an OpenAI-style address, such as Ollama or LM Studio. Set
     `OPEN_TUTOR_BASE_URL` and `OPEN_TUTOR_MODEL`. Choose a model that supports tool calls if you can.
   - **An online service:** set `OPEN_TUTOR_PROVIDER` (`openai` or `anthropic`), `OPEN_TUTOR_API_KEY` and
     `OPEN_TUTOR_MODEL`, using a model name from the service's own list.
3. Start `open-tutor` again from the same folder. The top right corner shows the model's name.

Keep `.env` to yourself. Git ignores it.

## Move or erase your progress

Everything is in `progress.db`, in the folder printed when the app starts. Stop the app, then copy that file to move your
progress, or delete it to start over.

## Docker

```bash
docker build -t open-tutor .
docker run --rm -p 127.0.0.1:8000:8000 -v open-tutor:/data open-tutor
```

The image hasn't been built or tested yet. Keep the `127.0.0.1:` part. There is no login, so anyone who can reach the port can use the app.

## Troubleshooting

| What you see | What to do |
|---|---|
| `open-tutor: command not found` | Activate the environment again (step 4, second command). |
| Windows won't run the activate script | Use the Command Prompt, not PowerShell, or start the app with `.venv\Scripts\open-tutor`. |
| `address already in use` | Another program has port 8000. Use `open-tutor --port 8010`. |
| "Unknown host" | Open the page as `127.0.0.1` or `localhost`, or add the name to `OPEN_TUTOR_HOSTS`. |
| "Course not loaded" | Run `open-tutor check` for the reason. |
| "The AI service answered with error 401" or 404 | Check the key (401) or the model name and address (404). |
| Maths looks uneven on Linux | Install a maths font, for example the package `fonts-stix` or `fonts-lmodern`. |
| Fractions look flat | Your browser is old. Maths needs Chrome or Edge 109, Firefox, or Safari. |
