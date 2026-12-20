/* FoundIt map: inline SVG, tap to inspect, drag to pan, zoom to a building.
   No map API, no tiles, no network. Coordinates live in 0..1000. */
(function () {
  'use strict';

  var NS = 'http://www.w3.org/2000/svg';
  var svg = document.getElementById('campus');
  var pinsG = document.getElementById('pins');
  var sheet = document.getElementById('sheet');
  var sheetBody = document.getElementById('sheetBody');
  var chipBar = document.getElementById('chips');
  var clearDesk = document.getElementById('clearDesk');
  var countEl = document.getElementById('count');
  var toastEl = document.getElementById('toast');

  var ALL = [];
  try { ALL = JSON.parse(document.getElementById('pins-data').textContent) || []; } catch (e) { ALL = []; }

  var items = ALL.slice();
  var filter = { cat: 'all', desk: 'all' };
  var vb = { x: 0, y: 0, w: 1000, h: 1000 };
  var selectedId = null;
  var dragging = null;

  var CAT_LABEL = {};
  (window.CATEGORIES || []).forEach(function (c) { CAT_LABEL[c[0]] = c[1]; });
  var DESK = {};
  (window.DESKS || []).forEach(function (d) { DESK[d.id] = d; });

  /* ---------------- helpers ---------------- */

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }

  function clientToMap(clientX, clientY, matrix) {
    var p = svg.createSVGPoint();
    p.x = clientX; p.y = clientY;
    var m = matrix || svg.getScreenCTM();
    var q = p.matrixTransform(m.inverse());
    return { x: q.x, y: q.y };
  }

  function applyViewBox() {
    svg.setAttribute('viewBox', vb.x + ' ' + vb.y + ' ' + vb.w + ' ' + vb.h);
    svg.classList.toggle('zoomed', vb.w < 600);
    renderPins();
  }

  function clampView() {
    vb.w = clamp(vb.w, 170, 1000);
    vb.h = vb.w;
    vb.x = clamp(vb.x, -40, 1000 - vb.w + 40);
    vb.y = clamp(vb.y, -40, 1000 - vb.h + 40);
  }

  function tweenTo(target, ms) {
    ms = ms || 280;
    var from = { x: vb.x, y: vb.y, w: vb.w };
    var t0 = performance.now();
    function step(t) {
      var k = Math.min(1, (t - t0) / ms);
      var e = 1 - Math.pow(1 - k, 3);
      vb.x = from.x + (target.x - from.x) * e;
      vb.y = from.y + (target.y - from.y) * e;
      vb.w = from.w + (target.w - from.w) * e;
      vb.h = vb.w;
      applyViewBox();
      if (k < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function zoomAt(point, factor) {
    var newW = clamp(vb.w * factor, 170, 1000);
    var ratio = newW / vb.w;
    vb.x = point.x - (point.x - vb.x) * ratio;
    vb.y = point.y - (point.y - vb.y) * ratio;
    vb.w = newW; vb.h = newW;
    clampView();
    applyViewBox();
  }

  function zoomToBox(bbox, pad) {
    pad = pad == null ? 1.55 : pad;
    var cx = bbox.x + bbox.width / 2;
    var cy = bbox.y + bbox.height / 2;
    var w = Math.max(bbox.width, bbox.height) * pad;
    var target = { x: cx - w / 2, y: cy - w / 2, w: w };
    vb = target;
    clampView();
    tweenTo(vb);
  }

  function fmtWhen(iso) {
    if (!iso) return 'unknown';
    var d = new Date(iso.replace(' ', 'T'));
    if (isNaN(d)) return iso;
    var months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    var hh = String(d.getHours()).padStart(2, '0');
    var mm = String(d.getMinutes()).padStart(2, '0');
    return hh + ':' + mm + ', ' + d.getDate() + ' ' + months[d.getMonth()];
  }

  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastEl._t);
    toastEl._t = setTimeout(function () { toastEl.classList.remove('show'); }, 2200);
  }

  /* ---------------- pins ---------------- */

  function renderPins() {
    var k = vb.w / 1000;         /* one user unit is k screen-ish */
    var r = 9.5 * k;
    pinsG.textContent = '';
    items.forEach(function (it) {
      var lost = it.kind === 'lost';
      var g = document.createElementNS(NS, 'g');
      g.setAttribute('class', 'pin' + (lost ? ' lost' : '') + (it.id === selectedId ? ' sel' : ''));
      g.setAttribute('transform', 'translate(' + it.x + ',' + it.y + ')');
      g.setAttribute('role', 'button');
      g.setAttribute('tabindex', '0');
      g.setAttribute('aria-label', it.title + (lost ? ', lost item'
        : ', waiting at ' + (it.desk_name || it.desk)));

      var ring = document.createElementNS(NS, 'circle');
      ring.setAttribute('class', 'ring');
      ring.setAttribute('r', (r * 2.1).toFixed(2));
      ring.setAttribute('stroke-width', (2.2 * k).toFixed(2));

      var tail = document.createElementNS(NS, 'path');
      var tr = r * 0.95;
      tail.setAttribute('d', 'M0,' + (r * 2.05).toFixed(2) +
        ' L' + (-tr).toFixed(2) + ',' + (r * 0.5).toFixed(2) +
        ' L' + tr.toFixed(2) + ',' + (r * 0.5).toFixed(2) + ' Z');
      tail.setAttribute('fill', it.id === selectedId ? '#014A8F'
        : (lost ? '#014A8F' : '#F08F04'));

      var dot = document.createElementNS(NS, 'circle');
      dot.setAttribute('r', r.toFixed(2));
      dot.setAttribute('stroke-width', (2.2 * k).toFixed(2));

      g.appendChild(ring); g.appendChild(tail); g.appendChild(dot);
      g.addEventListener('click', function (e) { e.stopPropagation(); openItem(it); });
      g.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openItem(it); }
      });
      pinsG.appendChild(g);
    });
  }

  /* ---------------- item sheet ---------------- */

  function openItem(it) {
    selectedId = it.id;
    renderPins();
    var lost = it.kind === 'lost';
    var desk = DESK[it.desk] || { name: it.desk_name, open: '' };
    var photo = it.photo
      ? '<img class="photo" src="' + it.photo + '" alt="">'
      : '<div class="ph">' + (it.photo_hidden ? 'photo kept<br>private' : 'no photo') + '</div>';

    sheetBody.innerHTML =
      '<div class="row">' + photo +
        '<div style="min-width:0">' +
          '<h3>' + esc(it.title) + '</h3>' +
          '<div class="meta">' + (CAT_LABEL[it.category] || it.category) +
            ' · ' + (lost ? 'lost ' : 'found ') + fmtWhen(it.found_at) + '</div>' +
        '</div>' +
      '</div>' +
      (lost ? '' :
        '<div class="deskbox"><div class="k">Waiting at</div>' +
          '<div class="v">' + esc(desk.name || it.desk_name) +
          (desk.open ? ' · open ' + desk.open : '') + '</div></div>') +
      (it.note ? '<div class="note">' + esc(it.note) + '</div>' : '') +
      '<div class="actions">' +
        '<a class="btn primary grow" href="/item/' + it.id + '">Open item page</a>' +
        (window.ADMIN
          ? '<button class="btn danger" id="takeDownBtn">Take down</button>'
          : '<button class="btn ghost danger" id="reportBtn">Report</button>') +
      '</div>';

    sheet.classList.add('open');

    var down = document.getElementById('takeDownBtn');
    if (down) {
      down.addEventListener('click', function () {
        if (!confirm('Take this pin down? The record stays in the log.')) return;
        down.disabled = true;
        fetch('/api/admin/remove/' + it.id + '?key=' + encodeURIComponent(window.ADMIN_KEY),
              { method: 'POST' })
          .then(function (r) { return r.json(); })
          .then(function (res) {
            if (!res.ok) { toast(res.error || 'That did not work.'); down.disabled = false; return; }
            items = items.filter(function (x) { return x.id !== it.id; });
            selectedId = null;
            closeSheet();
            renderPins();
            countEl.textContent = items.length;
            toast('Pin removed. The row is still in the log.');
          })
          .catch(function () { toast('Network problem.'); down.disabled = false; });
      });
    }

    var btn = document.getElementById('reportBtn');
    if (btn) {
      btn.addEventListener('click', function () {
        fetch('/api/items/' + it.id + '/report', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ reason: 'reported from map' })
        }).then(function (r) { return r.json(); }).then(function (res) {
          if (res.ok) { toast('Reported. Two staff will look at it.'); }
          else { toast('Could not report that pin.'); }
        }).catch(function () { toast('Network problem.'); });
      });
    }
  }

  function closeSheet() {
    sheet.classList.remove('open');
    selectedId = null;
    renderPins();
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  /* ---------------- filtering ---------------- */

  function applyFilter() {
    var q = '?cat=' + encodeURIComponent(filter.cat) + '&desk=' + encodeURIComponent(filter.desk);
    fetch('/api/items' + q)
      .then(function (r) { return r.json(); })
      .then(function (res) {
        if (!res.ok) return;
        items = res.items;
        countEl.textContent = res.count;
        renderPins();
      })
      .catch(function () { toast('Could not refresh the map.'); });
  }

  chipBar.addEventListener('click', function (e) {
    var b = e.target.closest('.chip');
    if (!b) return;
    if (b.id === 'clearDesk') {
      filter.desk = 'all';
      clearDesk.style.display = 'none';
      document.querySelectorAll('#desktags .desk').forEach(function (g) { g.classList.remove('on'); });
      document.querySelectorAll('.bld').forEach(function (p) { p.classList.remove('is-active'); });
      applyFilter();
      return;
    }
    filter.cat = b.dataset.cat;
    chipBar.querySelectorAll('.chip[data-cat]').forEach(function (c) {
      c.classList.toggle('active', c === b);
    });
    applyFilter();
  });

  /* ---------------- desk tags ---------------- */

  function deskTapped(deskId) {
    var desk = DESK[deskId];
    var url = '/desk/' + encodeURIComponent(deskId);
    if (!window.ADMIN && desk && desk.key) {
      url += '?key=' + encodeURIComponent(desk.key);
    }
    window.location.href = url;
  }

  document.querySelectorAll('#desktags .desk').forEach(function (g) {
    g.addEventListener('click', function (e) {
      e.stopPropagation();
      deskTapped(g.dataset.desk);
    });
    g.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); deskTapped(g.dataset.desk); }
    });
  });

  /* ---------------- pan, zoom, tap ---------------- */

  var invAtStart = null, startClient = null, moved = 0, vbAtStart = null;
  var pointers = new Map();     /* pointerId -> {x, y}，用来认双指捏合 */
  var pinch = null;

  svg.addEventListener('pointerdown', function (e) {
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

    if (pointers.size === 2) {
      /* 第二根指头落下：从拖动切成捏合，这一下不算点 */
      var pts = Array.from(pointers.values());
      var cx = (pts[0].x + pts[1].x) / 2;
      var cy = (pts[0].y + pts[1].y) / 2;
      pinch = {
        dist: Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y),
        anchor: clientToMap(cx, cy),
        vb0: { x: vb.x, y: vb.y, w: vb.w }
      };
      dragging = false;
      moved = 0;
      svg.classList.remove('dragging');
      try { svg.setPointerCapture(e.pointerId); } catch (err) {}
      return;
    }

    if (e.target.closest('.pin') || e.target.closest('.desk')) return;
    dragging = true;
    moved = 0;
    startClient = { x: e.clientX, y: e.clientY };
    invAtStart = svg.getScreenCTM().inverse();
    vbAtStart = { x: vb.x, y: vb.y, w: vb.w };
    svg.classList.add('dragging');
    try { svg.setPointerCapture(e.pointerId); } catch (err) {}
  });

  svg.addEventListener('pointermove', function (e) {
    if (pointers.has(e.pointerId)) pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

    if (pinch && pointers.size >= 2) {
      var list = Array.from(pointers.values());
      var d = Math.hypot(list[0].x - list[1].x, list[0].y - list[1].y);
      if (pinch.dist < 12 || d < 12) return;
      var newW = clamp(pinch.vb0.w * (pinch.dist / d), 170, 1000);
      var k = newW / pinch.vb0.w;
      vb.x = pinch.anchor.x - (pinch.anchor.x - pinch.vb0.x) * k;
      vb.y = pinch.anchor.y - (pinch.anchor.y - pinch.vb0.y) * k;
      vb.w = newW;
      vb.h = newW;
      clampView();
      applyViewBox();
      return;
    }

    if (!dragging) return;
    var dxPx = e.clientX - startClient.x;
    var dyPx = e.clientY - startClient.y;
    moved = Math.max(moved, Math.hypot(dxPx, dyPx));
    if (moved < 3) return;

    var p0 = clientToMap(startClient.x, startClient.y, invAtStart);
    var p1 = clientToMap(e.clientX, e.clientY, invAtStart);
    vb.x = vbAtStart.x - (p1.x - p0.x);
    vb.y = vbAtStart.y - (p1.y - p0.y);
    clampView();
    applyViewBox();
  });

  function endDrag(e) {
    pointers.delete(e.pointerId);
    if (pointers.size < 2) pinch = null;
    if (!dragging) return;
    dragging = false;
    svg.classList.remove('dragging');
    if (moved < 8) {
      if (sheet.classList.contains('open')) { closeSheet(); return; }
      var target = e.target.closest('.bld');
      if (target && target.getBBox) { zoomToBox(target.getBBox(), 1.8); }
    }
  }
  svg.addEventListener('pointerup', endDrag);
  svg.addEventListener('pointercancel', function (e) {
    pointers.delete(e.pointerId);
    pinch = null;
    dragging = false;
    svg.classList.remove('dragging');
  });

  svg.addEventListener('wheel', function (e) {
    e.preventDefault();
    var p = clientToMap(e.clientX, e.clientY);
    zoomAt(p, e.deltaY > 0 ? 1.18 : 1 / 1.18);
  }, { passive: false });

  document.getElementById('zin').addEventListener('click', function () {
    zoomAt({ x: vb.x + vb.w / 2, y: vb.y + vb.h / 2 }, 1 / 1.5);
  });
  document.getElementById('zout').addEventListener('click', function () {
    zoomAt({ x: vb.x + vb.w / 2, y: vb.y + vb.h / 2 }, 1.5);
  });
  document.getElementById('zreset').addEventListener('click', function () {
    tweenTo({ x: 0, y: 0, w: 1000 }, 300);
  });

  /* ---------------- boot ---------------- */

  applyViewBox();

  // deep link: /?item=41 opens that pin straight away
  var wantId = parseInt(new URLSearchParams(location.search).get('item'), 10);

  function openDeepLink() {
    if (!wantId) return;
    var target = items.filter(function (x) { return x.id === wantId; })[0];
    if (!target) return;
    openItem(target);      // whole campus stays in view; the pin gets the ring
  }

  if (items.length === 0) {
    fetch('/api/items').then(function (r) { return r.json(); }).then(function (res) {
      if (res && res.ok) {
        items = res.items;
        countEl.textContent = res.count;
        renderPins();
        openDeepLink();
      }
    }).catch(function () {});
  } else {
    openDeepLink();
  }
  window.addEventListener('resize', function () { renderPins(); });
})();
