# NetPulse

Install the dependencies in the project virtual environment:

```bash
pip install -r requirements.txt
```

Start the API from the project root:

```bash
uvicorn app.main:app --reload
```

Device and alert data are stored in memory and are cleared whenever the API process restarts.