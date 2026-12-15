import contextlib
import json
from collections.abc import AsyncGenerator

from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse, StreamingResponse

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


@app.get("/events")
async def events() -> StreamingResponse:
    # SSE: the response never ends; each state is sent as a "data: ...\n\n" text event.
    async def stream() -> AsyncGenerator[str]:
        async for s in traffic_light.updates():
            yield f"data: {json.dumps(s)}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.websocket("/ws")
async def ws(sock: WebSocket) -> None:
    # WebSocket: the lamp task's "I am alive" messages. A closed tab is noticed at the next send.
    await sock.accept()
    async for msg in traffic_light.heartbeats():
        await sock.send_json(msg)


@app.get("/", response_class=HTMLResponse)
async def page() -> str:
    return PAGE


PAGE = """<!doctype html>
<title>Async traffic light</title>
<style>
  body { background: #111; color: #eee; font-family: sans-serif; text-align: center; }
  #panel { display: inline-flex; gap: 48px; padding: 40px; margin: 40px auto; background: #888; border-radius: 12px; }
  .box { width: 140px; height: 140px; border-radius: 50%; background: #fff; }  /* inactive = white */
  #RED { --c: #ff3030; }
  #GREEN { --c: #30ff30; }
  .box.on { background: var(--c); }
  button { font-size: 18px; padding: 8px 20px; }
  pre { font-size: 16px; }
</style>
<div id="panel"><div class="box" id="RED"></div><div class="box on" id="GREEN"></div></div>
<br>
<button onclick="fetch('/toggle', {method: 'POST'})">Toggle RED / GREEN</button>
<p>Current task: <b id="current"></b> since <b id="flipped"></b> <b id="lapsed"></b></p>
<p>Heartbeat (WebSocket): <b id="alive">waiting...</b></p>
<p>Last killed: <b id="killed"></b></p>
<p>Live tasks:</p>
<pre id="tasks"></pre>
<p>Killed task ids:</p>
<pre id="killedlist"></pre>
<p>State transition log (newest first):</p>
<pre id="events"></pre>
<script>
  // SSE: one open connection; the server pushes each new state. EventSource reconnects by itself.
  let since = 0;
  // Display-only clock in the browser: the server is not asked anything, so no polling and no extra pushes.
  setInterval(() => { document.getElementById('lapsed').textContent = Math.floor(Date.now() / 1000 - since) + 's'; }, 1000);
  // WebSocket: unlike EventSource it does not reconnect by itself; reload the page after a server restart.
  new WebSocket(`ws://${location.host}/ws`).onmessage = (e) => {
    const h = JSON.parse(e.data);
    document.getElementById('alive').textContent = `${h.alive} alive at ${new Date(h.at * 1000).toLocaleTimeString('en-GB')}`;
  };
  new EventSource('/events').onmessage = (e) => {
    const s = JSON.parse(e.data);
    for (const c of ['RED', 'GREEN']) document.getElementById(c).classList.toggle('on', s.color === c);
    document.getElementById('current').textContent = s.current || '-';
    since = s.flipped_at;
    document.getElementById('flipped').textContent = new Date(since * 1000).toLocaleTimeString('en-GB');
    document.getElementById('lapsed').style.color = s.color === 'RED' ? '#ff3030' : '#30ff30';
    document.getElementById('killed').textContent = s.killed.at(-1) || '-';
    document.getElementById('tasks').textContent = s.tasks.join('\\n');
    document.getElementById('killedlist').textContent = s.killed.join('\\n');
    document.getElementById('events').textContent = s.events.join('\\n');
  };
</script>
"""
