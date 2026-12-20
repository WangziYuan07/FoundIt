/* Post page: preview the photo, tap the mini map, choose a desk, submit. */
(function () {
  'use strict';

  var NS = 'http://www.w3.org/2000/svg';
  var svg = document.getElementById('campus');
  var pinsG = document.getElementById('pins');
  var fileInput = document.getElementById('photo');
  var drop = document.getElementById('drop');
  var dropText = document.getElementById('dropText');
  var preview = document.getElementById('preview');
  var titleInput = document.getElementById('title');
  var noteInput = document.getElementById('note');
  var pickedEl = document.getElementById('picked');
  var catChips = document.getElementById('catChips');
  var deskGrid = document.getElementById('deskGrid');
  var form = document.getElementById('postForm');
  var submitBtn = document.getElementById('submitBtn');
  var kindSwitch = document.getElementById('kindSwitch');

  var state = { x: null, y: null, category: 'other', desk: 'e13', vb: { x: 0, y: 0, w: 1000 } };
  var kind = document.body.getAttribute('data-kind') || 'found';

  /* ---------- found / lost switch ---------- */
  function setKind(k) {
    if (k !== 'found' && k !== 'lost') return;
    kind = k;
    document.body.setAttribute('data-kind', k);
    if (kindSwitch) {
      kindSwitch.querySelectorAll('.kindtab').forEach(function (b) {
        var on = b.dataset.kind === k;
        b.classList.toggle('active', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    }
    document.title = (k === 'lost' ? 'Report a lost item' : 'Report a found item') + ' · FoundIt';
    if (k === 'lost') fileInput.removeAttribute('capture');
    else fileInput.setAttribute('capture', 'environment');
  }

  if (kindSwitch) {
    kindSwitch.addEventListener('click', function (e) {
      var b = e.target.closest('.kindtab');
      if (b) setKind(b.dataset.kind);
    });
  }

  /* ---------- photo ---------- */
  drop.addEventListener('click', function (e) {
    if (fileInput.files && fileInput.files.length) { /* let it open again */ }
  });

  fileInput.addEventListener('change', function () {
    var f = fileInput.files && fileInput.files[0];
    if (!f) return;
    if (!/^image\//.test(f.type)) { alert('That is not an image.'); fileInput.value = ''; return; }
    if (f.size > 8 * 1024 * 1024) { alert('That photo is over 8 MB.'); fileInput.value = ''; return; }
    var url = URL.createObjectURL(f);
    preview.src = url;
    preview.classList.remove('hidden');
    dropText.classList.add('hidden');
    drop.classList.add('has');
    if (!titleInput.value) titleInput.focus();
  });

  /* ---------- category / desk ---------- */
  catChips.addEventListener('click', function (e) {
    var b = e.target.closest('.chip'); if (!b) return;
    state.category = b.dataset.cat;
    catChips.querySelectorAll('.chip').forEach(function (c) { c.classList.toggle('active', c === b); });
  });

  deskGrid.addEventListener('click', function (e) {
    var b = e.target.closest('.deskopt'); if (!b) return;
    state.desk = b.dataset.desk;
    deskGrid.querySelectorAll('.deskopt').forEach(function (c) { c.classList.toggle('active', c === b); });
  });

  /* ---------- mini map ---------- */
  function applyView() {
    svg.setAttribute('viewBox', state.vb.x + ' ' + state.vb.y + ' ' + state.vb.w + ' ' + state.vb.w);
    svg.classList.toggle('zoomed', state.vb.w < 600);
    drawPin();
  }

  function drawPin() {
    pinsG.textContent = '';
    if (state.x === null) return;
    var k = state.vb.w / 1000;
    var r = 11 * k;
    var g = document.createElementNS(NS, 'g');
    g.setAttribute('transform', 'translate(' + state.x + ',' + state.y + ')');
    var tail = document.createElementNS(NS, 'path');
    tail.setAttribute('d', 'M0,' + (r * 2.05) + ' L' + (-r * 0.95) + ',' + (r * 0.5) +
      ' L' + (r * 0.95) + ',' + (r * 0.5) + ' Z');
    tail.setAttribute('fill', '#F08F04');
    var dot = document.createElementNS(NS, 'circle');
    dot.setAttribute('r', r);
    dot.setAttribute('fill', '#F08F04');
    dot.setAttribute('stroke', '#fff');
    dot.setAttribute('stroke-width', (2.2 * k));
    g.appendChild(tail); g.appendChild(dot);
    pinsG.appendChild(g);
  }

  function toMap(clientX, clientY) {
    var p = svg.createSVGPoint();
    p.x = clientX; p.y = clientY;
    var q = p.matrixTransform(svg.getScreenCTM().inverse());
    return { x: Math.round(q.x), y: Math.round(q.y) };
  }

  var drag = null;
  var pointers = new Map();      /* pointerId -> {x, y}，用来认双指 */
  var pinch = null;
  var MIN_W = 170;
  var MAX_W = 1000;

  /* 放大后别把画布拖到看不见的地方 */
  function clampView() {
    var lim = MAX_W - state.vb.w;
    state.vb.x = Math.max(-40, Math.min(lim + 40, state.vb.x));
    state.vb.y = Math.max(-40, Math.min(lim + 40, state.vb.y));
  }

  function zoomAt(clientX, clientY, factor) {
    var p = toMap(clientX, clientY);
    var newW = Math.max(MIN_W, Math.min(MAX_W, state.vb.w * factor));
    var ratio = newW / state.vb.w;
    state.vb.x = p.x - (p.x - state.vb.x) * ratio;
    state.vb.y = p.y - (p.y - state.vb.y) * ratio;
    state.vb.w = newW;
    clampView();
    applyView();
  }

  svg.addEventListener('pointerdown', function (e) {
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    try { svg.setPointerCapture(e.pointerId); } catch (err) {}

    if (pointers.size === 1) {
      drag = { sx: e.clientX, sy: e.clientY, moved: 0, vb0: { x: state.vb.x, y: state.vb.y, w: state.vb.w } };
      pinch = null;
    } else if (pointers.size === 2) {
      /* 第二根指头按下：转成捏合，这一下不算选点 */
      drag = null;
      var pts = Array.from(pointers.values());
      var cx = (pts[0].x + pts[1].x) / 2;
      var cy = (pts[0].y + pts[1].y) / 2;
      pinch = {
        dist: Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y),
        anchor: toMap(cx, cy),
        vb0: { x: state.vb.x, y: state.vb.y, w: state.vb.w }
      };
    }
  });

  svg.addEventListener('pointermove', function (e) {
    if (pointers.has(e.pointerId)) pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

    if (pinch && pointers.size >= 2) {
      var list = Array.from(pointers.values());
      var d = Math.hypot(list[0].x - list[1].x, list[0].y - list[1].y);
      if (pinch.dist < 12 || d < 12) return;
      var w = Math.max(MIN_W, Math.min(MAX_W, pinch.vb0.w * (pinch.dist / d)));
      var k = w / pinch.vb0.w;
      state.vb.x = pinch.anchor.x - (pinch.anchor.x - pinch.vb0.x) * k;
      state.vb.y = pinch.anchor.y - (pinch.anchor.y - pinch.vb0.y) * k;
      state.vb.w = w;
      clampView();
      applyView();
      return;
    }

    if (!drag) return;
    var dx = e.clientX - drag.sx, dy = e.clientY - drag.sy;
    drag.moved = Math.max(drag.moved, Math.hypot(dx, dy));
    if (drag.moved < 8) return;
    var box = svg.getBoundingClientRect();
    var scale = drag.vb0.w / box.width;
    state.vb.x = drag.vb0.x - dx * scale;
    state.vb.y = drag.vb0.y - dy * scale;
    clampView();
    applyView();
  });

  function endPointer(e) {
    pointers.delete(e.pointerId);
    if (pointers.size < 2) pinch = null;
    if (pointers.size === 0) {
      if (!drag) return;
      var wasDrag = drag.moved >= 8;
      drag = null;
      if (wasDrag) return;
      var p = toMap(e.clientX, e.clientY);
      state.x = Math.max(0, Math.min(1000, p.x));
      state.y = Math.max(0, Math.min(1000, p.y));
      pickedEl.textContent = state.x + ', ' + state.y;
      drawPin();
    } else {
      drag = null;
    }
  }

  svg.addEventListener('pointerup', endPointer);
  svg.addEventListener('pointercancel', function (e) {
    pointers.delete(e.pointerId);
    pinch = null;
    drag = null;
  });

  svg.addEventListener('wheel', function (e) {
    e.preventDefault();
    zoomAt(e.clientX, e.clientY, e.deltaY > 0 ? 1.2 : 1 / 1.2);
  }, { passive: false });

  /* 小图上没有滚轮也没有双指时，用按钮缩放 */
  var zin = document.getElementById('zin');
  var zout = document.getElementById('zout');
  var zreset = document.getElementById('zreset');
  if (zin) zin.addEventListener('click', function () {
    var r = svg.getBoundingClientRect();
    zoomAt(r.left + r.width / 2, r.top + r.height / 2, 1 / 1.6);
  });
  if (zout) zout.addEventListener('click', function () {
    var r = svg.getBoundingClientRect();
    zoomAt(r.left + r.width / 2, r.top + r.height / 2, 1.6);
  });
  if (zreset) zreset.addEventListener('click', function () {
    state.vb = { x: 0, y: 0, w: MAX_W };
    applyView();
  });

  /* ---------- submit ---------- */
  form.addEventListener('submit', function (e) {
    e.preventDefault();

    if (kind !== 'lost' && (!fileInput.files || !fileInput.files.length)) {
      alert('Add a photo of the item first.'); return;
    }
    if (!titleInput.value.trim()) { alert('Give the item a short name.'); titleInput.focus(); return; }
    if (state.x === null) {
      alert(kind === 'lost' ? 'Tap the map to mark where you lost it.'
                            : 'Tap the map to mark where you found it.');
      return;
    }

    var fd = new FormData();
    fd.append('kind', kind);
    fd.append('title', titleInput.value.trim());
    fd.append('category', state.category);
    fd.append('note', noteInput.value.trim());
    fd.append('x', state.x);
    fd.append('y', state.y);
    if (kind === 'found') fd.append('desk', state.desk);
    if (fileInput.files && fileInput.files.length) fd.append('photo', fileInput.files[0]);

    submitBtn.disabled = true;
    submitBtn.textContent = 'Posting…';

    fetch('/api/items', { method: 'POST', body: fd })
      .then(function (r) { return r.json().then(function (j) { return { s: r.status, j: j }; }); })
      .then(function (res) {
        if (!res.j.ok) {
          alert(res.j.error || 'Could not post that.');
          submitBtn.disabled = false;
          submitBtn.textContent = 'Post this pin';
          return;
        }
        document.getElementById('codeBox').textContent = res.j.code;
        document.getElementById('itemLink').href = res.j.url;
        document.getElementById('formWrap').classList.add('hidden');
        var done = document.getElementById('doneWrap');
        done.classList.remove('hidden');
        window.scrollTo(0, 0);
      })
      .catch(function () {
        alert('Network problem. Is the server still running?');
        submitBtn.disabled = false;
        submitBtn.textContent = 'Post this pin';
      });
  });

  applyView();
})();
