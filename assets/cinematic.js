/* Paused video seeking driven by native document scroll. No autoplay or playback loop. */
(() => {
  'use strict';
  const section = document.querySelector('.cinematic');
  if (!section) return;
  const video = section.querySelector('video');
  const viewport = section.querySelector('.cinematic-viewport');
  const scenes = [...section.querySelectorAll('.cinematic-scene')];
  const markers = [...section.querySelectorAll('.cinematic-marker')];
  const progress = section.querySelector('progress');
  const sceneNumber = section.querySelector('[data-scene-number]');
  const actions = section.querySelector('.cinematic-actions');
  const header = document.querySelector('header');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const shortScreen = matchMedia('(max-height: 520px)');
  const connection = navigator.connection;
  const clamp = n => Math.max(0, Math.min(1, n));
  let start = 0, range = 1, target = 0, position = 0, endTime = 0;
  let raf = 0, lastFrame = 0, activeScene = -1, seekTimer = 0, loadTimer = 0;
  let enabled = false, ready = false, inView = true, seeking = false;
  let mediaURL = '', request = null, loadSerial = 0;

  function measure() {
    const headerHeight = document.body.classList.contains('cinematic-home') ? 0 : (header ? header.offsetHeight : 0);
    section.style.setProperty('--cinematic-header', `${headerHeight}px`);
    start = section.getBoundingClientRect().top + scrollY - headerHeight;
    range = Math.max(1, section.offsetHeight - viewport.offsetHeight);
    target = clamp((scrollY - start) / range);
    updateProgress();
    if (enabled && !ready) showScene(Math.min(3, Math.floor(target * 4 + .003)));
    queue();
  }

  function updateProgress() {
    progress.value = target * 100;
    section.classList.toggle('has-progress', target > .02);
  }

  function showScene(index) {
    if (index === activeScene) return;
    activeScene = index;
    section.dataset.scene = String(index + 1);
    sceneNumber.textContent = String(index + 1).padStart(2, '0');
    progress.setAttribute('aria-valuetext', markers[index].getAttribute('aria-label').replace('Scene ' + (index + 1) + ':', 'Scene ' + (index + 1) + ' of 4:'));
    scenes.forEach((scene, i) => scene.classList.toggle('is-active', i === index));
    markers.forEach((marker, i) => {
      if (i === index) marker.setAttribute('aria-current', 'step');
      else marker.removeAttribute('aria-current');
    });
    const final = index === 3;
    actions.classList.toggle('is-visible', final);
    actions.inert = !final;
  }

  function fallback(reason) {
    const oldHeight = section.offsetHeight;
    const top = section.getBoundingClientRect().top + scrollY;
    const oldScroll = scrollY;
    const wasEnabled = enabled;
    enabled = ready = seeking = false;
    loadSerial++;
    request?.abort(); request = null;
    cancelAnimationFrame(raf); raf = 0;
    clearTimeout(seekTimer); clearTimeout(loadTimer);
    video.pause();
    video.removeAttribute('src');
    video.load();
    if (mediaURL) { URL.revokeObjectURL(mediaURL); mediaURL = ''; }
    section.classList.remove('is-enhanced', 'video-ready');
    section.style.removeProperty('--cinematic-focus');
    section.querySelector('.cinematic-skip').textContent = 'Continue to our story';
    section.dataset.mode = reason;
    actions.inert = false;
    actions.classList.add('is-visible');
    if (wasEnabled && oldScroll > top - (header?.offsetHeight || 0)) {
      const below = oldScroll >= top + oldHeight;
      scrollTo({ top: below ? oldScroll + section.offsetHeight - oldHeight : Math.max(0, start), behavior: 'instant' });
    }
  }

  function queue() {
    if (enabled && ready && inView && !document.hidden && !raf) raf = requestAnimationFrame(render);
  }

  function render(now) {
    raf = 0;
    if (!enabled || !ready || document.hidden || !inView) return;
    const dt = Math.min(80, lastFrame ? now - lastFrame : 16);
    lastFrame = now;
    position += (target - position) * (1 - Math.exp(-dt / 75));
    if (Math.abs(target - position) < .0008) position = target;
    const wantedTime = position * endTime;
    updateProgress();
    section.style.setProperty('--cinematic-progress', String(target));
    section.style.setProperty('--cinematic-exit', String(clamp((position - .93) / .07)));
    // Follow the farmer on the right, then the close-up hen on the left on narrow screens.
    const focus = position < .5 ? 76 + position * 16
      : position < .75 ? 84 - 44 * clamp((position - .5) / .25)
      : 40 - 10 * clamp((position - .75) / .25);
    section.style.setProperty('--cinematic-focus', `${focus}%`);
    // Allow for scrollTop rounding at exact quarter boundaries on touch viewports.
    showScene(Math.min(3, Math.floor(position * 4 + .003)));
    if (!seeking && Math.abs(video.currentTime - wantedTime) > .012) {
      seeking = true;
      try { video.currentTime = wantedTime; }
      catch { fallback('unsupported-seeking'); return; }
      clearTimeout(seekTimer);
      seekTimer = setTimeout(() => { if (enabled && seeking) fallback('slow-seeking'); }, 4500);
    }
    // Wait for the decoder instead of repeatedly interrupting an unfinished seek.
    if (!seeking && position !== target) queue();
  }

  video.addEventListener('seeked', () => {
    clearTimeout(seekTimer);
    seeking = false;
    if (enabled && ready) section.classList.add('video-ready');
    queue();
  });
  video.addEventListener('loadeddata', () => {
    if (!enabled || !Number.isFinite(video.duration) || video.duration <= 0) return;
    clearTimeout(loadTimer);
    // Seek to the final displayable frame rather than the empty end-of-file boundary.
    endTime = Math.max(0, video.duration - 1 / 24);
    ready = true;
    section.dataset.mode = 'scroll';
    lastFrame = 0;
    measure();
    position = target;
    if (target < .001) section.classList.add('video-ready');
  });
  video.addEventListener('error', () => { if (enabled) fallback('video-error'); });

  function initialize() {
    measure();
    const saveData = connection?.saveData || /(^|-)2g$/.test(connection?.effectiveType || '');
    if (reduced.matches || saveData || shortScreen.matches || !video.canPlayType('video/mp4')) {
      fallback(reduced.matches ? 'reduced-motion' : saveData ? 'save-data' : 'static');
      return;
    }
    enabled = true;
    section.classList.add('is-enhanced');
    section.querySelector('.cinematic-skip').textContent = 'Skip animation';
    section.dataset.mode = 'loading';
    showScene(0);
    measure();
    video.muted = true;
    video.preload = 'auto';
    const source = matchMedia('(max-width: 600px)').matches ? video.dataset.mobileSrc : video.dataset.src;
    const serial = ++loadSerial;
    request = new AbortController();
    // Buffer the selected short film once. Seeking then uses local bytes rather
    // than interrupting playback with repeated CDN byte-range round trips.
    fetch(source, { signal: request.signal })
      .then(response => {
        if (!response.ok) throw new Error('Media response unavailable');
        return response.blob();
      })
      .then(blob => {
        if (!enabled || serial !== loadSerial) return;
        mediaURL = URL.createObjectURL(blob);
        video.src = mediaURL;
        video.load();
      })
      .catch(() => { if (enabled && serial === loadSerial) fallback('video-error'); });
    // A cold CDN connection may need longer; the poster, story and links stay usable.
    loadTimer = setTimeout(() => { if (!ready) fallback('loading-timeout'); }, 20000);
  }

  addEventListener('scroll', () => {
    if (!enabled) return;
    target = clamp((scrollY - start) / range);
    updateProgress();
    if (!ready) showScene(Math.min(3, Math.floor(target * 4 + .003)));
    queue();
  }, { passive: true });
  addEventListener('resize', measure, { passive: true });
  addEventListener('pageshow', measure);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { cancelAnimationFrame(raf); raf = 0; lastFrame = 0; }
    else queue();
  });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(entries => {
      inView = entries[0].isIntersecting;
      if (inView) { lastFrame = 0; queue(); }
      else { cancelAnimationFrame(raf); raf = 0; }
    }).observe(section);
  }
  reduced.addEventListener('change', () => {
    if (reduced.matches) fallback('reduced-motion');
    else if (!enabled) initialize();
  });
  shortScreen.addEventListener('change', () => {
    if (shortScreen.matches) fallback('short-screen');
    else if (!enabled && !reduced.matches) initialize();
  });
  markers.forEach((marker, index) => marker.addEventListener('click', () => {
    scrollTo({ top: start + range * (index / 4 + (index ? .015 : 0)), behavior: 'instant' });
  }));
  section.querySelector('.cinematic-skip').addEventListener('click', event => {
    const destination = document.querySelector(event.currentTarget.hash);
    if (!destination) return;
    event.preventDefault();
    destination.scrollIntoView({ behavior: 'instant', block: 'start' });
    destination.focus({ preventScroll: true });
  });
  initialize();
})();
