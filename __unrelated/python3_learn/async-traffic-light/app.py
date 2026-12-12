import contextlib

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

import traffic_light


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    traffic_light.start()
    yield
    await traffic_light.stop_all()


app = FastAPI(lifespan=lifespan)


@app.get("/state")
async def get_state() -> dict[str, object]:
    return traffic_light.state()


@app.post("/toggle")
async def toggle() -> dict[str, object]:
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
  #panel { display: inline-flex; gap: 24px; padding: 24px; margin: 40px auto; background: #888; border-radius: 12px; }
  .box { width: 140px; height: 140px; border-radius: 8px; background: #fff; }  /* inactive = white */
  #RED.on { background: #e22; }
  #GREEN.on { background: #2e2; }
  button { font-size: 18px; padding: 8px 20px; }
  pre { font-size: 16px; }
</style>
<div id="panel"><div class="box" id="RED"></div><div class="box on" id="GREEN"></div></div>
<br>
<button onclick="fetch('/toggle', {method: 'POST'})">Toggle RED / GREEN</button>
<p>Current task: <b id="current"></b></p>
<p>Last killed: <b id="killed"></b></p>
<p>Live tasks:</p>
<pre id="tasks"></pre>
<p>Killed task ids:</p>
<pre id="killedlist"></pre>
<p>State transition log (newest first):</p>
<pre id="events"></pre>
<script>
  setInterval(async () => {
    const s = await (await fetch('/state')).json();
    for (const c of ['RED', 'GREEN']) document.getElementById(c).classList.toggle('on', s.color === c && s.lit);
    document.getElementById('current').textContent = s.current || '-';
    document.getElementById('killed').textContent = s.killed.at(-1) || '-';
    document.getElementById('tasks').textContent = s.tasks.join('\\n');
    document.getElementById('killedlist').textContent = s.killed.join('\\n');
    document.getElementById('events').textContent = s.events.join('\\n');
  }, 100);
</script>
"""
