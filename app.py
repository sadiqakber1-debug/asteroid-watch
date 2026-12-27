import html
import math

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

# ---------------------------------------------------------------- settings
FLYBYS = "https://ssd-api.jpl.nasa.gov/cad.api?dist-max=10LD"
LOOKUP = "https://ssd-api.jpl.nasa.gov/sbdb.api"
HORIZONS = "https://ssd.jpl.nasa.gov/api/horizons.api"
COUNTER = "https://abacus.jasoncameron.dev/hit/asteroid-watch-sadiqakber1/visits"
PICTURES = "https://images-assets.nasa.gov/image/"
BENNU = "https://assets.science.nasa.gov/dynamicimage/assets/science/psd/solar/2023/09/b/bennu_dec10.jpg?w=1024&h=968&fit=clip"
MOON_KM = 384400  # one Moon-distance in km
AU_KM = 149597870.7  # the average distance from Earth to the Sun in km
LIGHT_KM_S = 299792.458

st.set_page_config(page_title="Asteroid Watch", page_icon="☄️", layout="wide")

STYLE = """
<style>
.stApp { color: #e6ebf7; background:
  radial-gradient(1.2px 1.2px at 24px 38px, #ffffffcc, transparent), radial-gradient(1px 1px at 128px 92px, #cfe0ffaa, transparent),
  radial-gradient(1.4px 1.4px at 214px 26px, #ffffff99, transparent), radial-gradient(1px 1px at 72px 176px, #ffffff88, transparent),
  radial-gradient(1.1px 1.1px at 276px 148px, #ffe9c988, transparent), radial-gradient(1px 1px at 182px 232px, #ffffff77, transparent),
  linear-gradient(180deg, #060912 0%, #0b1122 55%, #0d1229 100%);
  background-size: 310px 270px, 310px 270px, 310px 270px, 310px 270px, 310px 270px, 310px 270px, 100% 100%;
  background-attachment: fixed; }
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label { color: #e6ebf7; }
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p { color: #a9b5cf !important; opacity: 1; }
header[data-testid="stHeader"] { background: rgba(6, 9, 18, .88); }
.block-container { max-width: 1180px; padding-top: 5rem; }
iframe { border-radius: 14px; }
.tiles, .cards { display: grid; gap: 16px; }
.tiles { grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); margin: 4px 0 12px; }
.tile, .card { background: rgba(17, 26, 46, .82); border: 1px solid #26334f; border-radius: 14px; }
.tile { padding: 16px 18px; }
.tile small { display: block; color: #a9b5cf; font-size: 14px; }
.tile b { display: block; margin: 4px 0 2px; color: #fff; font: 600 28px/1.2 Saira, "Source Sans", sans-serif; }
.cards { grid-template-columns: repeat(auto-fill, minmax(min(236px, 100%), 1fr)); }
.cards.roomy { grid-template-columns: repeat(auto-fill, minmax(min(300px, 100%), 1fr)); }
.card { overflow: hidden; display: flex; flex-direction: column; }
.card img { width: 100%; height: 220px; object-fit: cover; background: #000; display: block; }
.card img.whole { object-fit: contain; }
.card .in { padding: 16px 18px 18px; display: flex; flex-direction: column; flex: 1; }
.card h3 { margin: 0; padding: 0; color: #fff; font: 600 21px/1.25 Saira, "Source Sans", sans-serif; }
.card .far { margin: 4px 0 8px; color: #ffbe6b; font-size: 17px; font-weight: 600; }
.card p { margin: 0 0 10px; color: #d0d8ea; font-size: 15px; line-height: 1.5; }
.card .facts { margin-top: auto; }
.card .fact { display: flex; justify-content: space-between; gap: 12px; padding: 3px 0; font-size: 14px; line-height: 1.4; color: #a9b5cf; }
.card .fact span + span { color: #e6ebf7; text-align: right; }
.card .foot { margin-top: 12px; color: #a9b5cf; font-size: 12.5px; }
.card a, .foot a { color: #8cc4ff; }
.card a.buy { margin-top: 14px; padding: 9px 14px; border-radius: 8px; background: #ffa733; color: #14100a; text-align: center;
  font-weight: 600; text-decoration: none; }
.card a.buy:hover { background: #ffc06b; }
.glow { height: 150px; display: grid; place-items: center; background: #05070f; }
.glow i { border-radius: 50%; display: block; }
.end { margin-top: 40px; padding: 20px 0 8px; border-top: 1px solid #26334f; color: #a9b5cf; font-size: 14px;
  display: flex; flex-wrap: wrap; gap: 8px 28px; justify-content: space-between; }
.end b { color: #ffbe6b; font-size: 16px; }
</style>
"""

# The moving banner: a drawing made by code, not a real asteroid
BANNER = """
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Saira:wght@500;700&display=swap">
<style>
  html, body { margin: 0; height: 100%; overflow: hidden; background: #05070f; }
  canvas { position: absolute; inset: 0; width: 100%; height: 100%; }
  div { position: absolute; left: 5%; top: 50%; transform: translateY(-50%); color: #fff;
        font-family: Saira, "Source Sans Pro", "Source Sans 3", system-ui, sans-serif; text-shadow: 0 1px 10px #000; }
  b { display: block; font-size: clamp(30px, 5.5vw, 56px); line-height: 1.1; }
  span { display: block; margin-top: 8px; max-width: 24em; font-size: clamp(14px, 1.8vw, 18px); color: #d5dcec; }
  @media (max-width: 600px) { div { top: 24px; transform: none; } }
</style>
<canvas id="sky"></canvas>
<div><b>Asteroid Watch</b><span>Near-Earth asteroids, planets, stars and nebulas, with live NASA data</span></div>
<script id="art" type="x-shader">
precision highp float;
uniform vec2 size; uniform float time;
float rnd(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float noise(vec3 p) {
  vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec2 e = vec2(0, 1);
  return mix(mix(mix(rnd(i), rnd(i + e.yxx), f.x), mix(rnd(i + e.xyx), rnd(i + e.yyx), f.x), f.y),
             mix(mix(rnd(i + e.xxy), rnd(i + e.yxy), f.x), mix(rnd(i + e.xyy), rnd(i + e.yyy), f.x), f.y), f.z);
}
mat2 turn(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float shape(vec3 p) { return length(p * vec3(.86, 1.08, 1.)) - .62 - .34 * noise(p * 1.7 + 4.); }
float surface(vec3 p) {
  float d = shape(p) - .07 * noise(p * 5.) - .03 * noise(p * 12.) - .012 * noise(p * 27.);
  vec3 n = normalize(p);
  for (int i = 0; i < 9; i++) {
    float k = float(i);
    vec3 c = normalize(vec3(rnd(vec3(k, 1, 5)), rnd(vec3(k, 7, 2)), rnd(vec3(k, 3, 9))) - .5);
    float r = .14 + .26 * rnd(vec3(k, 4, 4)), q = distance(n, c) / r;
    d += .22 * r * (1. - smoothstep(.0, .95, q)) - .06 * r * exp(-30. * (q - 1.) * (q - 1.));
  }
  return d;
}
void rock(inout vec3 col, vec2 uv, vec2 at, float r, float speed, float seed) {
  vec2 q = (uv - at) / r;
  if (dot(q, q) > 1.7) return;
  vec3 o = vec3(q, 1.4), light = normalize(vec3(-.75, .5, .5));
  mat2 A = turn(time * speed + seed), B = turn(.5 + seed + time * speed * .37);
  float t = 0., d; bool hit = false; vec3 p;
  for (int i = 0; i < 60; i++) {
    p = o - vec3(0, 0, t); p.xz *= A; p.xy *= B; d = surface(p);
    if (d < .004) { hit = true; break; }
    t += d * .6; if (t > 2.8) break;
  }
  if (!hit) return;
  vec2 e = vec2(.009, 0);
  vec3 n = normalize(vec3(surface(p + e.xyy), surface(p + e.yxy), surface(p + e.yyx)) - surface(p));
  vec3 l = light; l.xz *= A; l.xy *= B;
  vec3 rockCol = mix(vec3(.36, .32, .29), vec3(.66, .59, .51), noise(p * 7. + seed));
  col = rockCol * (max(dot(n, l), 0.) * 1.35 + .035) + vec3(.02, .03, .06);
}
void main() {
  vec2 uv = (gl_FragCoord.xy - .5 * size) / size.y; float w = size.x / size.y;
  float haze = noise(vec3(uv * 1.6 + time * .004, 2.)) * noise(vec3(uv * 3.7, 8.));
  vec3 col = vec3(.002, .003, .010) + haze * vec3(.035, .022, .085);
  for (int i = 0; i < 2; i++) {
    float k = float(i), g = 26. + 20. * k; vec2 s = uv * g + vec2(time * (.10 + .08 * k), k * 9.), c = floor(s);
    float a = rnd(vec3(c, k)); vec2 o = vec2(rnd(vec3(c, 3.)), rnd(vec3(c, 6.))) * .7 + .15;
    if (a > .86) col += smoothstep(.13, .0, distance(fract(s), o)) * (.45 + .4 * sin(time * 1.3 + a * 90.)) * vec3(.9, .95, 1.);
  }
  rock(col, uv, vec2(w * (.5 - fract(time * .012 + .3) * 1.1) + .1, .33), .055, .9, 2.);
  rock(col, uv, vec2(w * (.5 - fract(time * .019 + .75) * 1.1) + .1, -.36), .08, -.7, 5.);
  rock(col, uv, (w < 2. ? vec2(w * .2, -.15) : vec2(w * .27, 0.)) + vec2(.05 * sin(time * .16), .03 * sin(time * .23)), w < 2. ? .29 : .37, .32, 0.);
  gl_FragColor = vec4(pow(col, vec3(.4545)) * .97, 1.);
}
</script>
<script>
  const sky = document.getElementById("sky"), gl = sky.getContext("webgl");
  if (gl) {
    const add = (kind, code) => { const s = gl.createShader(kind); gl.shaderSource(s, code); gl.compileShader(s); gl.attachShader(prog, s); };
    const prog = gl.createProgram();
    add(gl.VERTEX_SHADER, "attribute vec2 p; void main() { gl_Position = vec4(p, 0, 1); }");
    add(gl.FRAGMENT_SHADER, document.getElementById("art").textContent);
    gl.linkProgram(prog); gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.bindAttribLocation(prog, 0, "p"); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const draw = (ms) => {
      const w = sky.clientWidth, h = sky.clientHeight;
      if (sky.width !== w || sky.height !== h) { sky.width = w; sky.height = h; gl.viewport(0, 0, w, h); }
      gl.uniform2f(gl.getUniformLocation(prog, "size"), w, h);
      gl.uniform1f(gl.getUniformLocation(prog, "time"), ms / 1000 + 20);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      if (!still) requestAnimationFrame(draw);
    };
    requestAnimationFrame(draw);
    if (still) addEventListener("resize", () => draw(0));
  }
</script>
"""


# ---------------------------------------------------------------- small helpers
def km_text(km):
    """Write a distance the way people say it."""
    if km >= 1e9:
        return f"{km / 1e9:.2f} billion km"
    if km >= 1e6:
        return f"{km / 1e6:.1f} million km"
    return f"{round(km, -3):,.0f} km"


def light_text(km):
    seconds = km / LIGHT_KM_S
    if seconds < 90:
        return f"{seconds:.1f} seconds"
    if seconds < 5400:
        return f"{seconds / 60:.0f} minutes"
    return f"{seconds / 3600:.1f} hours"


def trillion_text(years):
    km = years * 9.461  # trillion km in this many light-years
    return f"About {round(km, 1 - math.floor(math.log10(km))):,.0f} trillion"


def lahore_now():
    return pd.Timestamp.now(tz="Asia/Karachi").tz_localize(None)


def tiles(items):
    boxes = "".join(
        f"<div class='tile'><small>{html.escape(a)}</small><b>{html.escape(b)}</b><small>{html.escape(c)}</small></div>" for a, b, c in items
    )
    st.html(f"<div class='tiles'>{boxes}</div>")


def card(title, far, text, facts=(), picture="", alt="", whole=False, foot="", top=""):
    image = f"<img src='{html.escape(picture)}' alt='{html.escape(alt or title)}' loading='lazy' class='{'whole' if whole else ''}'>" if picture else top
    rows = "".join(f"<div class='fact'><span>{html.escape(k)}</span><span>{html.escape(v)}</span></div>" for k, v in facts)
    return (
        f"<div class='card'>{image}<div class='in'><h3>{html.escape(title)}</h3><div class='far'>{html.escape(far)}</div>"
        f"<p>{html.escape(text)}</p><div class='facts'>{rows}</div>{foot}</div></div>"
    )


def cards(items, roomy=False):
    st.html(f"<div class='cards {'roomy' if roomy else ''}'>{''.join(items)}</div>")


def credit(name, nasa_id):
    return f"<div class='foot'>Image: {html.escape(name)}. <a href='https://images.nasa.gov/details/{nasa_id}' target='_blank'>Source</a></div>"


# ---------------------------------------------------------------- asteroid data
# Ask NASA for the list of flybys, and keep the answer for 1 hour
@st.cache_data(ttl=3600, show_spinner="Asking NASA for the latest data...")
def get_flybys():
    answer = requests.get(FLYBYS, timeout=30)
    answer.raise_for_status()
    reply = answer.json()
    return pd.DataFrame(reply.get("data", []), columns=reply.get("fields")), lahore_now()


def make_table(raw):
    raw = raw.copy()
    for col in ["dist", "dist_min", "dist_max", "v_rel", "h"]:
        raw[col] = pd.to_numeric(raw[col])
    raw = raw.dropna(subset=["h"])  # no brightness means no size estimate
    moons = AU_KM / MOON_KM
    table = pd.DataFrame()
    table["Asteroid"] = raw["des"]
    table["Lahore time"] = pd.to_datetime(raw["cd"], format="%Y-%b-%d %H:%M") + pd.Timedelta(hours=5)
    table["Distance km"] = (raw["dist"] * AU_KM).round(-3).astype("int64")
    table["Moon-distances"] = (raw["dist"] * moons).round(1)
    table["Nearest"] = (raw["dist_min"] * moons).round(1)
    table["Farthest"] = (raw["dist_max"] * moons).round(1)
    table["Speed km/s"] = raw["v_rel"].round(1)
    table["Size m"] = (3552000 * 10 ** (-raw["h"] / 5)).round(0).astype(int)
    table["Sure?"] = ((raw["dist_max"] - raw["dist_min"]) * moons < 1).map({True: "Yes", False: "Not yet"})
    return table.reset_index(drop=True)


def load_table(quiet=False):
    """The flyby table, or None with a message on the page."""
    try:
        raw, fetched = get_flybys()
    except requests.RequestException:
        if not quiet:
            st.error("NASA's service did not answer. Please try again in a few minutes.")
        return None, None
    if raw.empty:
        if not quiet:
            st.info("NASA lists no flybys this close in the next 60 days.")
        return None, None
    return make_table(raw), fetched


# Look up any asteroid by name or number, and keep the answer for a day
@st.cache_data(ttl=86400, show_spinner="Looking it up at NASA...")
def look_up(name):
    answer = requests.get(LOOKUP, params={"sstr": name, "phys-par": "1"}, timeout=30)
    answer.raise_for_status()
    reply = answer.json()
    if "list" in reply:
        return {"many": [item.get("name") or item.get("pdes") for item in reply["list"][:8]]}
    if "object" not in reply:
        return None
    body = {part["name"]: part.get("value") for part in reply.get("phys_par", [])}
    period = [part["value"] for part in reply.get("orbit", {}).get("elements", []) if part["name"] == "per"]
    thing = reply["object"]
    return {
        "name": thing["fullname"].strip().removeprefix("(").rstrip(")") if thing["fullname"].strip().startswith("(") else thing["fullname"].strip(), "code": thing["des"], "near": thing.get("neo"), "hazard": thing.get("pha"),
        "family": (thing.get("orbit_class") or {}).get("name", "Unknown"),
        "km": body.get("diameter"), "h": body.get("H"), "spin": body.get("rot_per"), "year": period[0] if period else None,
    }


# Ask NASA's Horizons service where something is, as seen from the centre of Earth.
# The answer is kept for 6 hours. x, y, z come back in Moon-distances.
@st.cache_data(ttl=21600, show_spinner="Asking NASA for the 3D path...")
def get_path(target, start, stop, steps):
    question = {
        "format": "json", "COMMAND": f"'{target}'", "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'",
        "EPHEM_TYPE": "'VECTORS'", "CENTER": "'500@399'", "START_TIME": f"'{start}'", "STOP_TIME": f"'{stop}'",
        "STEP_SIZE": f"'{steps}'", "VEC_TABLE": "'1'", "OUT_UNITS": "'KM-S'", "CSV_FORMAT": "'YES'",
    }
    answer = requests.get(HORIZONS, params=question, timeout=30)
    answer.raise_for_status()
    text = answer.json().get("result", "")
    if "$$SOE" not in text:
        raise ValueError("NASA has no path for this asteroid")
    lines = text.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    rows = [[float(value) for value in (line.split(",")[0], *line.split(",")[2:5])] for line in lines]
    data = np.array(rows)
    return data[:, 0], data[:, 1:] / MOON_KM


def line3d(points, **style):
    return go.Scatter3d(x=points[:, 0], y=points[:, 1], z=points[:, 2], **style)


# Build the 3D picture: Earth, the Moon's orbit and one asteroid's path
def make_orbit(flyby):
    name, when = flyby["Asteroid"], flyby["Lahore time"] - pd.Timedelta(hours=5)
    distance = flyby["Moon-distances"]
    days = max(5, 1.2 * distance) * MOON_KM / flyby["Speed km/s"] / 86400
    days = min(max(days, 1.5), 6)
    write = lambda moment: moment.strftime("%Y-%b-%d %H:%M")
    target = f"{name};" if name.isdigit() else f"DES={name};"
    steps = 60
    times, rock = get_path(target, write(when - pd.Timedelta(days=days)), write(when + pd.Timedelta(days=days)), steps)
    moon_times, orbit = get_path("301", write(when - pd.Timedelta(days=14)), write(when + pd.Timedelta(days=14)), 168)
    moon = np.column_stack([np.interp(times, moon_times, orbit[:, k]) for k in range(3)])
    middle = steps // 2  # the moment of closest approach
    one_orbit = orbit[:165]  # about 27.3 days, once around

    reach = 1.25 * max(distance, 1.3)
    chart = go.Figure()

    # Faint rings, flat in the plane of Earth's path around the Sun
    angle = np.linspace(0, 2 * np.pi, 120)
    gap = 1 if reach < 4 else 2
    for ring in np.arange(gap, reach, gap):
        flat = np.column_stack([ring * np.cos(angle), ring * np.sin(angle), 0 * angle])
        chart.add_trace(line3d(flat, mode="lines", line=dict(color="#26314f", width=2), hoverinfo="skip", showlegend=False))

    chart.add_trace(line3d(one_orbit, mode="lines", line=dict(color="#aeb8cc", width=4), name="Moon's orbit", hoverinfo="name"))
    chart.add_trace(line3d(rock, mode="lines", line=dict(color="#ffa733", width=5), name=f"Path of {name}", hoverinfo="name"))
    chart.add_trace(line3d(
        np.vstack([[0, 0, 0], rock[middle]]), mode="lines", line=dict(color="#7fd1ff", width=4, dash="dash"),
        name=f"Closest: {km_text(flyby['Distance km'])}", hoverinfo="name",
    ))

    # Earth as a ball, drawn much bigger than its true size so it can be seen
    ball = min(reach * 0.045, 0.3)
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 30), np.linspace(0, np.pi, 16))
    chart.add_trace(go.Surface(
        x=ball * np.cos(u) * np.sin(v), y=ball * np.sin(u) * np.sin(v), z=ball * np.cos(v),
        surfacecolor=np.sin(v), colorscale=[[0, "#dff1ff"], [0.35, "#3b8fe0"], [1, "#1f63c4"]], showscale=False,
        hoverinfo="skip", lighting=dict(ambient=0.6, diffuse=0.7),
    ))
    chart.add_trace(line3d(np.array([[0, 0, -ball]]), mode="text", text=["Earth"], textposition="bottom center", textfont=dict(color="#9fd0ff", size=14),
                           hoverinfo="skip", showlegend=False))

    # The two things that move
    def movers(i):
        return [
            line3d(moon[i:i + 1], mode="markers+text", marker=dict(size=7, color="#e6e9f0"), text=["Moon"],
                   textposition="top center", textfont=dict(color="#e6e9f0", size=13), hoverinfo="skip", showlegend=False),
            line3d(rock[i:i + 1], mode="markers+text", marker=dict(size=8, color="#ffa733"), text=[name],
                   textposition="top center", textfont=dict(color="#ffc470", size=14), hoverinfo="skip", showlegend=False),
        ]

    for trace in movers(middle):
        chart.add_trace(trace)
    last = len(chart.data)
    labels = [(when + pd.Timedelta(days=days * (i / middle - 1), hours=5)).strftime("%d %b, %I:%M %p") for i in range(len(rock))]
    chart.frames = [go.Frame(name=str(i), data=movers(i), traces=[last - 2, last - 1]) for i in range(len(rock))]

    play = dict(frame=dict(duration=90, redraw=True), transition=dict(duration=0), fromcurrent=False, mode="immediate")
    stop = dict(frame=dict(duration=0, redraw=False), mode="immediate")
    jump = dict(frame=dict(duration=0, redraw=True), mode="immediate")
    hidden = dict(visible=False, range=[-reach, reach])
    chart.update_layout(
        height=600, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="#05070f", font=dict(color="#d5dcec"),
        legend=dict(x=0.02, y=0.98, bgcolor="rgba(5,7,15,0.6)", font=dict(color="#d5dcec", size=13)),
        scene=dict(
            xaxis=hidden, yaxis=hidden, zaxis=hidden, aspectmode="cube", bgcolor="#05070f",
            camera=dict(eye=dict(x=0.95, y=-0.95, z=0.62), center=dict(x=0, y=0, z=-0.05)),
        ),
        updatemenus=[dict(
            type="buttons", direction="left", x=0.02, y=0.03, xanchor="left", yanchor="bottom", pad=dict(b=80),
            bgcolor="#1c2742", bordercolor="#4a5a85", font=dict(color="#ffffff"), showactive=False,
            buttons=[dict(label="▶ Play", method="animate", args=[None, play]),
                     dict(label="❚❚ Pause", method="animate", args=[[None], stop])],
        )],
        sliders=[dict(
            active=middle, x=0.03, len=0.94, y=0.03, yanchor="bottom", pad=dict(t=0, b=0), ticklen=0, minorticklen=0,
            font=dict(color="rgba(0,0,0,0)"), bgcolor="#33415f", bordercolor="#33415f",
            currentvalue=dict(prefix="Lahore time: ", font=dict(color="#ffffff", size=14), xanchor="right"),
            steps=[dict(label=labels[i], method="animate", args=[[str(i)], jump]) for i in range(len(rock))],
        )],
    )
    return chart


def orbit_view(flyby):
    choice = flyby["Asteroid"]
    try:
        chart = make_orbit(flyby)
    except (requests.RequestException, ValueError):
        st.warning("NASA's 3D service did not answer for this asteroid. Try another one, or come back in a few minutes.")
        return
    st.plotly_chart(chart, theme=None, key=f"orbit {choice}")
    note = (
        "Press Play to watch the flyby. Drag to turn the view, and scroll or pinch to zoom. "
        "The paths and distances are to scale, from NASA/JPL Horizons. Earth, the Moon and the asteroid are drawn far too big, "
        "or you could not see them. "
    )
    if flyby["Sure?"] == "Not yet":
        note += (
            f"The path of {choice} is only the best estimate: it could pass anywhere from "
            f"{flyby['Nearest']} to {flyby['Farthest']} Moon-distances away."
        )
    st.caption(note)


# ---------------------------------------------------------------- facts about planets, stars, nebulas and telescopes
# name, picture, credit, km across, day, year, average million km from the Sun, words
PLANETS = [
    ("Mercury", "GSFC_20171208_Archive_e001544~small.jpg", "NASA/Johns Hopkins APL/Carnegie Institution", 4879, "59 Earth days", "88 days", 57.9,
     "The smallest planet and the closest to the Sun. The colours in this picture are exaggerated to show different rocks."),
    ("Venus", "PIA00104~medium.jpg", "NASA/JPL", 12104, "243 Earth days", "225 days", 108.2,
     "The hottest planet, wrapped in thick cloud. This is a radar map of the ground under the clouds, with colour added."),
    ("Earth", "PIA18033~medium.jpg", "NASA", 12756, "24 hours", "365 days", 149.6,
     "Our home, and the only place known to have life."),
    ("Mars", "PIA00407~medium.jpg", "NASA/JPL/USGS", 6792, "24.6 hours", "687 days", 227.9,
     "The red planet, a cold desert with the tallest volcano known, Olympus Mons."),
    ("Jupiter", "PIA22946~medium.jpg", "NASA/JPL-Caltech/SwRI/MSSS", 142984, "9.9 hours", "11.9 years", 778.5,
     "The largest planet. Its Great Red Spot is a storm wider than Earth."),
    ("Saturn", "PIA11141~medium.jpg", "NASA/JPL/Space Science Institute", 120536, "10.7 hours", "29.4 years", 1432,
     "Famous for its rings, which are mostly ice. A small telescope is enough to see them."),
    ("Uranus", "PIA18182~medium.jpg", "NASA/JPL-Caltech", 51118, "17.2 hours", "84 years", 2867,
     "An ice giant that lies on its side as it goes around the Sun."),
    ("Neptune", "PIA01492~medium.jpg", "NASA/JPL", 49528, "16.1 hours", "165 years", 4515,
     "The farthest planet, with the fastest winds. This older picture looks bluer than the planet really is."),
]
# The shape of each planet's orbit (JPL's approximate elements for 1800 to 2050): value in the year 2000, then change per century
ORBITS = {
    "Mercury": ((0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593), (0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081)),
    "Venus": ((0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255), (0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418)),
    "Earth": ((1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0.0), (0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0.0)),
    "Mars": ((1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891), (0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343)),
    "Jupiter": ((5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909), (-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106)),
    "Saturn": ((9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448), (-0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794)),
    "Uranus": ((19.18916464, 0.04725744, 0.77263783, 313.23810451, 170.95427630, 74.01692503), (-0.00196176, -0.00004397, -0.00242939, 428.48202785, 0.40805281, 0.04240589)),
    "Neptune": ((30.06992276, 0.00859048, 1.77004347, -55.12002969, 44.96476227, 131.78422574), (0.00026291, 0.00005105, 0.00035372, 218.45945325, -0.32241464, -0.00508664)),
}


def planet_place(name, day):
    """Where a planet is around the Sun, in AU. `day` is a Julian date."""
    start, change = ORBITS[name]
    century = (day - 2451545.0) / 36525
    a, e, tilt, mean, near, node = (s + c * century for s, c in zip(start, change))
    tilt, near, node, mean = (math.radians(x) for x in (tilt, near, node, mean))
    m = (mean - near + math.pi) % (2 * math.pi) - math.pi
    big_e = m
    for _ in range(12):
        big_e -= (big_e - e * math.sin(big_e) - m) / (1 - e * math.cos(big_e))
    x, y = a * (math.cos(big_e) - e), a * math.sqrt(1 - e * e) * math.sin(big_e)
    w = near - node
    cw, sw, cn, sn, ct, stilt = math.cos(w), math.sin(w), math.cos(node), math.sin(node), math.cos(tilt), math.sin(tilt)
    return np.array([
        (cw * cn - sw * sn * ct) * x + (-sw * cn - cw * sn * ct) * y,
        (cw * sn + sw * cn * ct) * x + (-sw * sn + cw * cn * ct) * y,
        sw * stilt * x + cw * stilt * y,
    ])


def planet_distance_km(name, day=None):
    day = day or pd.Timestamp.now(tz="UTC").to_julian_date()
    return float(np.linalg.norm(planet_place(name, day) - planet_place("Earth", day))) * AU_KM


# name, distance words, light-years (or None), constellation, brightness, colour, dot size, words, seen from Lahore
STARS = [
    ("The Sun", "149.6 million km", None, "Our own star", "-26.7", "#fff1c9", 92, "The star we orbit. Its light takes about 8.3 minutes to reach us.", "Every day. Never look at it directly"),
    ("Proxima Centauri", "4.25 light-years", 4.25, "Centaurus", "11.1", "#ff8a5c", 26, "The nearest star to the Sun, a small red dwarf with at least one planet.", "No, too far south"),
    ("Sirius", "8.6 light-years", 8.6, "Canis Major", "-1.5", "#cfe0ff", 58, "The brightest star in the night sky.", "Yes, winter and spring"),
    ("Vega", "25 light-years", 25, "Lyra", "0.0", "#d8e5ff", 54, "A fast-spinning blue-white star, high overhead in summer.", "Yes, summer and autumn"),
    ("Arcturus", "37 light-years", 37, "Bootes", "-0.1", "#ffc78a", 66, "An orange giant about 25 times wider than the Sun.", "Yes, spring and summer"),
    ("Aldebaran", "About 65 light-years", 65, "Taurus", "0.9", "#ffb27a", 66, "The orange eye of Taurus the bull.", "Yes, winter"),
    ("Polaris", "About 430 light-years", 430, "Ursa Minor", "2.0", "#fff6e0", 56, "The North Star. It stays almost still while the sky turns around it.", "Yes, all year"),
    ("Betelgeuse", "About 550 light-years", 550, "Orion", "0.5, varies", "#ff8f5a", 88, "A red supergiant that will one day explode. Its distance is still uncertain.", "Yes, winter"),
    ("Antares", "About 550 light-years", 550, "Scorpius", "1.0", "#ff7a4d", 86, "The red heart of the scorpion, hundreds of times wider than the Sun.", "Yes, summer"),
    ("Rigel", "About 860 light-years", 860, "Orion", "0.1", "#bcd3ff", 76, "A blue supergiant marking Orion's foot.", "Yes, winter"),
    ("Deneb", "Roughly 1,500 to 2,600 light-years", None, "Cygnus", "1.3", "#e3ebff", 78, "One of the farthest stars you can see without a telescope.", "Yes, summer and autumn"),
]
NEBULAS = [
    ("Orion Nebula (M42)", "About 1,350 light-years", 1350, "Orion", "PIA01322~medium.jpg", "NASA/JPL-Caltech/STScI", "A cloud where new stars are being born. You can see it as a faint smudge without a telescope.", "Binoculars"),
    ("Horsehead Nebula", "About 1,300 light-years", 1300, "Orion", "PIA16008~medium.jpg", "NASA/ESA/STScI", "A dark pillar of dust shaped like a horse's head, seen here in infrared light.", "Large telescope and camera"),
    ("Helix Nebula (NGC 7293)", "About 650 light-years", 650, "Aquarius", "PIA18164~medium.jpg", "NASA/STScI", "Gas thrown off by a dying star like the Sun.", "Small telescope, dark sky"),
    ("Ring Nebula (M57)", "About 2,500 light-years", 2500, "Lyra", "GSFC_20171208_Archive_e001465~small.jpg", "NASA/Hubble Heritage Team", "A glowing shell around a dying star, like a small smoke ring.", "Small telescope"),
    ("Crab Nebula (M1)", "About 6,500 light-years", 6500, "Taurus", "PIA03606~medium.jpg", "NASA/ESA/JPL/Arizona State Univ.", "The remains of a star that people saw explode in the year 1054.", "Small telescope, dark sky"),
    ("Eagle Nebula (M16)", "About 6,500 light-years", 6500, "Serpens", "GSFC_20171208_Archive_e000842~medium.jpg", "NASA, ESA, and the Hubble Heritage Team (STScI/AURA)", "Home of the Pillars of Creation, seen here in infrared light.", "Small telescope, dark sky"),
    ("Carina Nebula", "About 7,600 light-years", 7600, "Carina", "carina_nebula~medium.jpg", "NASA, ESA, CSA, STScI", "The Cosmic Cliffs, the edge of a star-forming region, seen by the Webb telescope.", "Best from farther south"),
]
CEL, SKY = "https://www.celestron.com/products/", "https://www.skywatcherusa.com/products/"
# name, level, price, opening, type, good for, words, link, shop
TELESCOPES = [
    ("Celestron SkyMaster 15x70", "First step", "About PKR 36,500", "70 mm", "Binoculars", "Moon, star fields", "Big binoculars are an easy way to start. Use a tripod, because they are heavy.", CEL + "skymaster-15x70mm-porro-binoculars", "Celestron"),
    ("Celestron Travel Scope 70", "First step", "About PKR 33,700", "70 mm", "Lens", "Moon, bright planets", "Small, light and easy to carry. The tripod is basic.", CEL + "travel-scope-70-portable-telescope", "Celestron"),
    ("Celestron AstroMaster 70AZ", "First step", "About PKR 56,200", "70 mm", "Lens", "Moon, Saturn's rings", "A simple point-and-look telescope with a sturdier tripod.", CEL + "astromaster-70az-telescope", "Celestron"),
    ("Sky-Watcher Heritage 150", "Best value", "About PKR 86,800", "150 mm", "Mirror, tabletop", "Planets, nebulas", "A lot of telescope for the money. It was sold out at the maker when checked, so try other shops too.", SKY + "heritage-150-tabletop-dobsonian", "Sky-Watcher"),
    ("Celestron StarSense Explorer DX 130AZ", "Beginner", "About PKR 140,400", "130 mm", "Mirror", "Planets, nebulas", "Your phone shows you where to point it, which helps on the first night.", CEL + "starsense-explorer-dx-130az", "Celestron"),
    ("Celestron NexStar 4SE", "Finds objects itself", "About PKR 182,200", "102 mm", "Mirror and lens", "Moon, planets", "Motorised. Choose an object and it turns to it.", CEL + "nexstar-4se-computerized-telescope", "Celestron"),
    ("ZWO Seestar S30 Pro", "Camera telescope", "From about US$664", "30 mm", "Smart camera", "Nebula photos", "Takes pictures and sends them to your phone. There is no eyepiece. Order the overseas version, not the China one.", "https://www.zwoastro.com/product/seestar-s30-pro/", "ZWO"),
    ("Sky-Watcher Flextube 200P", "Serious", "About PKR 207,500", "203 mm", "Mirror, floor base", "Galaxies, nebulas", "Shows far more faint objects. Big and heavy, but it collapses for storage.", SKY + "sky-watcher-flextube-200p", "Sky-Watcher"),
    ("Celestron NexStar 8SE", "Serious", "About PKR 420,900", "203 mm", "Mirror and lens", "Planets, deep sky", "A large motorised telescope that many keep for years.", CEL + "nexstar-8se-computerized-telescope", "Celestron"),
]
FAMOUS = {
    "Apophis": "99942", "Bennu": "101955", "Ryugu": "162173", "Itokawa": "25143", "Eros": "433", "Didymos": "65803", "2024 YR4": "2024 YR4",
    "Ceres (dwarf planet)": "1", "Vesta": "4", "Pallas": "2", "Hygiea": "10", "Psyche": "16", "Ida": "243",
}


# ---------------------------------------------------------------- the pages
@st.fragment(run_every="5m")
def headline():
    table, _ = load_table()
    if table is None:
        return
    now = lahore_now()
    coming = table[table["Lahore time"] >= now].sort_values("Lahore time")
    closest, biggest = table.loc[table["Distance km"].idxmin()], table.loc[table["Size m"].idxmax()]
    boxes = []
    if not coming.empty:
        nxt = coming.iloc[0]
        boxes.append(("Next to pass", nxt["Asteroid"], f"{nxt['Lahore time']:%d %b, %I:%M %p} Lahore, {km_text(nxt['Distance km'])}"))
    boxes += [
        ("Closest pass", closest["Asteroid"], f"{km_text(closest['Distance km'])}, {closest['Moon-distances']} Moon-distances"),
        ("Biggest", biggest["Asteroid"], f"About {biggest['Size m']} m wide"),
        ("Passing in 60 days", str(len(table)), "Within 10 Moon-distances (3.8 million km)"),
    ]
    tiles(boxes)
    st.caption(f"Last refreshed {now:%I:%M %p} Lahore time. Refreshes every 5 minutes while open.")


@st.fragment
def home_orbit():
    table, _ = load_table(quiet=True)
    if table is None:
        return
    names = list(table["Asteroid"])
    first = min(int((table["Lahore time"] < lahore_now()).sum()), len(names) - 1)
    choice = st.selectbox("Choose an asteroid", names, index=first)
    orbit_view(table[table["Asteroid"] == choice].iloc[0])


def home():
    st.iframe(BANNER, height=330)
    headline()
    st.subheader("Watch it pass Earth in 3D")
    home_orbit()
    st.subheader("Explore")
    links = [
        (ASTEROIDS_PAGE, "Asteroids", BENNU, "Look up any asteroid and see how far away it is now."),
        (PLANETS_PAGE, "Planets", PICTURES + "PIA11141/PIA11141~medium.jpg", "All eight, with today's distance from Earth."),
        (STARS_PAGE, "Stars", PICTURES + "PIA03149/PIA03149~medium.jpg", "From the Sun to the farthest you can see."),
        (NEBULAS_PAGE, "Nebulas", PICTURES + "carina_nebula/carina_nebula~medium.jpg", "Clouds where stars are born and die."),
    ]
    for column, (page, title, picture, words) in zip(st.columns(4), links):
        with column:
            cards([card(title, "", words, picture=picture)])
            st.page_link(page, label=f"Open {title}", icon=":material/arrow_forward:")


def asteroid_details(choice, table):
    flyby = None
    if table is not None and choice in set(table["Asteroid"]):
        flyby = table[table["Asteroid"] == choice].iloc[0]
    try:
        info = look_up(FAMOUS.get(choice, choice))
    except requests.RequestException:
        st.warning("NASA's lookup service did not answer. Please try again in a few minutes.")
        info = {}
    if info is None:
        st.warning(f"NASA has no asteroid called \"{choice}\". Check the spelling, or try its number or year name, such as 433 or 2024 YR4.")
        return
    if info.get("many"):
        st.info("Several objects match. Type one of these exactly: " + ", ".join(str(x) for x in info["many"]))
        return
    if info:
        code = info["code"]
        try:
            target = f"{code};" if code.isdigit() else f"DES={code};"
            start = pd.Timestamp.now(tz="UTC").floor("h")
            _, place = get_path(target, start.strftime("%Y-%b-%d %H:%M"), (start + pd.Timedelta(hours=1)).strftime("%Y-%b-%d %H:%M"), 1)
            now_km = float(np.linalg.norm(place[0])) * MOON_KM
            far, far_note = km_text(now_km), f"Light takes {light_text(now_km)} to get there"
        except (requests.RequestException, ValueError):
            far, far_note = "Not available", "NASA's position service did not answer"
        if info["km"]:
            size = float(info["km"])
            wide, wide_note = (f"{size:,.0f} km" if size >= 10 else f"{size:.1f} km" if size >= 1 else f"{size * 1000:,.0f} m"), "Measured"
        elif info["h"]:
            meters = 3552000 * 10 ** (-float(info["h"]) / 5)
            wide, wide_note = (f"About {meters / 1000:.1f} km" if meters >= 1000 else f"About {meters:.0f} m"), "Estimated from brightness"
        else:
            wide, wide_note = "Unknown", ""
        days = float(info["year"]) if info["year"] else None
        year = "Unknown" if not days else f"{days / 365.25:.1f} years"
        spin = f"Spins once in {float(info['spin']):.1f} hours" if info["spin"] else "Spin not measured"
        st.subheader(info["name"])
        tiles([
            ("Distance from Earth now", far, far_note),
            ("Width", wide, wide_note),
            ("One trip around the Sun", year, spin),
            ("Group", info["family"], "Near-Earth object" if info["near"] else "Not a near-Earth object"),
        ])
        if info["hazard"]:
            st.caption("NASA classes this as potentially hazardous. That describes its size and orbit. It does not mean it is about to hit Earth.")
    if flyby is not None:
        st.markdown(
            f"**Closest pass:** {flyby['Lahore time']:%d %B %Y, %I:%M %p} Lahore time, at about **{km_text(flyby['Distance km'])}** "
            f"({flyby['Moon-distances']} Moon-distances), moving at {flyby['Speed km/s']} km per second."
        )
        orbit_view(flyby)


@st.fragment
def asteroid_finder():
    table, _ = load_table(quiet=True)
    names = [] if table is None else list(table["Asteroid"])
    choice = st.selectbox(
        "Choose an asteroid, or type any name or number", names + list(FAMOUS), index=len(names), accept_new_options=True,
        help="The list has the asteroids passing soon, then famous ones. Type another name and press Enter to look it up at NASA.",
    )
    if choice:
        asteroid_details(str(choice).strip()[:40], table)


@st.fragment(run_every="5m")
def flyby_list():
    table, fetched = load_table()
    if table is None:
        return
    chart = px.scatter(
        table, x="Lahore time", y="Moon-distances", size="Size m", color="Sure?", size_max=45,
        color_discrete_map={"Yes": "#5b9dff", "Not yet": "#ffa733"}, hover_name="Asteroid",
        hover_data={"Distance km": ":,", "Nearest": True, "Farthest": True, "Speed km/s": True},
    )
    chart.update_yaxes(range=[0, 11])
    chart.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    chart.add_hline(y=1, line_dash="dash", line_color="#e6ebf7", annotation_text="Moon's distance")
    st.plotly_chart(chart)
    st.dataframe(table, hide_index=True, column_config={
        "Lahore time": st.column_config.DatetimeColumn(format="D MMM YYYY, h:mm a"),
        "Distance km": st.column_config.NumberColumn("Distance (km)", format="localized"),
        "Speed km/s": st.column_config.NumberColumn("Speed (km/s)", format="%.1f"),
        "Size m": st.column_config.NumberColumn("Width (m)"),
        "Nearest": st.column_config.NumberColumn("Nearest (Moons)", format="%.1f"),
        "Farthest": st.column_config.NumberColumn("Farthest (Moons)", format="%.1f"),
    })
    st.caption(
        f"Data: NASA/JPL, fetched {fetched:%d %b %Y, %I:%M %p} Lahore time. Distances are predictions, rounded to the nearest 1,000 km. "
        "Widths are rough estimates from brightness. 'Sure?' is this site's own rule: 'Yes' means the nearest and farthest estimates "
        "are under 1 Moon-distance apart."
    )


def asteroids():
    st.title("Asteroids")
    st.write("Pick one from the list, or type the name of any asteroid NASA knows.")
    asteroid_finder()
    st.subheader("Passing Earth in the next 60 days")
    flyby_list()
    left, right = st.columns([1, 1.2], vertical_alignment="center")
    left.image(BENNU)
    with right:
        st.subheader("What a real asteroid looks like")
        st.write("This is Bennu, about 490 m wide, photographed by NASA's OSIRIS-REx spacecraft from 24 km away in December 2018.")
        st.caption("Image: NASA/Goddard/University of Arizona.")


def planets():
    st.title("Planets")
    st.write("Distances from Earth change every day, because everything is moving. These are worked out for right now.")
    items = []
    for name, picture, who, wide, day, year, sun, words in PLANETS:
        code = picture.split("~")[0]
        away = None if name == "Earth" else planet_distance_km(name)
        facts = [("From the Sun", km_text(sun * 1e6)), ("Width", f"{wide:,} km"), ("Spins once in", day), ("Year", year)]
        if away:
            facts.insert(0, ("Light takes", light_text(away)))
        items.append(card(name, f"{km_text(away)} away now" if away else "You are here", words, facts,
                          PICTURES + code + "/" + picture, whole=name != "Saturn", foot=credit(who, code)))
    cards(items)
    st.caption("Distances are calculated from JPL's approximate planet orbits. 'From the Sun' is the average.")


def stars():
    st.title("Stars")
    st.write("One light-year is about 9.46 trillion km, the distance light travels in a year.")
    items = []
    for name, far, years, where, bright, colour, size, words, seen in STARS:
        dot = f"<div class='glow'><i style='width:{size}px;height:{size}px;background:{colour};box-shadow:0 0 {size // 2}px {colour}'></i></div>"
        facts = [("Constellation" if name != "The Sun" else "What it is", where), ("Brightness", bright), ("From Lahore", seen)]
        if years:
            facts.insert(0, ("In km", trillion_text(years)))
        items.append(card(name, far, words, facts, top=dot))
    cards(items)
    st.caption("The dots are drawings. They show each star's rough colour, and are not to scale. Brightness is the star's magnitude: a lower number means brighter.")


def nebulas():
    st.title("Nebulas")
    st.write("Giant clouds of gas and dust. Some are where stars are born, and others are what stars leave behind.")
    cards([
        card(name, far, words, [("In km", trillion_text(years)), ("Constellation", where), ("To see it", need)],
             PICTURES + picture.split("~")[0] + "/" + picture, foot=credit(who, picture.split("~")[0]))
        for name, far, years, where, picture, who, words, need in NEBULAS
    ])
    st.caption("Distances are approximate. Through a telescope most nebulas look like pale grey smudges. The colours come from long camera exposures.")


def telescopes():
    st.title("Telescopes")
    st.write("Widely sold models, from first binoculars to serious telescopes. Each button opens the maker's own shop.")
    st.warning("Never look at the Sun through a telescope or binoculars without a proper solar filter. It can blind you instantly.")
    cards([
        card(name, price, words, [("Level", level), ("Opening", opening), ("Type", kind), ("Good for", good)],
             foot=f"<a class='buy' href='{link}' target='_blank' rel='noopener'>View at {shop}</a>")
        for name, level, price, opening, kind, good, words, link, shop in TELESCOPES
    ], roomy=True)
    st.caption("Prices were shown on the makers' websites on 27 December 2026, before shipping and import duty, and they change often. "
               "This site earns nothing from these links.")
    st.subheader("Buying in Pakistan")
    st.markdown(
        "The makers' shops may not deliver to Pakistan, so check before you order. "
        "[Tejar.pk](https://www.tejar.pk/sports-outdoor/binoculars-scopes/telescopes) is a Pakistani online shop that lists Celestron telescopes. "
        "This is not a recommendation. Compare prices, and ask about the warranty and returns first."
    )
    st.subheader("What matters most")
    st.markdown(
        "- **Opening:** the wider it is, the more you see. It matters more than magnification.\n"
        "- **Stand:** a shaky tripod spoils any telescope.\n"
        "- **Asteroids:** most of the ones passing Earth on this site are too faint for these telescopes. The Moon and planets are the best first targets."
    )


def about():
    st.title("About")
    st.write(
        "Asteroid Watch shows which asteroids are passing near Earth, how far away they are, and how sure scientists are about it. "
        "It is an independent project, and is not run or endorsed by NASA."
    )
    st.subheader("Where the information comes from")
    st.markdown(
        "- **Flybys:** NASA/JPL [Close Approach Data](https://cneos.jpl.nasa.gov/ca/), checked every hour\n"
        "- **Asteroid details:** NASA/JPL [Small-Body Database](https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html)\n"
        "- **3D paths and current distances:** NASA/JPL [Horizons](https://ssd.jpl.nasa.gov/horizons/)\n"
        "- **Pictures:** the [NASA Image Library](https://images.nasa.gov), credited under each one\n"
        "- **Stars and nebulas:** rounded, commonly published values"
    )
    st.subheader("How to read it")
    st.markdown(
        "- **Predictions, not sightings:** positions are calculated from known orbits.\n"
        "- **Moon-distance:** the average distance to the Moon, 384,400 km.\n"
        "- **Sizes are estimates:** most small asteroids have never been measured, so their width is worked out from their brightness.\n"
        "- **For real warnings:** use NASA's [planetary defence pages](https://science.nasa.gov/planetary-defense/), not this site."
    )


# ---------------------------------------------------------------- the visit counter and the bottom of every page
def count_visit():
    """Add one visit, once per browser session."""
    if "visits" not in st.session_state:
        try:
            st.session_state.visits = int(requests.get(COUNTER, timeout=5).json()["value"])
        except (requests.RequestException, ValueError, KeyError, TypeError):
            st.session_state.visits = None
    return st.session_state.visits


def bottom():
    visits = count_visit()
    shown = f"Visits: <b>{visits:,}</b>" if visits else "Visit counter is resting"
    st.html(f"<div class='end'><span>Asteroid Watch. Data and pictures from NASA. Not affiliated with NASA.</span><span>{shown}</span></div>")


HOME_PAGE = st.Page(home, title="Home", default=True)
ASTEROIDS_PAGE = st.Page(asteroids, title="Asteroids")
PLANETS_PAGE = st.Page(planets, title="Planets")
STARS_PAGE = st.Page(stars, title="Stars")
NEBULAS_PAGE = st.Page(nebulas, title="Nebulas")
TELESCOPES_PAGE = st.Page(telescopes, title="Telescopes")
ABOUT_PAGE = st.Page(about, title="About")

st.html(STYLE)
page = st.navigation([HOME_PAGE, ASTEROIDS_PAGE, PLANETS_PAGE, STARS_PAGE, NEBULAS_PAGE, TELESCOPES_PAGE, ABOUT_PAGE], position="top")
page.run()
bottom()
