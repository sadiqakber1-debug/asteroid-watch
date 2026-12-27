import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

PHOTO = "https://assets.science.nasa.gov/dynamicimage/assets/science/psd/solar/2023/09/b/bennu_dec10.jpg?w=1024&h=968&fit=clip"
URL = "https://ssd-api.jpl.nasa.gov/cad.api?dist-max=10LD"

st.set_page_config(page_title="Asteroid Watch", page_icon="☄️", layout="wide")

HORIZONS = "https://ssd.jpl.nasa.gov/api/horizons.api"
MOON_KM = 384400  # one Moon-distance in km


# The moving banner: a drawing made by code, not a real asteroid
BANNER = """
<style>
  html, body { margin: 0; height: 100%; overflow: hidden; background: #05070f; }
  canvas { position: absolute; inset: 0; width: 100%; height: 100%; }
  div { position: absolute; left: 5%; top: 50%; transform: translateY(-50%); color: #fff;
        font-family: "Source Sans Pro", "Source Sans 3", system-ui, sans-serif; text-shadow: 0 1px 10px #000; }
  b { display: block; font-size: clamp(30px, 5.5vw, 56px); line-height: 1.1; }
  span { display: block; margin-top: 8px; max-width: 24em; font-size: clamp(14px, 1.8vw, 18px); color: #d5dcec; }
  @media (max-width: 600px) { div { top: 24px; transform: none; } }
</style>
<canvas id="sky"></canvas>
<div><b>Asteroid Watch</b><span>Space rocks passing close to Earth, from NASA data</span></div>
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


# Ask NASA for the data, and keep the answer for 1 hour (3600 seconds)
@st.cache_data(ttl=3600, show_spinner="Asking NASA for the latest data...")
def get_flybys():
    answer = requests.get(URL, timeout=30)
    answer.raise_for_status()
    reply = answer.json()
    raw = pd.DataFrame(reply.get("data", []), columns=reply.get("fields"))
    fetched = pd.Timestamp.now(tz="Asia/Karachi").tz_localize(None)
    return raw, fetched


# Turn NASA's raw data into the clean table from Step 3
def make_table(raw):
    raw = raw.copy()
    for col in ["dist", "dist_min", "dist_max", "v_rel", "h"]:
        raw[col] = pd.to_numeric(raw[col])
    raw = raw.dropna(subset=["h"])  # no brightness means no size estimate

    table = pd.DataFrame()
    table["Asteroid"] = raw["des"]
    table["Lahore time"] = pd.to_datetime(raw["cd"], format="%Y-%b-%d %H:%M") + pd.Timedelta(hours=5)
    table["Moon-distances"] = (raw["dist"] * 389).round(1)
    table["Nearest"] = (raw["dist_min"] * 389).round(1)
    table["Farthest"] = (raw["dist_max"] * 389).round(1)
    table["Speed km/s"] = raw["v_rel"].round(1)
    table["Size m"] = (3552000 * 10 ** (-raw["h"] / 5)).round(0).astype(int)
    table["Sure?"] = ((raw["dist_max"] - raw["dist_min"]) * 389 < 1).map({True: "Yes", False: "Not yet"})
    return table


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
        name=f"Closest: {distance} Moon-distances", hoverinfo="name",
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
        height=640, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="#05070f", font=dict(color="#d5dcec"),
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


# The 3D section. It has its own redraw, so the 5-minute refresh does not interrupt the animation.
@st.fragment
def show_orbit():
    try:
        raw, _ = get_flybys()
    except requests.RequestException:
        return  # the message above already explains
    if raw.empty:
        return
    table = make_table(raw).reset_index(drop=True)
    now = pd.Timestamp.now(tz="Asia/Karachi").tz_localize(None)

    st.subheader("Watch it pass Earth in 3D")
    names = list(table["Asteroid"])
    first = min(int((table["Lahore time"] < now).sum()), len(names) - 1)  # the next one to pass
    choice = st.selectbox("Choose an asteroid", names, index=first)
    flyby = table[table["Asteroid"] == choice].iloc[0]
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
        f"The faint flat rings are {1 if flyby['Moon-distances'] < 3.2 else 2} Moon-distance{'' if flyby['Moon-distances'] < 3.2 else 's'} apart. "
    )
    if flyby["Sure?"] == "Not yet":
        note += (
            f"The path of {choice} is only the best estimate: it could pass anywhere from "
            f"{flyby['Nearest']} to {flyby['Farthest']} Moon-distances away."
        )
    st.caption(note)


# Draw the numbers and the chart, and redraw them every 5 minutes while the page is open
@st.fragment(run_every="5m")
def show_page():
    st.write("Asteroids passing within 10 Moon-distances of Earth in the next 60 days.")
    now = pd.Timestamp.now(tz="Asia/Karachi").tz_localize(None)
    st.caption(f"Page last refreshed: {now:%I:%M %p} Lahore time. It refreshes every 5 minutes while open.")

    try:
        raw, fetched = get_flybys()
    except requests.RequestException:
        st.error("NASA's service did not answer. Please try again in a few minutes.")
        return

    if raw.empty:
        st.info("NASA lists no flybys this close in the next 60 days.")
        return

    table = make_table(raw)

    # The headline numbers
    upcoming = table[table["Lahore time"] >= now].sort_values("Lahore time")
    closest = table.loc[table["Moon-distances"].idxmin()]
    biggest = table.loc[table["Size m"].idxmax()]

    a, b, c, d = st.columns(4)
    a.metric("Flybys listed", len(table))
    if not upcoming.empty:
        b.metric("Next to pass", upcoming.iloc[0]["Asteroid"])
        b.caption(upcoming.iloc[0]["Lahore time"].strftime("%d %b, %I:%M %p Lahore time"))
    c.metric("Closest", closest["Asteroid"])
    c.caption(f"{closest['Moon-distances']} Moon-distances")
    d.metric("Biggest", biggest["Asteroid"])
    d.caption(f"about {biggest['Size m']} m wide")

    # The chart from Step 4
    chart = px.scatter(
        table,
        x="Lahore time",
        y="Moon-distances",
        size="Size m",
        color="Sure?",
        color_discrete_map={"Yes": "royalblue", "Not yet": "darkorange"},
        hover_name="Asteroid",
        hover_data=["Nearest", "Farthest", "Speed km/s"],
        size_max=45,
    )
    chart.update_yaxes(range=[0, 11])
    chart.add_hline(y=1, line_dash="dash", annotation_text="Moon's distance")
    st.plotly_chart(chart)


# The table, also redrawn every 5 minutes
@st.fragment(run_every="5m")
def show_table():
    try:
        raw, fetched = get_flybys()
    except requests.RequestException:
        return
    if raw.empty:
        return
    table = make_table(raw)
    # The table from Step 3
    st.subheader("All flybys")
    st.dataframe(table, hide_index=True)

    st.caption(
        f"Data: NASA/JPL close-approach service, fetched {fetched:%d %b %Y, %I:%M %p} Lahore time. "
        "Positions are predictions from known orbits, not live sightings. "
        "Sizes are rough estimates from brightness. 'Sure?' is this page's own rule, not NASA's: "
        "'Yes' means the nearest and farthest estimates are under 1 Moon-distance apart."
    )


st.iframe(BANNER, height=300)
show_page()
show_orbit()
show_table()

# A real photo at the bottom of the page
st.subheader("What a real asteroid looks like")
st.image(PHOTO, width=560)
st.caption(
    "Asteroid Bennu, about 490 m wide, photographed by NASA's OSIRIS-REx spacecraft from 24 km away in December 2018. "
    "Image: NASA/Goddard/University of Arizona. It is not one of the asteroids listed above, "
    "and the asteroids in the moving banner are drawings."
)
