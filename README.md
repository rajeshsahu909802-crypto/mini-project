# mini-project

# Local AI-Powered CRUD API

**Name:** Rajesh Sahu

A FastAPI backend that stores notes in SQLite and answers questions with a Llama
model running locally through Ollama. It has a responsive web page and runs as a
Linux (systemd) service. No paid API key is needed.

## Install and run (Ubuntu / WSL)

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip git curl zstd
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2:1b

git clone https://github.com/YOUR_GITHUB_NAME/local-ai-api.git ~/local-ai-api
cd ~/local-ai-api
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000 --reload
```

Web page: http://localhost:8000  |  API docs: http://localhost:8000/docs

## Run as a service

Stop the app (Ctrl+C), then from the project folder:

```bash
sed -i "s/YOUR_USERNAME/$(whoami)/g" local-ai-api.service
sudo cp local-ai-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now local-ai-api
systemctl status local-ai-api
journalctl -u local-ai-api -n 30 --no-pager
```

## Endpoints

| Method | Address | What it does |
|---|---|---|
| GET | `/` | Web page |
| GET | `/health` | Health check |
| POST | `/notes` | Create a note (201) |
| GET | `/notes` | List all notes |
| GET | `/notes/{note_id}` | Get one note (404 if missing) |
| PUT | `/notes/{note_id}` | Replace a note (404 if missing) |
| DELETE | `/notes/{note_id}` | Delete a note (404 if missing) |
| POST | `/ai/ask` | Ask the model; saves question and answer (503 if unavailable) |
| GET | `/ai/history` | All saved questions and answers |

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Model used

`llama3.2:1b` (1.3 GB): it is small enough to run on most laptops.

## One problem I faced and how I solved it

_TODO: write your own._

## Screenshots

_Put your pictures in `screenshots/` with these names._

![1. ollama list and model reply](screenshots/1.png)
![2. /docs page and a successful request](screenshots/2.png)
![3. /ai/ask and /ai/history](screenshots/3.png)
![4. Service status after auto-restart](screenshots/4.png)
![5. journalctl logs](screenshots/5.png)
