// The small part, loaded with the page. The still picture is the page's own <img>; 3D comes only when it is near, wanted and possible.
//   <figure class="model" data-model="model/drake.glb"> <img src="model/drake.webp" width="960" height="720" alt="..."> </figure>
// More on the figure: data-turn="-30" data-tilt="8" (degrees at the start), data-clip="Idle", data-ask (3D only after a tap).
const css = `
.model{position:relative;margin:0;aspect-ratio:4/3}
.model>img{width:100%;height:100%;object-fit:contain;display:block}
.model>canvas{position:absolute;inset:0;width:100%;height:100%;opacity:0;touch-action:pan-y;cursor:grab;transition:opacity .25s ease-out}
.model>canvas:active{cursor:grabbing}
.model[data-state=ready]>canvas{opacity:1}
.model[data-state=ready]>img{opacity:0;transition:opacity .2s linear .25s}
.model>canvas:focus-visible{outline:3px solid currentColor;outline-offset:4px;border-radius:8px}
.model>button{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);min-height:48px;padding:0 20px;border:0;border-radius:24px;font:inherit;background:#111;color:#fff;cursor:pointer}
.model>progress{position:absolute;left:35%;bottom:16px;width:30%;height:4px}
@media (prefers-reduced-motion:reduce){.model>canvas,.model>img{transition:none!important}}`;

function possible() {
  try {
    const gl = document.createElement("canvas").getContext("webgl2");
    gl?.getExtension("WEBGL_lose_context")?.loseContext();
    return Boolean(gl);
  } catch { return false; }
}

function start(figure) {
  const state = (s, why) => { figure.dataset.state = s; if (why) figure.dataset.why = why; };
  const load = async () => {
    if (figure.dataset.state === "loading" || figure.dataset.state === "ready") return;
    state("loading");
    const button = figure.querySelector("button"), pressed = button && document.activeElement === button;
    button?.remove();
    const bar = document.createElement("progress");
    bar.setAttribute("aria-label", "Loading the 3D model");
    const slow = setTimeout(() => figure.append(bar), 600); // a quick load shows no bar at all
    try {
      const { stage } = await import("./stage.js");
      figure.stage = await stage(figure, (part) => { if (part) bar.value = part; else bar.removeAttribute("value"); }, (why) => state("still", why));
      state("ready");
      if (pressed) figure.querySelector("canvas").focus({ preventScroll: true }); // who came by keyboard stays here
    } catch (error) {
      console.warn("3D model not shown, the picture stays:", error.message);
      state("still", error.message);
      figure.querySelector("canvas")?.remove();
    } finally { clearTimeout(slow); bar.remove(); }
  };
  if (!possible()) return state("still", "this browser shows no 3D");
  // People who save data, and slow lines, get the picture and a button
  const line = navigator.connection;
  if ("ask" in figure.dataset || line?.saveData || /2g/.test(line?.effectiveType || "")) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = figure.dataset.ask || "Turn it in 3D";
    button.onclick = load;
    figure.append(button);
    return state("asks");
  }
  state("waiting");
  const near = new IntersectionObserver((seen) => { if (seen.some((s) => s.isIntersecting)) { near.disconnect(); (window.requestIdleCallback || setTimeout)(load, { timeout: 800 }); } }, { rootMargin: "300px" });
  // First the page, then the model
  if (document.readyState === "complete") near.observe(figure);
  else addEventListener("load", () => near.observe(figure), { once: true });
}

const style = document.createElement("style");
style.textContent = css;
document.head.prepend(style); // before the page's own rules, so those win
document.querySelectorAll(".model[data-model]").forEach(start);
