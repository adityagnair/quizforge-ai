"""Decorative animated lava background used by the Streamlit interface."""

import streamlit as st


_LAVA_BACKGROUND = r"""
<script>
(() => {
  const appRoot = document.querySelector(".stApp") || document.getElementById("root");
  if (!appRoot) return;

  let canvas = document.querySelector("canvas.qf-lava-canvas");
  if (canvas) {
    if (canvas.parentElement !== appRoot) appRoot.prepend(canvas);
    return;
  }

  canvas = document.createElement("canvas");
  canvas.className = "qf-lava-canvas";
  canvas.setAttribute("aria-hidden", "true");
  appRoot.prepend(canvas);
  const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const gl = canvas.getContext("webgl", {
    alpha: true,
    antialias: false,
    powerPreference: "low-power",
  });
  if (!gl) return;

  const vertexSource = `
    attribute vec2 a_pos;
    void main() { gl_Position = vec4(a_pos, 0.0, 1.0); }
  `;
  const fragmentSource = `
    precision highp float;
    uniform float u_time;
    uniform vec2 u_resolution;

    float hash(vec2 p) {
      p = fract(p * vec2(123.34, 456.21));
      p += dot(p, p + 45.32);
      return fract(p.x * p.y);
    }

    float noise(vec2 p) {
      vec2 i = floor(p);
      vec2 f = fract(p);
      vec2 u = f * f * (3.0 - 2.0 * f);
      return mix(
        mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
        mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
        u.y
      );
    }

    float fbm(vec2 p) {
      float value = 0.0;
      float amplitude = 0.5;
      mat2 rotation = mat2(0.8, 0.6, -0.6, 0.8);
      for (int i = 0; i < 5; i++) {
        value += amplitude * noise(p);
        p = rotation * p * 2.02;
        amplitude *= 0.5;
      }
      return value;
    }

    void main() {
      vec2 uv = gl_FragCoord.xy / u_resolution;
      float aspect = u_resolution.x / max(u_resolution.y, 1.0);
      vec2 p = (uv - 0.5) * vec2(aspect, 1.0) * 3.1;
      float time = u_time * 0.09;
      vec2 q = vec2(
        fbm(p + vec2(0.0, time * 0.8)),
        fbm(p + vec2(5.2, 1.3 - time * 0.6))
      );
      vec2 r = vec2(
        fbm(p + 3.6 * q + vec2(1.7, 9.2) + time * 0.45),
        fbm(p + 3.6 * q + vec2(8.3, 2.8) - time * 0.35)
      );
      float field = fbm(p + 3.2 * r);
      float ridge = 1.0 - abs(field * 2.0 - 1.0);
      float magma = pow(clamp(ridge * 0.72 + field * 0.42, 0.0, 1.25), 2.35);
      float crust = fbm(p * 3.5 + r * 1.2);

      vec3 lava = mix(vec3(0.028, 0.031, 0.045), vec3(0.075, 0.062, 0.068), crust);
      lava = mix(lava, vec3(0.55, 0.07, 0.01), smoothstep(0.14, 0.32, magma));
      lava = mix(lava, vec3(1.0, 0.27, 0.0), smoothstep(0.30, 0.52, magma));
      lava = mix(lava, vec3(1.0, 0.47, 0.0), smoothstep(0.48, 0.72, magma));
      lava = mix(lava, vec3(1.0, 0.72, 0.08), smoothstep(0.68, 0.92, magma));
      lava = mix(lava, vec3(1.0, 0.94, 0.68), smoothstep(0.90, 1.18, magma));
      float vignette = 1.0 - smoothstep(0.45, 1.35, length(uv - 0.5) * 1.15);
      gl_FragColor = vec4(lava * (0.72 + 0.28 * vignette), 1.0);
    }
  `;

  function compile(type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    return shader;
  }

  const program = gl.createProgram();
  gl.attachShader(program, compile(gl.VERTEX_SHADER, vertexSource));
  gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fragmentSource));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    canvas.remove();
    return;
  }
  gl.useProgram(program);

  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const position = gl.getAttribLocation(program, "a_pos");
  gl.enableVertexAttribArray(position);
  gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
  const timeUniform = gl.getUniformLocation(program, "u_time");
  const resolutionUniform = gl.getUniformLocation(program, "u_resolution");
  const startedAt = performance.now();
  let frame = 0;

  function resize() {
    const scale = Math.min(window.devicePixelRatio || 1, 0.8);
    canvas.width = Math.max(1, Math.floor(window.innerWidth * scale));
    canvas.height = Math.max(1, Math.floor(window.innerHeight * scale));
  }

  function draw(now) {
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.uniform1f(timeUniform, (now - startedAt) * 0.001);
    gl.uniform2f(resolutionUniform, canvas.width, canvas.height);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    if (!reducedMotion && !document.hidden) frame = requestAnimationFrame(draw);
  }

  resize();
  window.addEventListener("resize", resize, { passive: true });
  document.addEventListener("visibilitychange", () => {
    if (!reducedMotion && !document.hidden && !frame) frame = requestAnimationFrame(draw);
    if (document.hidden && frame) {
      cancelAnimationFrame(frame);
      frame = 0;
    }
  });
  frame = requestAnimationFrame(draw);
})();
</script>
"""


def render_lava_background() -> None:
    """Render the decorative, user-requested molten background once per app."""
    st.html(_LAVA_BACKGROUND, unsafe_allow_javascript=True)
