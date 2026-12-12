import contextlib

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

import traffic_light


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    traffic_light.start_cycle()
    yield
    await traffic_light.stop_all()


app = FastAPI(lifespan=lifespan)


@app.get("/state")
async def get_state() -> dict:
    return traffic_light.state()


@app.post("/toggle")
async def toggle() -> dict:
    return await traffic_light.toggle()


@app.get("/killed")
async def get_killed() -> list[str]:
    return traffic_light.killed


@app.get("/", response_class=HTMLResponse)
async def page() -> str:
    return PAGE


PAGE = """<!doctype html>
<title>Async traffic light</title>
<style>
  body { background: #111; color: #eee; font-family: sans-serif; text-align: center; }
  #light { width: 160px; height: 160px; border-radius: 50%; margin: 40px auto; background: #333; }
  #light.GREEN { background: #2e2; box-shadow: 0 0 60px #2e2; }
  #light.RED { background: #e22; box-shadow: 0 0 60px #e22; }
  button { font-size: 18px; padding: 8px 20px; }
  pre { font-size: 16px; }
</style>
<div id="light"></div>
<button onclick="fetch('/toggle', {method: 'POST'})">Toggle cycle / solid green</button>
<p>Current task: <b id="current"></b></p>
<p>Last killed: <b id="killed"></b></p>
<p>Live tasks:</p>
<pre id="tasks"></pre>
<p>Killed task ids:</p>
<pre id="killedlist"></pre>
<script>
  setInterval(async () => {
    const s = await (await fetch('/state')).json();
    document.getElementById('light').className = s.color || '';
    document.getElementById('current').textContent = s.current || '-';
    document.getElementById('killed').textContent = s.killed.at(-1) || '-';
    document.getElementById('tasks').textContent = s.tasks.join('\\n');
    document.getElementById('killedlist').textContent = s.killed.join('\\n');
  }, 100);
</script>
"""
