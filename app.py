import pandas as pd
import plotly.express as px
import requests
import streamlit as st

PHOTO = "https://assets.science.nasa.gov/dynamicimage/assets/science/psd/solar/2023/09/b/bennu_dec10.jpg?w=1024&h=968&fit=clip"
URL = "https://ssd-api.jpl.nasa.gov/cad.api?dist-max=10LD"

st.set_page_config(page_title="Asteroid Watch", page_icon="☄️", layout="wide")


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


# Draw the whole page, and redraw it every 5 minutes while it is open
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

# A real photo at the bottom of the page
st.subheader("What a real asteroid looks like")
st.image(PHOTO, width=560)
st.caption(
    "Asteroid Bennu, about 490 m wide, photographed by NASA's OSIRIS-REx spacecraft from 24 km away in December 2018. "
    "Image: NASA/Goddard/University of Arizona. It is not one of the asteroids listed above, "
    "and the asteroids in the moving banner are drawings."
)
