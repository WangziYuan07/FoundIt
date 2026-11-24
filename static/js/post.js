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

  var state = { x: null, y: null, category: 'other', desk: 'e13', vb: { x: 0, y: 0, w: 1000 } };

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
    tail.setAttribute('fill', '#E0552B');
    var dot = document.createElementNS(NS, 'circle');
    dot.setAttribute('r', r);
    dot.setAttribute('fill', '#E0552B');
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

  svg.addEventListener('pointerdown', function (e) {
    drag = { sx: e.clientX, sy: e.clientY, moved: 0, vb0: { x: state.vb.x, y: state.vb.y, w: state.vb.w } };
    try { svg.setPointerCapture(e.pointerId); } catch (err) {}
  });

  svg.addEventListener('pointermove', function (e) {
    if (!drag) return;
    var dx = e.clientX - drag.sx, dy = e.clientY - drag.sy;
    drag.moved = Math.max(drag.moved, Math.hypot(dx, dy));
    if (drag.moved < 8) return;
    var box = svg.getBoundingClientRect();
    var scale = drag.vb0.w / box.width;
    state.vb.x = drag.vb0.x - dx * scale;
    state.vb.y = drag.vb0.y - dy * scale;
    var lim = 1000 - state.vb.w;
    state.vb.x = Math.max(-40, Math.min(lim + 40, state.vb.x));
    state.vb.y = Math.max(-40, Math.min(lim + 40, state.vb.y));
    applyView();
  });

  svg.addEventListener('pointerup', function (e) {
    if (!drag) return;
    var wasDrag = drag.moved >= 8;
    drag = null;
    if (wasDrag) return;
    var p = toMap(e.clientX, e.clientY);
    state.x = Math.max(0, Math.min(1000, p.x));
    state.y = Math.max(0, Math.min(1000, p.y));
    pickedEl.textContent = state.x + ', ' + state.y;
    drawPin();
  });

  svg.addEventListener('wheel', function (e) {
    e.preventDefault();
    var p = toMap(e.clientX, e.clientY);
    var factor = e.deltaY > 0 ? 1.2 : 1 / 1.2;
    var newW = Math.max(170, Math.min(1000, state.vb.w * factor));
    var ratio = newW / state.vb.w;
    state.vb.x = p.x - (p.x - state.vb.x) * ratio;
    state.vb.y = p.y - (p.y - state.vb.y) * ratio;
    state.vb.w = newW;
    applyView();
  }, { passive: false });

  /* ---------- submit ---------- */
  form.addEventListener('submit', function (e) {
    e.preventDefault();

    if (!fileInput.files || !fileInput.files.length) { alert('Add a photo of the item first.'); return; }
    if (!titleInput.value.trim()) { alert('Give the item a short name.'); titleInput.focus(); return; }
    if (state.x === null) { alert('Tap the map to mark where you found it.'); return; }

    var fd = new FormData();
    fd.append('title', titleInput.value.trim());
    fd.append('category', state.category);
    fd.append('note', noteInput.value.trim());
    fd.append('x', state.x);
    fd.append('y', state.y);
    fd.append('desk', state.desk);
    fd.append('photo', fileInput.files[0]);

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
