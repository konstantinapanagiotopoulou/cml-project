/* Highlight the visible section without changing document content. */
(() => {
  function initializeNavigation() {
    const toc = document.querySelector('#TOC');
    if (!toc) return;
    const entries = Array.from(toc.querySelectorAll('a[href^="#"]'))
      .map(link => {
        let id;
        try { id = decodeURIComponent(link.hash.slice(1)); }
        catch { return null; }
        const heading = document.getElementById(id);
        return heading ? { link, heading } : null;
      }).filter(Boolean);
    if (!entries.length) return;
    let activeLink = null;
    let scheduled = false;
    function update() {
      scheduled = false;
      let active = null;
      for (const entry of entries) {
        if (entry.heading.getBoundingClientRect().top <= 140) active = entry;
      }
      if (activeLink === active?.link) return;
      if (activeLink) {
        activeLink.classList.remove('is-current-section');
        activeLink.removeAttribute('aria-current');
      }
      activeLink = active?.link || null;
      if (activeLink) {
        activeLink.classList.add('is-current-section');
        activeLink.setAttribute('aria-current', 'location');
      }
    }
    function scheduleUpdate() {
      if (!scheduled) {
        scheduled = true;
        requestAnimationFrame(update);
      }
    }
    window.addEventListener('scroll', scheduleUpdate, { passive: true });
    window.addEventListener('resize', scheduleUpdate);
    window.addEventListener('load', scheduleUpdate);
    update();
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeNavigation);
  } else initializeNavigation();
})();

/* A decorative progress indicator; no study content is modified. */
(() => {
  const progress = document.createElement('div');
  progress.className = 'reading-progress';
  progress.setAttribute('aria-hidden', 'true');
  document.body.appendChild(progress);
  let scheduled = false;
  function update() {
    scheduled = false;
    const root = document.documentElement;
    const distance = root.scrollHeight - root.clientHeight;
    const fraction = distance > 0 ? window.scrollY / distance : 0;
    progress.style.transform = `scaleX(${Math.max(0, Math.min(1, fraction))})`;
  }
  function schedule() {
    if (!scheduled) {
      scheduled = true;
      requestAnimationFrame(update);
    }
  }
  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  window.addEventListener('load', schedule);
  document.addEventListener('toggle', schedule, true);
  if (typeof ResizeObserver !== 'undefined') {
    new ResizeObserver(schedule).observe(document.body);
  }
  update();
})();

/* Optional reading controls and an accessible figure viewer. */
(() => {
  function initializeReader() {
    const toolbar = document.createElement('div');
    toolbar.className = 'reader-toolbar';
    toolbar.setAttribute('role', 'group');
    toolbar.setAttribute('aria-label', 'Reading controls');
    const theme = document.createElement('select');
    theme.className = 'reader-theme';
    theme.setAttribute('aria-label', 'Color theme');
    for (const [value, text] of [['system', 'Theme: System'], ['light', 'Theme: Light'], ['dark', 'Theme: Dark']]) {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = text;
      theme.append(option);
    }
    const preference = window.matchMedia('(prefers-color-scheme: dark)');
    let savedTheme = 'system';
    try { savedTheme = localStorage.getItem('cml-color-theme') || 'system'; } catch {}
    theme.value = ['system', 'light', 'dark'].includes(savedTheme) ? savedTheme : 'system';
    function applyTheme() {
      const dark = theme.value === 'dark' || (theme.value === 'system' && preference.matches);
      document.documentElement.dataset.colorTheme = dark ? 'dark' : 'light';
    }
    theme.addEventListener('change', () => {
      applyTheme();
      try { localStorage.setItem('cml-color-theme', theme.value); } catch {}
    });
    preference.addEventListener('change', applyTheme);
    applyTheme();
    toolbar.append(theme);
    function button(text, description, action) {
      const element = document.createElement('button');
      element.type = 'button';
      element.textContent = text;
      element.setAttribute('aria-label', description);
      element.addEventListener('click', action);
      toolbar.append(element);
      return element;
    }
    let size = 16;
    const smaller = button('A−', 'Decrease text size', () => resize(-1));
    const larger = button('A+', 'Increase text size', () => resize(1));
    function resize(delta) {
      size = Math.max(14, Math.min(21, size + delta));
      document.body.style.setProperty('--reader-font-size', `${size}px`);
      smaller.disabled = size === 14;
      larger.disabled = size === 21;
    }
    const focus = button('Focus', 'Toggle focus mode', () => {
      const enabled = document.body.classList.toggle('reader-focus');
      focus.setAttribute('aria-pressed', String(enabled));
    });
    focus.setAttribute('aria-pressed', 'false');
    button('Top ↑', 'Return to the top of the paper', () => {
      window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
    });
    const title = document.querySelector('#title-block-header');
    if (title) title.before(toolbar);
    else document.body.prepend(toolbar);

    if (typeof HTMLDialogElement === 'undefined') return;
    const viewer = document.createElement('dialog');
    viewer.className = 'figure-viewer';
    viewer.setAttribute('aria-label', 'Expanded figure');
    const close = document.createElement('button');
    close.type = 'button';
    close.className = 'figure-viewer-close';
    close.textContent = 'Close ×';
    close.addEventListener('click', () => viewer.close());
    const expanded = document.createElement('img');
    viewer.append(close, expanded);
    document.body.append(viewer);
    viewer.addEventListener('click', event => {
      if (event.target === viewer) viewer.close();
    });
    viewer.addEventListener('close', () => { document.body.classList.remove('figure-viewer-open'); });
    document.querySelectorAll('.quarto-float-fig img, figure img').forEach(img => {
      if (img.closest('dialog') || img.dataset.viewerReady) return;
      img.dataset.viewerReady = 'true';
      const open = document.createElement('button');
      open.type = 'button';
      open.className = 'figure-expand';
      open.textContent = 'Expand figure ↗';
      open.addEventListener('click', () => {
        expanded.src = img.currentSrc || img.src;
        expanded.alt = img.alt || 'Expanded paper figure';
        viewer.showModal();
        document.body.classList.add('figure-viewer-open');
      });
      img.after(open);
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initializeReader);
  else initializeReader();
})();

/* Reference previews preserve the original links and support keyboard/touch use. */
(() => {
  function initializePreviews() {
    const panel = document.createElement('aside');
    panel.id = 'reference-preview';
    panel.className = 'reference-preview';
    panel.hidden = true;
    panel.setAttribute('role', 'region');
    panel.setAttribute('aria-label', 'Reference preview');
    const header = document.createElement('div');
    header.className = 'reference-preview-header';
    const title = document.createElement('strong');
    const close = document.createElement('button');
    close.type = 'button';
    close.textContent = '×';
    close.setAttribute('aria-label', 'Close preview');
    header.append(title, close);
    const content = document.createElement('div');
    content.className = 'reference-preview-content';
    const jump = document.createElement('a');
    jump.className = 'reference-preview-jump';
    panel.append(header, content, jump);
    document.body.append(panel);
    let active = null;
    let timer;
    let touchLink = null;
    function hide() {
      clearTimeout(timer);
      panel.hidden = true;
      if (active) active.removeAttribute('aria-describedby');
      active = null;
    }
    function scheduleHide() { timer = setTimeout(hide, 180); }
    function position(link) {
      const rect = link.getBoundingClientRect();
      const margin = 12;
      const width = panel.offsetWidth;
      const height = panel.offsetHeight;
      const left = Math.min(Math.max(margin, rect.left), Math.max(margin, innerWidth - width - margin));
      const below = rect.bottom + 10;
      const top = below + height <= innerHeight - margin ? below : Math.max(margin, rect.top - height - 10);
      panel.style.left = `${left}px`;
      panel.style.top = `${top}px`;
    }
    function show(link, target, equation) {
      clearTimeout(timer);
      if (active && active !== link) active.removeAttribute('aria-describedby');
      active = link;
      title.textContent = equation ? link.textContent.trim() : 'Reference';
      const source = equation ? (target.closest('.display-equation') || target) : target;
      const clone = source.cloneNode(true);
      clone.removeAttribute('id');
      clone.querySelectorAll('[id]').forEach(el => el.removeAttribute('id'));
      content.replaceChildren(clone);
      jump.href = link.getAttribute('href');
      jump.textContent = equation ? 'Go to equation →' : 'Go to reference →';
      panel.hidden = false;
      link.setAttribute('aria-describedby', panel.id);
      position(link);
      // If MathJax has not rendered the source yet, typeset the preview too.
      if (equation && !clone.querySelector('mjx-container') && window.MathJax?.typesetPromise) {
        window.MathJax.typesetPromise([content]).then(() => {
          if (active === link) position(link);
        }).catch(() => {});
      }
    }
    document.querySelectorAll('a[href^="#ref-"], a[href^="#eq-"]').forEach(link => {
      let target;
      try { target = document.getElementById(decodeURIComponent(link.hash.slice(1))); }
      catch { return; }
      if (!target || link.closest('#refs, #TOC, .reference-preview')) return;
      const equation = link.hash.startsWith('#eq-');
      link.addEventListener('pointerenter', event => {
        if (event.pointerType !== 'touch') show(link, target, equation);
      });
      link.addEventListener('pointerleave', scheduleHide);
      link.addEventListener('focus', () => show(link, target, equation));
      link.addEventListener('blur', scheduleHide);
      link.addEventListener('pointerdown', event => { touchLink = event.pointerType === 'touch' ? link : null; });
      link.addEventListener('click', event => {
        if (touchLink === link && link.dataset.previewTapped !== 'true') {
          event.preventDefault();
          document.querySelectorAll('[data-preview-tapped]').forEach(el => delete el.dataset.previewTapped);
          link.dataset.previewTapped = 'true';
          show(link, target, equation);
        } else hide();
      });
    });
    panel.addEventListener('pointerenter', () => clearTimeout(timer));
    panel.addEventListener('pointerleave', scheduleHide);
    panel.addEventListener('focusin', () => clearTimeout(timer));
    panel.addEventListener('focusout', event => {
      if (!panel.contains(event.relatedTarget)) scheduleHide();
    });
    close.addEventListener('click', () => { const link = active; hide(); link?.focus({ preventScroll: true }); hide(); });
    jump.addEventListener('click', hide);
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !panel.hidden) { const link = active; hide(); link?.focus({ preventScroll: true }); hide(); }
    });
    document.addEventListener('pointerdown', event => {
      if (!panel.hidden && !panel.contains(event.target) && !active?.contains(event.target)) hide();
    });
    window.addEventListener('scroll', hide, { passive: true });
    window.addEventListener('resize', hide);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initializePreviews);
  else initializePreviews();
})();

/* Unthemed Quarto captions can emit the number as plain text. */
(() => {
  function styleCaptionLabels() {
    document.querySelectorAll('figcaption, caption').forEach(caption => {
      if (caption.querySelector('.quarto-float-caption-prefix')) return;
      for (const node of Array.from(caption.childNodes)) {
        if (node.nodeType !== Node.TEXT_NODE) continue;
        const match = node.textContent.match(/^(\s*)((?:Figure|Table)\s+[\w.]+:)/u);
        if (!match) continue;
        const remainder = node.splitText(match[1].length);
        remainder.splitText(match[2].length);
        const label = document.createElement('span');
        label.className = 'quarto-float-caption-prefix';
        label.textContent = remainder.textContent;
        remainder.replaceWith(label);
        break;
      }
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', styleCaptionLabels);
  else styleCaptionLabels();
})();

/* Preserve source at build time, independently of MathJax's rendered output. */
(() => {
  function initializeEquationCopy() {
    document.querySelectorAll('.display-equation[data-latex]').forEach(equation => {
      const source = equation.dataset.latex.replace(/\s*\\tag\*?\s*\{[^{}]*\}/g, '').trim();
      if (!source) return;
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'equation-copy';
      button.textContent = 'Copy LaTeX';
      button.setAttribute('aria-label', 'Copy equation as LaTeX');
      const status = document.createElement('span');
      status.className = 'equation-copy-status';
      status.setAttribute('role', 'status');
      status.setAttribute('aria-live', 'polite');
      let timer;
      button.addEventListener('click', async () => {
        const text = `$$\n${source}\n$$`;
        let copied = false;
        try {
          await navigator.clipboard.writeText(text);
          copied = true;
        } catch {
          // Local file previews may not expose the asynchronous Clipboard API.
          const field = document.createElement('textarea');
          field.value = text;
          field.setAttribute('aria-label', 'Equation LaTeX source');
          field.style.cssText = 'position:fixed;left:-9999px;top:0';
          document.body.append(field);
          field.select();
          try { copied = document.execCommand('copy'); } catch {}
          field.remove();
          button.focus({ preventScroll: true });
        }
        clearTimeout(timer);
        button.textContent = copied ? 'Copied!' : 'Try again';
        status.textContent = copied ? 'Equation LaTeX copied.' : 'Clipboard access failed. Try again.';
        timer = setTimeout(() => { button.textContent = 'Copy LaTeX'; status.textContent = ''; }, 2000);
      });
      equation.append(button, status);
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initializeEquationCopy);
  else initializeEquationCopy();
})();
