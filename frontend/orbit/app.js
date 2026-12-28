(() => {
  "use strict";

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // DOM References
  const starCanvas = document.getElementById("starfield-canvas");
  const horizonEl = document.getElementById("planetary-horizon");
  const topNavEl = document.getElementById("top-nav");
  const brandHomeEl = document.getElementById("brand-home");
  const navResearchBtn = document.getElementById("nav-research");
  const navIntelligenceBtn = document.getElementById("nav-intelligence");
  const statusIndicatorEl = document.getElementById("status-indicator");
  const statusLabelEl = document.getElementById("status-label");

  const landingScreen = document.getElementById("landing-screen");
  const researchForm = document.getElementById("research-form");
  const topicInput = document.getElementById("topic-input");
  const researchSubmitBtn = document.getElementById("research-submit");
  const formErrorEl = document.getElementById("form-error");

  const researchStage = document.getElementById("research-stage");
  const activeHeadingEl = document.getElementById("active-heading");
  const globeWrapEl = document.getElementById("globe-wrap");
  const globeCanvas = document.getElementById("globe-canvas");
  const telemetryCardEl = document.getElementById("telemetry-card");
  const telemetryActionEl = document.getElementById("telemetry-action");
  const progressTrackEl = document.getElementById("progress-track");
  const progressFillEl = document.getElementById("progress-fill");
  const telemetryStepEl = document.getElementById("telemetry-step");
  const telemetryCoverageEl = document.getElementById("telemetry-coverage");

  const completionCardEl = document.getElementById("completion-card");
  const completionStatusEl = document.getElementById("completion-status");
  const completionTitleEl = document.getElementById("completion-title");
  const completionSummaryEl = document.getElementById("completion-summary");
  const completionErrorDetailEl = document.getElementById("completion-error-detail");
  const retryResearchBtn = document.getElementById("retry-research-btn");
  const newResearchBtn = document.getElementById("new-research-btn");
  const viewReportBtn = document.getElementById("view-report-btn");

  const reportScreen = document.getElementById("report-screen");
  const reportTopicEl = document.getElementById("report-topic");
  const reportBannerEl = document.getElementById("report-banner");
  const statCoverageEl = document.getElementById("stat-coverage");
  const statStepsEl = document.getElementById("stat-steps");
  const statSourcesEl = document.getElementById("stat-sources");
  const statRetriesEl = document.getElementById("stat-retries");
  const statDurationEl = document.getElementById("stat-duration");
  const reportMarkdownEl = document.getElementById("report-markdown");
  const findingsListEl = document.getElementById("findings-list");
  const activityListEl = document.getElementById("activity-list");
  const sourcesListEl = document.getElementById("sources-list");
  const backToSummaryBtn = document.getElementById("back-to-summary-btn");
  const downloadReportBtn = document.getElementById("download-report-btn");
  const reportNewResearchBtn = document.getElementById("report-new-research-btn");

  let selectedResearchMode='quick';
  const modeButtons=[...document.querySelectorAll('[data-mode]')];
  function chooseMode(button){selectedResearchMode=button.dataset.mode;modeButtons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));document.getElementById('mode-description').textContent=({quick:'Fast answers and focused research.',deep:'Detailed analysis and evidence-backed research.',professional:'Comprehensive research and professional reports.'})[selectedResearchMode];}
  modeButtons.forEach((button,index)=>{
    button.addEventListener('click',()=>chooseMode(button));
    button.addEventListener('keydown',event=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(event.key)){
      event.preventDefault();const next=event.key==='Home'?0:event.key==='End'?2:(index+(event.key==='ArrowRight'?1:2))%3;
      chooseMode(modeButtons[next]);modeButtons[next].focus();}});
  });
  function productMessage(message){const text=String(message||'');if(/Selecting next autonomous/.test(text))return 'Reviewing the next research step';if(/Planning focused/.test(text))return 'Planning research objectives';if(/Searching primary/.test(text))return 'Searching credible publications';if(/Evaluating retrieved/.test(text))return 'Evaluating collected evidence';if(/Validated and saved/.test(text))return 'Reviewing and saving supported findings';if(/Extracting findings/.test(text))return 'Resolving evidence gaps';if(/Preparing detailed report/.test(text))return 'Preparing analytical sections';return text.replace(/(?:Gemini|Groq|Tavily)(?: \/ [^:;]+)?/gi,'Intelligence Engine').replace(/gemini-[\w.-]+|openai\/[\w.-]+|qwen\/[\w.-]+/gi,'Adaptive Reasoning');}
  const state = {
    isSubmitting: false,
    currentTopic: "",
    sessionId: null,
    eventSource: null,
    result: null,
    entranceTimers: [],
    transitionTimers: [],
    mode: "landing", // landing | active | completion | report
  };

  // =========================================================================
  // 1. STARFIELD CANVAS
  // =========================================================================
  class Starfield {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.stars = [];
      this.rafId = null;
      this.lastTime = 0;
      this.elapsed = 0;
      this.resize = this.resize.bind(this);
      this.render = this.render.bind(this);
      this.resize();
      window.addEventListener("resize", this.resize);
    }

    resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = window.innerWidth;
      const h = window.innerHeight;
      this.width = w;
      this.height = h;
      this.canvas.width = Math.floor(w * dpr);
      this.canvas.height = Math.floor(h * dpr);
      this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      this.generateStars();
      if (prefersReducedMotion) {
        this.drawFrame(0);
      }
    }

    generateStars() {
      const area = this.width * this.height;
      const count = Math.max(95, Math.min(200, Math.floor(area / 9500)));
      const stars = [];
      let seed = 4219;
      const rand = () => {
        seed = (seed * 16807) % 2147483647;
        return (seed - 1) / 2147483646;
      };

      for (let i = 0; i < count; i++) {
        const isBright = rand() > 0.88;
        const isBlue = rand() > 0.48;
        stars.push({
          x: rand() * this.width,
          y: rand() * this.height,
          r: isBright ? 1.3 + rand() * 1.1 : 0.55 + rand() * 0.85,
          baseAlpha: isBright ? 0.55 + rand() * 0.35 : 0.18 + rand() * 0.42,
          twinkleSpeed: 0.7 + rand() * 1.9,
          phase: rand() * Math.PI * 2,
          color: isBlue ? "197, 215, 255" : "245, 247, 255",
          glow: isBright && rand() > 0.45,
        });
      }
      this.stars = stars;
    }

    start() {
      if (prefersReducedMotion) {
        this.drawFrame(0);
        return;
      }
      if (this.rafId !== null) return;
      this.lastTime = performance.now();
      this.rafId = requestAnimationFrame(this.render);
    }

    render(now) {
      const dt = Math.min((now - this.lastTime) / 1000, 0.1);
      this.lastTime = now;
      this.elapsed += dt;
      this.drawFrame(this.elapsed);
      this.rafId = requestAnimationFrame(this.render);
    }

    drawFrame(t) {
      const ctx = this.ctx;
      ctx.clearRect(0, 0, this.width, this.height);
      for (let i = 0; i < this.stars.length; i++) {
        const s = this.stars[i];
        const twinkle = prefersReducedMotion
          ? 1
          : 0.65 + 0.35 * Math.sin(t * s.twinkleSpeed + s.phase);
        const alpha = Math.max(0.06, Math.min(0.95, s.baseAlpha * twinkle));

        if (s.glow) {
          const grad = ctx.createRadialGradient(s.x, s.y, 0, s.x, s.y, s.r * 3.8);
          grad.addColorStop(0, `rgba(${s.color}, ${alpha})`);
          grad.addColorStop(1, `rgba(${s.color}, 0)`);
          ctx.fillStyle = grad;
          ctx.beginPath();
          ctx.arc(s.x, s.y, s.r * 3.8, 0, Math.PI * 2);
          ctx.fill();
        }

        ctx.fillStyle = `rgba(${s.color}, ${alpha})`;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  // =========================================================================
  // 2. DOTTED HOLOGRAPHIC GLOBE CANVAS (Fibonacci Sphere + Orbital Ring)
  // =========================================================================
  function isContinentPoint(latDeg, lonDeg) {
    // Organic coastline harmonic perturbation
    const latR = (latDeg * Math.PI) / 180;
    const lonR = (lonDeg * Math.PI) / 180;
    const coastNoise =
      5.5 * Math.sin(lonR * 3.0 + 0.7) * Math.cos(latR * 2.5) +
      3.5 * Math.cos(lonR * 5.0 - 1.2) * Math.sin(latR * 4.0) +
      2.2 * Math.sin(lonR * 7.0 + latR * 6.0);

    const la = latDeg + coastNoise * 0.55;
    const lo = lonDeg + coastNoise * 0.75;

    const inEllipse = (cLat, cLon, rLat, rLon, rotDeg = 0) => {
      let dLon = lo - cLon;
      if (dLon > 180) dLon -= 360;
      if (dLon < -180) dLon += 360;
      const dLat = la - cLat;
      const rad = (rotDeg * Math.PI) / 180;
      const cosR = Math.cos(rad);
      const sinR = Math.sin(rad);
      const rx = dLon * cosR + dLat * sinR;
      const ry = -dLon * sinR + dLat * cosR;
      return (rx * rx) / (rLon * rLon) + (ry * ry) / (rLat * rLat) <= 1.0;
    };

    // North America
    if (inEllipse(48, -104, 18, 32, -16)) return true;
    if (inEllipse(34, -95, 13, 21, 10)) return true;
    if (inEllipse(20, -99, 9, 8, -32)) return true;
    // Greenland
    if (inEllipse(72, -42, 9, 16, 12)) return true;
    // South America
    if (inEllipse(-7, -60, 14, 16, -12)) return true;
    if (inEllipse(-26, -63, 16, 9, 14)) return true;
    // Europe
    if (inEllipse(51, 14, 11, 20, 8)) return true;
    if (inEllipse(62, 18, 7, 11, 20)) return true;
    // Africa
    if (inEllipse(20, 14, 13, 22, -5)) return true;
    if (inEllipse(2, 23, 14, 13, 5)) return true;
    if (inEllipse(-17, 24, 13, 9, 8)) return true;
    // Asia
    if (inEllipse(55, 86, 15, 48, 4)) return true;
    if (inEllipse(36, 102, 16, 30, -8)) return true;
    if (inEllipse(21, 78, 11, 11, 0)) return true;
    if (inEllipse(24, 46, 10, 11, -18)) return true;
    if (inEllipse(14, 103, 9, 8, -12)) return true;
    if (inEllipse(37, 139, 6, 4, 35)) return true;
    // Australia
    if (inEllipse(-25, 134, 10, 16, -6)) return true;
    // Antarctica rim (subtle polar landmass dots)
    if (la < -71) return true;

    return false;
  }

  class HolographicGlobe {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.logicalSize = 600;
      this.sphereRadius = 202;
      this.angle = 0.65;
      this.satelliteAngle = 0.45;
      this.speedFactor = 1.0;
      this.targetSpeedFactor = 1.0;
      this.running = false;
      this.rafId = null;
      this.lastTime = 0;

      this.points = this.buildFibonacciPoints(3000);
      this.particles = this.buildAmbientParticles(18);
      this.setupCanvas();
      this.renderFrame = this.renderFrame.bind(this);
      window.addEventListener("resize", () => this.setupCanvas());
    }

    setupCanvas() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      this.canvas.width = this.logicalSize * dpr;
      this.canvas.height = this.logicalSize * dpr;
      this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      if (!this.running) {
        this.draw();
      }
    }

    buildFibonacciPoints(count) {
      const points = [];
      const goldenAngle = 2.399963229728653;

      for (let i = 0; i < count; i++) {
        const y = 1 - (2 * (i + 0.5)) / count;
        const longitude = i * goldenAngle;
        const radius = Math.sqrt(Math.max(0, 1 - y * y));

        const x = radius * Math.cos(longitude);
        const z = radius * Math.sin(longitude);

        const latDeg = (Math.asin(Math.max(-1, Math.min(1, y))) * 180) / Math.PI;
        const lonDeg = (Math.atan2(z, x) * 180) / Math.PI;
        const land = isContinentPoint(latDeg, lonDeg);

        points.push({ x, y, z, land });
      }
      return points;
    }

    buildAmbientParticles(count) {
      const particles = [];
      for (let i = 0; i < count; i++) {
        const a = (i / count) * Math.PI * 2;
        const dist = 1.05 + (i % 5) * 0.11;
        particles.push({
          angle: a,
          dist,
          speed: 0.08 + (i % 4) * 0.035,
          yOffset: ((i % 7) - 3) * 16,
          r: i % 3 === 0 ? 1.5 : 0.9,
          alpha: 0.18 + (i % 4) * 0.12,
        });
      }
      return particles;
    }

    start() {
      this.speedFactor = 1.0;
      this.targetSpeedFactor = 1.0;
      this.finishStarted = null;
      if (prefersReducedMotion) {
        this.running = false;
        this.draw();
        return;
      }
      if (this.running) return;
      this.running = true;
      this.lastTime = performance.now();
      this.rafId = requestAnimationFrame(this.renderFrame);
    }

    slowDown() {
      this.targetSpeedFactor = 0;
      this.finishStarted = performance.now();
    }

    stop() {
      this.running = false;
      if (this.rafId !== null) {
        cancelAnimationFrame(this.rafId);
        this.rafId = null;
      }
    }

    renderFrame(now) {
      if (!this.running) return;
      const dt = Math.min((now - this.lastTime) / 1000, 0.1);
      this.lastTime = now;

      // Smooth deceleration when research finishes
      this.speedFactor += (this.targetSpeedFactor - this.speedFactor) * Math.min(1, dt * 2.4);

      // ~16 seconds per full revolution at full speed (12-20s requirement)
      const angularVelocity = ((Math.PI * 2) / 16) * this.speedFactor;
      this.angle += dt * angularVelocity;
      this.satelliteAngle += dt * 0.58 * Math.max(0.22, this.speedFactor);

      for (let i = 0; i < this.particles.length; i++) {
        this.particles[i].angle += dt * this.particles[i].speed * this.speedFactor;
      }

      this.draw();
      this.rafId = requestAnimationFrame(this.renderFrame);
    }

    getOrbitPoint(t, cx, cy, rx, ry, cosTilt, sinTilt) {
      const ex = rx * Math.cos(t);
      const ey = ry * Math.sin(t);
      return {
        x: cx + ex * cosTilt - ey * sinTilt,
        y: cy + ex * sinTilt + ey * cosTilt,
        zDepth: Math.sin(t), // < 0 is rear arc, >= 0 is front arc
      };
    }

    drawOrbitalArc(ctx, startT, endT, cx, cy, rx, ry, cosTilt, sinTilt, strokeStyle, lineWidth) {
      const steps = 64;
      ctx.beginPath();
      for (let i = 0; i <= steps; i++) {
        const t = startT + ((endT - startT) * i) / steps;
        const p = this.getOrbitPoint(t, cx, cy, rx, ry, cosTilt, sinTilt);
        if (i === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.strokeStyle = strokeStyle;
      ctx.lineWidth = lineWidth;
      ctx.stroke();
    }

    drawSatellite(ctx, sat, alphaScale) {
      const glow = ctx.createRadialGradient(sat.x, sat.y, 0, sat.x, sat.y, 11);
      glow.addColorStop(0, `rgba(239, 246, 255, ${0.9 * alphaScale})`);
      glow.addColorStop(0.35, `rgba(109, 207, 255, ${0.55 * alphaScale})`);
      glow.addColorStop(1, "rgba(109, 207, 255, 0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(sat.x, sat.y, 11, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = `rgba(239, 246, 255, ${0.95 * alphaScale})`;
      ctx.beginPath();
      ctx.arc(sat.x, sat.y, 2.5, 0, Math.PI * 2);
      ctx.fill();
    }

    draw() {
      const ctx = this.ctx;
      const size = this.logicalSize;
      const cx = size / 2;
      const cy = size / 2;
      const R = this.sphereRadius;

      ctx.clearRect(0, 0, size, size);
      const finishing = this.finishStarted ? Math.min(1, (performance.now() - this.finishStarted) / 1800) : 0;
      ctx.globalAlpha = 1 - finishing * 0.8;

      // Subtle spherical atmospheric glow
      const bgGlow = ctx.createRadialGradient(cx, cy, R * 0.4, cx, cy, R * 1.38);
      bgGlow.addColorStop(0, "rgba(70, 107, 255, 0.14)");
      bgGlow.addColorStop(0.65, "rgba(25, 58, 138, 0.09)");
      bgGlow.addColorStop(1, "rgba(3, 7, 17, 0)");
      ctx.fillStyle = bgGlow;
      ctx.beginPath();
      ctx.arc(cx, cy, R * 1.38, 0, Math.PI * 2);
      ctx.fill();

      // Elliptical orbital ring parameters (-20 degrees tilt)
      const tilt = (-20 * Math.PI) / 180;
      const cosTilt = Math.cos(tilt);
      const sinTilt = Math.sin(tilt);
      const rx = R * 1.34;
      const ry = R * 0.34;

      const sat = this.getOrbitPoint(this.satelliteAngle, cx, cy, rx, ry, cosTilt, sinTilt);

      // Secondary tilted orbital plane.
      this.drawOrbitalArc(ctx, 0, Math.PI*2, cx, cy, R*1.15, R*.48,
        Math.cos(.7), Math.sin(.7), "rgba(109,160,230,0.09)", .7);
      // 1. Rear orbital arc (behind sphere)
      this.drawOrbitalArc(
        ctx,
        Math.PI,
        Math.PI * 2,
        cx,
        cy,
        rx,
        ry,
        cosTilt,
        sinTilt,
        "rgba(122, 152, 240, 0.22)",
        1.1
      );

      // Satellite behind sphere if on rear half
      if (sat.zDepth < 0) {
        this.drawSatellite(ctx, sat, 0.45 * (1-finishing));
      }

      // 2. Thin outer circular sphere boundary
      ctx.beginPath();
      ctx.arc(cx, cy, R, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(109, 207, 255, 0.24)";
      ctx.lineWidth = 1.05;
      ctx.stroke();

      // 3. 3D Rotating Fibonacci Sphere Dots
      const cosA = Math.cos(this.angle);
      const sinA = Math.sin(this.angle);
      const tiltX = 0.2;
      const cosX = Math.cos(tiltX);
      const sinX = Math.sin(tiltX);

      for (let i = 0; i < this.points.length; i++) {
        const p = this.points[i];

        // Rotate around vertical Y-axis
        const rxY = p.x * cosA + p.z * sinA;
        const rzY = p.z * cosA - p.x * sinA;

        // Subtle axial X-tilt for spherical realism
        const ryX = p.y * cosX - rzY * sinX;
        const rz = rzY * cosX + p.y * sinX;

        // Render visible front-facing points only
        if (rz <= -0.04) continue;

        const depth = Math.max(0, Math.min(1, (rz + 0.04) / 1.04));
        const px = cx + rxY * R;
        const py = cy - ryX * R;

        if (p.land) {
          const alpha = 0.26 + depth * 0.7;
          const dotRadius = 1.05 + depth * 1.15;
          ctx.fillStyle = `rgba(109, 207, 255, ${alpha.toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(px, py, dotRadius, 0, Math.PI * 2);
          ctx.fill();
        } else {
          const alpha = 0.08 + depth * 0.32;
          const dotRadius = 0.7 + depth * 0.55;
          ctx.fillStyle = `rgba(82, 107, 186, ${alpha.toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(px, py, dotRadius, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Pulsing nodes and a gentle scan across the sphere.
      ctx.save();
      ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI*2); ctx.clip();
      const scanY = cy + Math.sin(this.angle * 0.7) * R;
      ctx.fillStyle = "rgba(109,207,255,0.045)";
      ctx.fillRect(cx-R, scanY-5, R*2, 10);
      for (let n=0; n<3; n++) {
        const phase=this.angle+n*2.1;
        const nx=cx+Math.cos(phase)*R*.63, ny=cy+Math.sin(phase*.7)*R*.55;
        ctx.beginPath(); ctx.arc(nx, ny, 3+2*Math.sin(phase*3), 0, Math.PI*2);
        ctx.strokeStyle="rgba(130,230,255,0.5)"; ctx.stroke();
      }
      ctx.restore();
      // 4. Subtle floating ambient particles
      for (let i = 0; i < this.particles.length; i++) {
        const pt = this.particles[i];
        const px = cx + Math.cos(pt.angle) * R * pt.dist;
        const py = cy + pt.yOffset + Math.sin(pt.angle) * R * 0.25;
        ctx.fillStyle = `rgba(109, 207, 255, ${pt.alpha * (1-finishing)})`;
        ctx.beginPath();
        ctx.arc(px, py, pt.r, 0, Math.PI * 2);
        ctx.fill();
      }

      // 5. Front orbital arc (in front of sphere)
      this.drawOrbitalArc(
        ctx,
        0,
        Math.PI,
        cx,
        cy,
        rx,
        ry,
        cosTilt,
        sinTilt,
        "rgba(148, 178, 255, 0.44)",
        1.25
      );

      // Satellite in front of sphere if on front half
      if (sat.zDepth >= 0) {
        this.drawSatellite(ctx, sat, 1.0 * (1-finishing));
      }
    }
  }

  const starfield = new Starfield(starCanvas);
  if(document.body.dataset.page==='auth') {
    const pause=()=>{if(starfield.rafId!==null){cancelAnimationFrame(starfield.rafId);starfield.rafId=null;}};
    if(!document.hidden)starfield.start();
    document.addEventListener('visibilitychange',()=>document.hidden?pause():starfield.start());
    window.addEventListener('pagehide',pause);
    return;
  }
  const globe = new HolographicGlobe(globeCanvas);

  // =========================================================================
  // 3. HORIZON ALIGNMENT & TIMELINE ORCHESTRATION
  // =========================================================================
  function alignPlanetaryHorizon() {
    if (state.mode !== "landing" || landingScreen.hidden) return;
    const rect = researchForm.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      const targetTop = Math.round(rect.top + rect.height * 0.58);
      horizonEl.style.top = `${Math.max(320, targetTop)}px`;
    }
  }

  function clearTimers(list) {
    while (list.length) {
      clearTimeout(list.pop());
    }
  }

  function playLandingEntrance() {
    clearTimers(state.entranceTimers);
    state.mode = "landing";

    const animItems = landingScreen.querySelectorAll(".anim-item");
    landingScreen.hidden = false;
    landingScreen.classList.remove("is-exiting");
    landingScreen.classList.add("is-active");
    horizonEl.classList.remove("is-exiting", "is-visible");
    topNavEl.classList.remove("is-visible");
    starCanvas.classList.remove("is-visible");
    animItems.forEach((el) => el.classList.remove("is-visible"));

    // Force style reflow before re-triggering staggered transitions
    void landingScreen.offsetWidth;
    alignPlanetaryHorizon();

    if (prefersReducedMotion) {
      starCanvas.classList.add("is-visible");
      horizonEl.classList.add("is-visible");
      topNavEl.classList.add("is-visible");
      animItems.forEach((el) => el.classList.add("is-visible"));
      return;
    }

    // Exact staggered timeline from specification:
    // 0ms: Starfield, 100ms: Horizon, 150ms: Nav, 250ms..1200ms: Hero & Terminal
    state.entranceTimers.push(
      setTimeout(() => starCanvas.classList.add("is-visible"), 0),
      setTimeout(() => horizonEl.classList.add("is-visible"), 100),
      setTimeout(() => topNavEl.classList.add("is-visible"), 150)
    );

    animItems.forEach((el) => {
      const delay = Number(el.getAttribute("data-delay") || "0");
      state.entranceTimers.push(
        setTimeout(() => el.classList.add("is-visible"), delay)
      );
    });
  }

  function transitionLandingToActive() {
    clearTimers(state.transitionTimers);
    clearTimers(state.entranceTimers);
    state.mode = "active";
    state.activeReadyAt = performance.now() + (prefersReducedMotion ? 30 : 600);

    landingScreen.classList.add("is-exiting");
    horizonEl.classList.remove("is-visible");
    horizonEl.classList.add("is-exiting");

    const exitDelay = prefersReducedMotion ? 20 : 560;
    state.transitionTimers.push(
      setTimeout(() => {
        landingScreen.hidden = true;
        landingScreen.classList.remove("is-active", "is-exiting");

        // Reset active research sub-elements
        activeHeadingEl.classList.remove("is-hidden");
        telemetryCardEl.classList.remove("is-hidden");
        globeWrapEl.classList.remove("is-dimmed");
        completionCardEl.hidden = true;
        completionCardEl.classList.remove("is-visible");
        reportScreen.hidden = true;
        reportScreen.classList.remove("is-visible");

        if(!state.sessionId)telemetryActionEl.textContent = "Connecting to research mission";
        telemetryStepEl.textContent = "Initializing";
        telemetryCoverageEl.textContent = "Waiting for backend";
        progressTrackEl.removeAttribute('aria-valuenow'); progressFillEl.classList.add('indeterminate');

        researchStage.hidden = false;
        void researchStage.offsetWidth;
        researchStage.classList.add("is-visible");
        if (!document.hidden) globe.start();
      }, exitDelay)
    );
  }

  function setProgressBar(percent) {
    const clamped = Math.max(0, Math.min(100, percent));
    progressFillEl.style.width = `${clamped}%`;
    progressTrackEl.setAttribute("aria-valuenow", String(Math.round(clamped)));
  }

  function showCompletionScreen(donePayload) {
    const pendingEntrance = Math.max(0, (state.activeReadyAt || 0) - performance.now());
    if (pendingEntrance > 0) {
      state.transitionTimers.push(setTimeout(() => showCompletionScreen(donePayload), pendingEntrance + 5));
      return;
    }
    state.mode = "completion";
    const status = donePayload.status || "failed";
    const result = donePayload.result || {};
    const sourcesVal = Number(donePayload.source_count ?? (result.sources ? result.sources.length : 0));

    activeHeadingEl.classList.add("is-hidden");
    telemetryCardEl.classList.add("is-hidden");
    globeWrapEl.classList.add("is-dimmed");
    globe.slowDown();

    completionStatusEl.classList.remove("is-partial", "is-failed");
    completionErrorDetailEl.hidden = true;
    completionErrorDetailEl.textContent = "";
    const troubleshooting = document.getElementById('completion-troubleshooting');
    troubleshooting.hidden = true;
    troubleshooting.open = false;
    document.getElementById('completion-reference').textContent = '';
    retryResearchBtn.hidden = status === "complete" || donePayload.retryable === false;
    viewReportBtn.hidden = !donePayload.hasReport;
    completionCardEl.dataset.outcome = status;

    if (donePayload.execution_state === 'CANCELLED') {
      completionStatusEl.textContent='RESEARCH CANCELLED';completionTitleEl.textContent='Research stopped.';completionSummaryEl.textContent=`${sourcesVal} sources`;
    } else if (status === "complete") {
      completionStatusEl.textContent = "✓ RESEARCH COMPLETE";
      completionTitleEl.textContent = "Intelligence report ready.";
      completionSummaryEl.textContent = `${sourcesVal} sources`;
    } else if (status === "partial") {
      completionStatusEl.textContent = "◐ PARTIAL RESEARCH";
      completionStatusEl.classList.add("is-partial");
      completionTitleEl.textContent = "Partial research";
      completionSummaryEl.textContent = `${sourcesVal} sources`;
    } else {
      completionStatusEl.textContent = "! RESEARCH INTERRUPTED";
      completionStatusEl.classList.add("is-failed");
      completionTitleEl.textContent = "Research interrupted";
      completionSummaryEl.textContent = `${sourcesVal} sources`;
      const errMsg = donePayload.error || result.error || "An unexpected error interrupted the research agent.";
      completionErrorDetailEl.textContent = errMsg;
      completionErrorDetailEl.hidden = false;
    }

    viewReportBtn.textContent = status === 'complete' ? 'View Full Report' : 'View Partial Report';
    viewReportBtn.classList.toggle('primary-pill-btn', status === 'complete');
    viewReportBtn.classList.toggle('secondary-pill-btn', status !== 'complete');
    document.getElementById('new-research-btn').classList.remove('primary-pill-btn');
    document.getElementById('new-research-btn').classList.add('secondary-pill-btn');

    const revealDelay = prefersReducedMotion ? 0 : 180;
    updateExportControls(result);
    completionSummaryEl.textContent = `${sourcesVal} sources · ${Number(result.word_count || 0)} words · ${Number(result.duration || 0).toFixed(1)}s`;
    if (donePayload.error) {
      completionErrorDetailEl.textContent = donePayload.error;
      completionErrorDetailEl.hidden = false;
      if (/^[a-f0-9]{32}$/i.test(donePayload.reference || '')) {
        document.getElementById('completion-reference').textContent = donePayload.reference;
        troubleshooting.hidden = false;
      }
    }
    document.getElementById('live-detail').hidden = true;
    state.transitionTimers.push(setTimeout(() => globe.stop(), revealDelay));
    state.transitionTimers.push(
      setTimeout(() => {
        completionCardEl.hidden = false;
        void completionCardEl.offsetWidth;
        completionCardEl.classList.add("is-visible");
      }, revealDelay)
    );
  }


  window.OrbitScene = { state, globe, start: transitionLandingToActive, finish: showCompletionScreen,
    landing: playLandingEntrance, clearTimers, selectedMode: () => selectedResearchMode,
    pauseAnimations() {
      if (starfield.rafId !== null) {
        cancelAnimationFrame(starfield.rafId);
        starfield.rafId = null;
      }
      globe.stop();
    },
    resumeAnimations() {
      if (state.mode === "landing" && !landingScreen.hidden) starfield.start();
      if (state.mode === "active" && !researchStage.hidden) globe.start();
    },
    setMode(mode) { selectedResearchMode = mode; modeButtons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.mode === mode))); },
    align: alignPlanetaryHorizon };
  function updateExportControls(result) { window.OrbitWorkspace?.updateExports(result); }
  if (!document.hidden) starfield.start();
  playLandingEntrance();
  window.addEventListener('resize', alignPlanetaryHorizon);
})();
