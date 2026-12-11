/* ===========================================================
   Studio B.E. — 演出とレンダリング
   =========================================================== */
(() => {
  'use strict';

  const $  = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const rand  = (a, b) => a + Math.random() * (b - a);
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* =========================================================
     1. データ描画
     ========================================================= */
  const STATUS = {
    released:    { en: 'released',  jp: '公開中' },
    development: { en: 'in dev',    jp: '開発中' },
    planned:     { en: 'planned',   jp: '構想中' }
  };
  const fmtDate = (s) => s.replace(/-/g, '.');
  const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  function workCard(w, i) {
    const st = STATUS[w.status] || STATUS.planned;
    const media = w.thumb
      ? `<img src="${esc(w.thumb)}" alt="${esc(w.title)}" loading="lazy">`
      : `<div class="work__noimg">NO IMAGE</div>`;
    const inner = `
      <div class="work__media">
        ${media}
        <span class="work__no">WORK ${String(i + 1).padStart(2, '0')}</span>
        <span class="work__status st-${w.status}">${st.en}</span>
        <span class="work__flash"></span>
      </div>
      <div class="work__body">
        <div class="work__meta"><span>${esc(w.year)}</span><i>/</i><span>${esc(w.genre)}</span><i>/</i><span>${esc(w.platform)}</span><i>/</i><span>${esc(st.jp)}</span></div>
        <h3 class="work__title">${esc(w.title)}</h3>
        <p class="work__en">${esc(w.titleEn)}</p>
        <p class="work__ex">${esc(w.excerpt)}</p>
        <ul class="work__tags">${(w.tags || []).map(t => `<li>${esc(t)}</li>`).join('')}</ul>
      </div>`;
    const tag = w.url ? 'a' : 'div';
    const attr = w.url ? ` href="${esc(w.url)}" target="_blank" rel="noopener" data-cursor` : '';
    return `<${tag} class="work" data-reveal style="--i:${i % 3}"${attr}>${inner}</${tag}>`;
  }

  function renderWorks() {
    $$('[data-render="works"]').forEach(el => {
      const limit = parseInt(el.dataset.limit || '99', 10);
      const items = WORKS.slice(0, limit);
      el.classList.toggle('works--solo', items.length === 1);
      el.innerHTML = items.map(workCard).join('');
    });
  }

  function renderNews() {
    $$('[data-render="news"]').forEach(el => {
      const limit = parseInt(el.dataset.limit || '99', 10);
      const full  = el.dataset.full === 'true';
      el.innerHTML = NEWS.slice(0, limit).map((n, i) => {
        const tag  = n.url ? 'a' : 'div';
        const attr = n.url ? ` href="${esc(n.url)}" target="_blank" rel="noopener" data-cursor` : '';
        return `<li class="news__i" data-reveal style="--i:${i}">
          <${tag} class="news__a"${attr}>
            <span class="news__date">${fmtDate(n.date)}</span>
            <span class="news__cat">${esc(n.category)}</span>
            <span class="news__t">${esc(n.title)}</span>
            <span class="news__arw">→</span>
          </${tag}>
          ${full && n.body ? `<p class="news__body">${esc(n.body)}</p>` : ''}
        </li>`;
      }).join('');
    });
  }

  function renderContact() {
    $$('[data-render="mail"]').forEach(el => {
      el.textContent = CONTACT.mail;
      el.setAttribute('href', 'mailto:' + CONTACT.mail);
    });
    $$('[data-render="sns"]').forEach(el => {
      el.innerHTML = CONTACT.links.map(l => `
        <li><a href="${esc(l.url)}" target="_blank" rel="noopener" data-cursor>
          <span class="sns__l">${esc(l.label)}</span>
          <span class="sns__h">${esc(l.handle)}</span>
        </a></li>`).join('');
    });
  }

  function ytId(url) {
    const m = String(url).match(/(?:youtu\.be\/|v=|\/embed\/|\/shorts\/)([A-Za-z0-9_-]{11})/);
    return m ? m[1] : null;
  }

  function renderStreams() {
    const sec = $('[data-section="streams"]');
    if (!sec) return;
    const list = typeof STREAMS !== 'undefined' ? STREAMS : [];
    if (!list.length) { sec.remove(); return; }      // 1件も無ければセクションごと消す
    const el = $('[data-render="streams"]', sec);
    el.innerHTML = list.map((s, i) => {
      const id = ytId(s.url);
      const thumb = s.thumb || (id ? `https://img.youtube.com/vi/${id}/hqdefault.jpg` : null);
      return `<a class="stream" href="${esc(s.url)}" target="_blank" rel="noopener" data-cursor data-reveal style="--i:${i % 3}">
        <span class="stream__media">
          ${thumb ? `<img src="${esc(thumb)}" alt="" loading="lazy">` : `<span class="work__noimg">NO IMAGE</span>`}
          <span class="stream__play" aria-hidden="true">▶</span>
        </span>
        <span class="stream__body">
          <span class="stream__meta">${s.date ? esc(fmtDate(s.date)) : ''}${s.date && s.work ? ' <i>/</i> ' : ''}${s.work ? esc(s.work) : ''}</span>
          <span class="stream__t">${esc(s.title)}</span>
          <span class="stream__ch">${esc(s.channel)}</span>
        </span>
      </a>`;
    }).join('');
  }

  /* =========================================================
     2. フィルムグレイン（毎フレーム生成）
     ========================================================= */
  function grain() {
    const cv = $('.fx-grain');
    if (!cv || REDUCED) return;
    const ctx = cv.getContext('2d', { alpha: true });
    const S = 160;
    cv.width = S; cv.height = S;
    cv.style.imageRendering = 'pixelated';
    const buf = ctx.createImageData(S, S);
    let frame = 0;
    (function tick() {
      if (frame++ % 2 === 0) {                 // 30fps 程度に間引き
        const d = buf.data;
        for (let i = 0; i < d.length; i += 4) {
          const v = (Math.random() * 255) | 0;
          d[i] = d[i + 1] = d[i + 2] = v;
          d[i + 3] = 26;
        }
        ctx.putImageData(buf, 0, 0);
      }
      requestAnimationFrame(tick);
    })();
  }

  /* =========================================================
     3. ヒーローのグリッチ（canvas / RGBずれ + スライス断裂）
     ========================================================= */
  function heroGlitch() {
    const fig = $('.hero__figure');
    if (!fig) return;
    const img = $('img', fig);
    if (!img) return;

    const start = () => {
      const W = img.naturalWidth, H = img.naturalHeight;
      if (!W) return;
      const cv = document.createElement('canvas');
      cv.className = 'hero__canvas';
      cv.width = W; cv.height = H;
      const ctx = cv.getContext('2d');
      fig.insertBefore(cv, img);
      img.style.display = 'none';

      // R/G/B 各チャンネルだけのレイヤーを作る
      const channel = (color) => {
        const c = document.createElement('canvas');
        c.width = W; c.height = H;
        const x = c.getContext('2d');
        x.drawImage(img, 0, 0);
        x.globalCompositeOperation = 'multiply';
        x.fillStyle = color;
        x.fillRect(0, 0, W, H);
        x.globalCompositeOperation = 'destination-in';
        x.drawImage(img, 0, 0);
        return c;
      };
      const R = channel('#ff0000'), G = channel('#00ff00'), B = channel('#0000ff');

      // チャンネル合成用の作業キャンバス
      const tmp = document.createElement('canvas');
      tmp.width = W; tmp.height = H;
      const tx = tmp.getContext('2d');

      const clean = () => { ctx.clearRect(0, 0, W, H); ctx.drawImage(img, 0, 0); };
      clean();
      if (REDUCED) return;

      const frame = (power) => {
        const o = 7 * power;
        // R/G/B を少しずらして再合成（ずれ0なら元画像と同じ = 明るくならない）
        const dx = rand(-o, o), dy = rand(-o * .3, o * .3);
        tx.globalCompositeOperation = 'source-over';
        tx.clearRect(0, 0, W, H);
        tx.globalCompositeOperation = 'lighter';
        tx.drawImage(R, dx, dy);
        tx.drawImage(G, 0, 0);
        tx.drawImage(B, -dx, -dy);
        tx.globalCompositeOperation = 'destination-in';   // 元の輪郭・ぼかしを保つ
        tx.drawImage(img, 0, 0);
        ctx.clearRect(0, 0, W, H);
        ctx.drawImage(tmp, 0, 0);

        // 横方向の断裂
        const slices = (2 + Math.random() * 4) | 0;
        for (let i = 0; i < slices; i++) {
          const sy = rand(0, H * .92), sh = rand(3, H * .07);
          ctx.drawImage(img, 0, sy, W, sh, rand(-26, 26) * power, sy, W, sh);
        }
        if (Math.random() < .4) {                       // 赤い走査ノイズ
          ctx.fillStyle = 'rgba(230,0,18,.18)';
          ctx.fillRect(0, rand(0, H), W, rand(2, 9));
        }
      };

      let raf = 0;
      const burst = (dur = 260, power = 1) => {
        const t0 = performance.now();
        cancelAnimationFrame(raf);
        fig.classList.add('is-seen');                   // 断裂の一瞬だけ闇から姿が浮かぶ
        (function run(t) {
          const p = (t - t0) / dur;
          if (p >= 1) { clean(); fig.classList.remove('is-seen'); return; }
          if (Math.random() < .82) frame(power * (1 - p * .5));
          raf = requestAnimationFrame(run);
        })(t0);
      };

      fig._burst = burst;
      const loop = () => {
        setTimeout(() => { burst(rand(160, 420), rand(.5, 1.15)); loop(); }, rand(2600, 7200));
      };
      loop();
      fig.addEventListener('pointerenter', () => burst(340, 1.3));
    };

    img.complete ? start() : img.addEventListener('load', start, { once: true });
  }

  /* =========================================================
     3b. ヒーローの伝承名ローテーション
     ========================================================= */
  // 並びは KV 動画（assets/video/kv.mp4）の順番と同じ。1国 6.4 秒
  const LEGENDS = [
    { code: 'MEX', name: 'La Llorona',  lang: 'es', place: 'MEXICO — 19.43°N 99.13°W',      gloss: '泣く女 ── 夜の川辺で、わが子を探しつづける' },
    { code: 'IRL', name: 'Bean Sídhe',  lang: 'ga', place: 'IRELAND — 53.35°N 6.26°W',      gloss: 'バンシー ── その泣き声を聞いた家から、死者が出る' },
    { code: 'GRC', name: 'Βρυκόλακας',  lang: 'el', place: 'GREECE — 37.98°N 23.73°E',      gloss: 'ヴリコラカス ── 埋めたはずの者が、戸を叩く' },
    { code: 'RUS', name: 'Баба-яга',    lang: 'ru', place: 'RUSSIA — 55.75°N 37.62°E',      gloss: 'バーバ・ヤガー ── 鶏の脚で立つ小屋に、老婆が棲む' },
    { code: 'THA', name: 'กระสือ',       lang: 'th', place: 'THAILAND — 13.75°N 100.50°E',   gloss: 'クラスー ── 臓腑を垂らした首だけが、夜を飛ぶ' },
    { code: 'IDN', name: 'Kuntilanak',  lang: 'id', place: 'INDONESIA — 6.21°S 106.85°E',   gloss: 'クンティラナック ── 白い服の女。笑い声が遠いほど、近くにいる' },
    { code: 'PHL', name: 'Manananggal', lang: 'tl', place: 'PHILIPPINES — 14.60°N 120.98°E', gloss: 'マナナンガル ── 上半身だけが、翼を広げて離れていく' },
    { code: 'KOR', name: '구미호',        lang: 'ko', place: 'KOREA — 37.57°N 126.98°E',      gloss: 'クミホ ── 九つの尾を隠して、人のふりをする' }
  ];
  const SEG = 6.4;
  const SCARE = { 1: 4.16, 3: 4.16, 5: 4.16, 7: 4.16 };   // 消灯のあと写真が近づく瞬間（国の番号: 秒）

  /* =========================================================
     3a. KV — 調査ボードを懐中電灯で照らしていく映像（Blender で作成）
         動画の再生位置から「いまどの国か」を決め、伝承名を切り替える。
         動画が再生できないとき（省電力・動きを減らす設定）は静止画 + タイマー。
     ========================================================= */
  function kv(onIndex) {
    const box = $('.kv'), v = $('.kv__video');
    if (!box || !v) return null;
    const tc = $('[data-kv-tc]', box);
    const state = { driving: false };
    if (REDUCED) { v.removeAttribute('autoplay'); v.pause(); return state; }

    v.muted = true;
    const tryPlay = () => { const p = v.play(); if (p) p.catch(() => {}); };
    tryPlay();
    document.addEventListener('visibilitychange', () => { if (!document.hidden) tryPlay(); });

    const burst = () => {
      box.classList.remove('is-burst'); void box.offsetWidth; box.classList.add('is-burst');
      setTimeout(() => box.classList.remove('is-burst'), 700);
    };
    const neg = () => {
      box.classList.add('is-neg');
      setTimeout(() => box.classList.remove('is-neg'), 90);
      setTimeout(burst, 90);
    };
    const pad = (n) => String(n).padStart(2, '0');
    let last = -1, lastLocal = 0;
    (function tick() {
      requestAnimationFrame(tick);
      if (v.paused || v.readyState < 2) return;
      state.driving = true;
      const t = v.currentTime;
      const idx = Math.floor(t / SEG) % LEGENDS.length;
      if (idx !== last) { if (last !== -1) burst(); last = idx; onIndex(idx); }
      const local = t - Math.floor(t / SEG) * SEG;
      const at = SCARE[idx];
      if (at !== undefined && lastLocal < at && local >= at) neg();
      lastLocal = local;
      if (tc) {
        const f = Math.floor(t * 25);
        tc.textContent = `00:${pad(Math.floor(f / 1500))}:${pad(Math.floor(f / 25) % 60)}:${pad(f % 25)}`;
      }
    })();
    // たまに走るノイズ
    (function noise() {
      setTimeout(() => { if (state.driving && Math.random() < .5) burst(); noise(); }, rand(5000, 11000));
    })();
    return state;
  }

  function legends() {
    const box = $('[data-legends]');
    if (!box) return;
    const nameEl = $('[data-l-name]', box), placeEl = $('[data-l-place]', box);
    const glossEl = $('[data-l-gloss]', box), noEl = $('[data-l-no]', box);
    $('[data-l-total]', box).textContent = String(LEGENDS.length).padStart(2, '0');
    let i = 0;

    // 伝承名が画面幅からはみ出すときだけ、文字を縮めて1行に収める
    const fit = () => {
      nameEl.style.fontSize = '';
      const max = (box.closest('.hero__inner') || box).clientWidth - 8, w = nameEl.scrollWidth;
      if (w > max) nameEl.style.fontSize = (parseFloat(getComputedStyle(nameEl).fontSize) * max / w) + 'px';
    };
    addEventListener('resize', fit);
    if (document.fonts) document.fonts.ready.then(fit);

    const show = (L) => {
      nameEl.textContent = L.name; nameEl.dataset.text = L.name; nameEl.lang = L.lang;
      fit();
      glossEl.textContent = L.gloss;
      noEl.textContent = String(i + 1).padStart(2, '0');
      placeEl.dataset.final = L.place;
      REDUCED ? (placeEl.textContent = L.place) : scramble(placeEl, 620);
    };

    const goTo = (n) => {
      if (n === i) return;
      i = n;
      if (REDUCED) { show(LEGENDS[i]); return; }
      // 断裂 → 消える → 次の国の名前で再び断裂（懐中電灯が次の国に届くころ）
      box.classList.add('is-swapping');
      nameEl.classList.add('is-glitching');
      setTimeout(() => nameEl.classList.add('is-out'), 160);
      setTimeout(() => {
        show(LEGENDS[i]);
        nameEl.classList.remove('is-out', 'is-glitching');
        void nameEl.offsetWidth;
        nameEl.classList.add('is-glitching');
        box.classList.remove('is-swapping');
        setTimeout(() => nameEl.classList.remove('is-glitching'), 340);
      }, 820);
    };

    const K = kv(goTo);
    // 動画が動いていないときだけ、タイマーで回す
    setInterval(() => { if (!K || !K.driving) goTo((i + 1) % LEGENDS.length); }, REDUCED ? 8000 : SEG * 1000);
  }

  /* =========================================================
     4. 文字スクランブル
     ========================================================= */
  const GLYPHS = 'アイウエオカキクケコサシスセソタチツテトナニヌネノ█▓▒░#%&*+=<>/\\';
  function scramble(el, dur = 780) {
    const text = el.dataset.final || el.textContent;
    el.dataset.final = text;
    const t0 = performance.now();
    (function run(t) {
      const p = clamp((t - t0) / dur, 0, 1);
      const shown = Math.floor(text.length * p);
      let out = '';
      for (let i = 0; i < text.length; i++) {
        const c = text[i];
        if (c === ' ') { out += ' '; continue; }
        out += i < shown ? c : GLYPHS[(Math.random() * GLYPHS.length) | 0];
      }
      el.textContent = out;
      if (p < 1) requestAnimationFrame(run); else el.textContent = text;
    })(t0);
  }

  /* =========================================================
     5. スクロール連動（出現 / 進捗 / マーキー速度）
     ========================================================= */
  let velocity = 0, lastY = window.scrollY;

  function reveal() {
    const io = new IntersectionObserver((es) => {
      es.forEach(e => {
        if (!e.isIntersecting) return;
        e.target.classList.add('is-in');
        $$('[data-scramble]', e.target).forEach((s, i) => setTimeout(() => scramble(s), i * 90));
        if (e.target.matches('[data-scramble]')) scramble(e.target);
        io.unobserve(e.target);
      });
    }, { rootMargin: '0px 0px -12% 0px', threshold: .12 });
    $$('[data-reveal], .sec, [data-scramble]').forEach(el => io.observe(el));
  }

  function scrollFx() {
    const head = $('.head'), bar = $('.rail__line i'), pct = $('[data-progress]');
    const onScroll = () => {
      const y = window.scrollY;
      velocity = y - lastY; lastY = y;
      head && head.classList.toggle('is-stuck', y > 40);
      const max = document.documentElement.scrollHeight - innerHeight;
      const p = max > 0 ? clamp(y / max, 0, 1) : 0;
      if (bar) bar.style.height = (p * 100) + '%';
      if (pct) pct.textContent = String(Math.round(p * 100)).padStart(3, '0');
    };
    addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  function marquees() {
    $$('.marquee__row').forEach((row) => {
      const dir = row.dataset.dir === 'right' ? 1 : -1;
      const base = parseFloat(row.dataset.speed || '.55');
      row.innerHTML += row.innerHTML;               // 継ぎ目なくループ
      let x = 0, w = row.scrollWidth / 2;
      addEventListener('resize', () => { w = row.scrollWidth / 2; });
      (function tick() {
        const boost = REDUCED ? 0 : clamp(Math.abs(velocity) * .12, 0, 7);
        x += dir * (base + boost);
        if (dir < 0 && x <= -w) x += w;
        if (dir > 0 && x >= 0)  x -= w;
        row.style.transform = `translate3d(${x}px,0,0)`;
        requestAnimationFrame(tick);
      })();
    });
  }

  /* =========================================================
     6. カーソル / スポットライト
     ========================================================= */
  function cursor() {
    if (matchMedia('(pointer: coarse)').matches) return;
    const ring = $('.cursor'), dot = $('.cursor-dot');
    if (!ring) return;
    let mx = innerWidth / 2, my = innerHeight / 2, rx = mx, ry = my;
    addEventListener('pointermove', (e) => {
      mx = e.clientX; my = e.clientY;
      dot.style.transform = `translate3d(${mx}px,${my}px,0)`;
      const spot = $('.hero__spot');
      if (spot) {
        const r = spot.parentElement.getBoundingClientRect();
        spot.style.left = (mx - r.left) + 'px';
        spot.style.top  = (my - r.top) + 'px';
      }
    }, { passive: true });
    (function tick() {
      rx += (mx - rx) * .18; ry += (my - ry) * .18;
      ring.style.transform = `translate3d(${rx}px,${ry}px,0)`;
      requestAnimationFrame(tick);
    })();
    const hot = 'a, button, [data-cursor], .work, .creed__i';
    addEventListener('pointerover', e => { if (e.target.closest(hot)) ring.classList.add('is-hover'); });
    addEventListener('pointerout',  e => { if (e.target.closest(hot)) ring.classList.remove('is-hover'); });
  }

  /* =========================================================
     7. メニュー / ページ遷移 / 不定期のちらつき
     ========================================================= */
  function menu() {
    const b = $('.burger'), d = $('.drawer');
    if (!b || !d) return;
    b.addEventListener('click', () => {
      const open = d.classList.toggle('is-open');
      b.classList.toggle('is-open', open);
      b.setAttribute('aria-expanded', String(open));
      document.body.classList.toggle('is-locked', open);
    });
    $$('a', d).forEach(a => a.addEventListener('click', () => {
      d.classList.remove('is-open'); b.classList.remove('is-open');
      document.body.classList.remove('is-locked');
    }));
  }

  function transitions() {
    const veil = $('.veil');
    if (!veil || REDUCED) return;
    document.addEventListener('click', (e) => {
      const a = e.target.closest('a[href]');
      if (!a) return;
      const href = a.getAttribute('href');
      if (!href || a.target === '_blank' || href.startsWith('#') ||
          href.startsWith('mailto:') || href.startsWith('http')) return;
      e.preventDefault();
      veil.classList.add('is-in');
      setTimeout(() => { location.href = href; }, 460);
    });
  }

  function flicker() {
    if (REDUCED) return;
    const go = () => {
      setTimeout(() => {
        document.body.classList.add('is-flicker');
        setTimeout(() => document.body.classList.remove('is-flicker'), 240);
        go();
      }, rand(7000, 17000));
    };
    go();
  }

  /* =========================================================
     7b. お問い合わせフォーム（Formspree）
     ========================================================= */
  function forms() {
    const tabs = $$('.fmtab');
    tabs.forEach(tab => tab.addEventListener('click', () => {
      tabs.forEach(t => {
        const on = t === tab;
        t.setAttribute('aria-selected', String(on));
        const panel = $(`[data-panel="${t.dataset.tab}"]`);
        if (panel) panel.hidden = !on;
      });
    }));

    // URL に #sponsor が付いていればスポンサー側を開く
    if (location.hash === '#sponsor') {
      const t = $('.fmtab[data-tab="sponsor"]');
      if (t) t.click();
    }

    $$('.fmform').forEach(form => {
      const kind   = form.dataset.form;
      const msg    = $('.fmmsg', form);
      const btn    = $('.fmsubmit', form);
      const label  = $('span', btn);
      const orig   = label.textContent;

      const show = (ok, text) => {
        msg.className = 'fmmsg is-on ' + (ok ? 'is-ok' : 'is-ng');
        msg.textContent = text;
      };

      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!form.reportValidity()) return;

        const cfg = typeof FORMS !== 'undefined' ? FORMS : {};
        const endpoint = (kind === 'sponsor' && cfg.sponsor) ? cfg.sponsor : cfg.general;
        if (!endpoint) {
          show(false, '送信先が未設定です。assets/js/data.js の FORMS に Formspree の URL を入れてください。');
          return;
        }

        btn.disabled = true;
        label.textContent = '送信中…';
        msg.className = 'fmmsg';

        const data = new FormData(form);
        data.append('_subject', kind === 'sponsor'
          ? '【Studio B.E.】スポンサー・協賛のご相談'
          : '【Studio B.E.】お問い合わせ');

        try {
          const res = await fetch(endpoint, {
            method: 'POST',
            body: data,
            headers: { Accept: 'application/json' }
          });
          if (res.ok) {
            form.reset();
            show(true, 'お問い合わせを受け付けました。数日以内にご返信します。届かない場合は迷惑メールフォルダもご確認ください。');
          } else {
            const j = await res.json().catch(() => ({}));
            const detail = (j.errors || []).map(x => x.message).join(' / ');
            show(false, '送信できませんでした。' + (detail || 'お手数ですが info@blackelephantstudio.com へ直接ご連絡ください。'));
          }
        } catch (err) {
          show(false, '通信に失敗しました。電波状況をご確認のうえ、もう一度お試しください。');
        } finally {
          btn.disabled = false;
          label.textContent = orig;
        }
      });
    });
  }

  /* =========================================================
     8. ローダー
     ========================================================= */
  function loader() {
    const el = $('.loader');
    if (!el) return;
    const finish = () => {
      document.body.classList.remove('is-locked');
      const fig = $('.hero__figure');
      if (fig && fig._burst) fig._burst(560, 1.3);
      $$('.hero [data-glitch]').forEach((g, i) => setTimeout(() => {
        g.classList.add('is-glitching');
        setTimeout(() => g.classList.remove('is-glitching'), 340);
      }, 120 + i * 130));
    };
    if (REDUCED) { el.remove(); finish(); return; }
    document.body.classList.add('is-locked');

    const cv      = $('.loader__arc', el);
    const numEl   = $('.loader__num span', el);
    const numWrap = $('.loader__num', el);
    const dots    = $('.loader__dots', el);
    const word    = $('.loader__word', el);
    const state   = $('.loader__state', el);
    const ctx = cv.getContext('2d');
    const CX = cv.width / 2, CY = cv.height / 2, Rr = cv.width * .40;
    // レーダー: 掃引しながら世界のどこかの「信号」を拾っていく
    const blips = [];
    const coEl = $('.loader__sub', el);
    let shown = 0, target = 0, done = false, sweep = -Math.PI / 2, lastT = performance.now();

    const draw = () => {
      const now = performance.now(), dt = Math.min(64, now - lastT); lastT = now;
      ctx.clearRect(0, 0, cv.width, cv.height);
      const p = shown / 100;
      sweep += dt * .0042;

      // 目盛り
      for (let k = 0; k < 72; k++) {
        const a = k / 72 * Math.PI * 2, long = k % 6 === 0;
        ctx.strokeStyle = long ? 'rgba(234,231,224,.32)' : 'rgba(234,231,224,.12)';
        ctx.lineWidth = long ? 2 : 1.4;
        ctx.beginPath();
        ctx.moveTo(CX + Math.cos(a) * (Rr + 10), CY + Math.sin(a) * (Rr + 10));
        ctx.lineTo(CX + Math.cos(a) * (Rr + (long ? 26 : 18)), CY + Math.sin(a) * (Rr + (long ? 26 : 18)));
        ctx.stroke();
      }
      // 同心円
      ctx.strokeStyle = 'rgba(234,231,224,.08)'; ctx.lineWidth = 1.4;
      [1, .72, .44].forEach(f => { ctx.beginPath(); ctx.arc(CX, CY, Rr * f, 0, Math.PI * 2); ctx.stroke(); });

      // 掃引の扇
      for (let k = 0; k < 28; k++) {
        const a0 = sweep - k * .02;
        ctx.fillStyle = `rgba(230,0,18,${.22 * (1 - k / 28)})`;
        ctx.beginPath(); ctx.moveTo(CX, CY); ctx.arc(CX, CY, Rr, a0 - .02, a0); ctx.closePath(); ctx.fill();
      }
      ctx.strokeStyle = 'rgba(255,60,60,.95)'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(CX, CY); ctx.lineTo(CX + Math.cos(sweep) * Rr, CY + Math.sin(sweep) * Rr); ctx.stroke();

      // 進み具合（外周の赤い弧）
      ctx.strokeStyle = 'rgba(230,0,18,.95)'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(CX, CY, Rr + 4, -Math.PI / 2, -Math.PI / 2 + p * Math.PI * 2); ctx.stroke();

      // 拾った信号
      if (!done && Math.random() < .09) {
        const a = sweep - rand(0, .1), r = rand(.5, .96) * Rr;
        blips.push({ x: CX + Math.cos(a) * r, y: CY + Math.sin(a) * r, t: now });
        const lat = rand(-60, 70), lon = rand(-180, 180);
        coEl.textContent = `${Math.abs(lat).toFixed(2)}°${lat >= 0 ? 'N' : 'S'}  ${Math.abs(lon).toFixed(2)}°${lon >= 0 ? 'E' : 'W'}`;
      }
      for (let k = blips.length - 1; k >= 0; k--) {
        const b = blips[k], age = (now - b.t) / 1400;
        if (age >= 1) { blips.splice(k, 1); continue; }
        ctx.fillStyle = `rgba(230,0,18,${1 - age})`;
        ctx.beginPath(); ctx.arc(b.x, b.y, 4 + age * 3, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = `rgba(230,0,18,${(1 - age) * .6})`; ctx.lineWidth = 1.2;
        ctx.beginPath(); ctx.arc(b.x, b.y, 6 + age * 26, 0, Math.PI * 2); ctx.stroke();
      }
      if (shown >= 100 && !done) {
        done = true;
        const L = LEGENDS[0];
        coEl.textContent = `${L.place.split(' — ')[0]}  ${L.place.split(' — ')[1]}`;
      }
    };

    // 不規則に進み、途中で一度止まる
    const steps = [18, 34, 41, 58, 66, 66, 67, 79, 92, 97, 100];
    let si = 0;
    (function advance() {
      if (si >= steps.length) return;
      const next = steps[si++];
      target = next;
      setTimeout(advance, next === 66 ? rand(400, 620) : rand(95, 230));
    })();

    let dotN = 0;
    const dotT = setInterval(() => { dotN = (dotN + 1) % 4; dots.textContent = '.'.repeat(dotN); }, 260);

    // 終了処理は描画ループの経過時間で進める
    const flash = $('.loader__flash', el);
    let doneAt = 0, didFlash = false, didOut = false, closed = false;

    // 保険：rAF が回らない環境（バックグラウンドタブ等）でも必ず閉じる
    const forceClose = () => {
      if (closed) return;
      closed = true;
      clearInterval(dotT);
      el.classList.add('is-out');
      finish();
      setTimeout(() => el.remove(), 900);
    };
    setTimeout(forceClose, 6500);

    (function tick(now) {
      shown += (target - shown) * .17;
      if (target - shown < .4) shown = target;
      numEl.textContent = Math.random() < .06
        ? String((Math.random() * 1000) | 0).padStart(3, '0')
        : String(Math.floor(shown)).padStart(3, '0');
      if (Math.random() < .012) {
        word.classList.add('is-glitching');
        setTimeout(() => word.classList.remove('is-glitching'), 320);
      }
      draw();

      if (shown >= 100) {
        if (!doneAt) {
          doneAt = now;
          dots.textContent = '';
          numWrap.classList.add('is-full');
          state.textContent = 'SIGNAL LOCKED';
        }
        const t = now - doneAt;
        if (!didFlash && t > 360) { didFlash = true; flash.classList.add('is-on'); }
        if (!didOut  && t > 540) { didOut = true; forceClose(); }
        if (t > 1600) { el.remove(); return; }
      }
      requestAnimationFrame(tick);
    })(performance.now());
  }

  /* =========================================================
     9. 見出しの不定期グリッチ
     ========================================================= */
  function titleGlitch() {
    if (REDUCED) return;
    const list = $$('[data-glitch]');
    if (!list.length) return;
    (function go() {
      setTimeout(() => {
        const el = list[(Math.random() * list.length) | 0];
        el.classList.add('is-glitching');
        setTimeout(() => el.classList.remove('is-glitching'), 340);
        go();
      }, rand(2200, 6500));
    })();
  }

  /* =========================================================
     init
     ========================================================= */
  const init = () => {
    if (typeof WORKS !== 'undefined') renderWorks();
    if (typeof NEWS  !== 'undefined') renderNews();
    if (typeof CONTACT !== 'undefined') renderContact();
    renderStreams();
    // 非表示になったセクションを飛ばして 01, 02… を振り直す
    let n = 0;
    $$('main .sec-num').forEach(el => {
      if (/^\d+$/.test(el.textContent.trim())) el.textContent = String(++n).padStart(2, '0');
    });
    grain(); heroGlitch(); legends(); reveal(); scrollFx(); marquees();
    cursor(); menu(); transitions(); flicker(); titleGlitch(); forms(); loader();
    $$('[data-year]').forEach(e => e.textContent = new Date().getFullYear());
  };
  document.readyState === 'loading'
    ? document.addEventListener('DOMContentLoaded', init)
    : init();
})();
