/* FoundIt offline demo.
   One HTML file, no server, no network. Every screen is rendered here and
   every change (post, receive, hand over, take down, report) lives in memory
   until the page is reloaded. */
(function () {
  'use strict';

  var DATA = JSON.parse(document.getElementById('demo-data').textContent);
  var INITIAL = DATA.items;
  var state = { items: clone(INITIAL) };
  var DESKS = DATA.desks;
  var CATS = DATA.categories;
  var DESK_BY_ID = {};
  var CAT_LABEL = {};
  DESKS.forEach(function (d) { DESK_BY_ID[d.id] = d; });
  CATS.forEach(function (c) { CAT_LABEL[c[0]] = c[1]; });
  var LIVE = ['found', 'at_desk', 'lost'];
  var SENSITIVE = ['card', 'key'];
  var NS = 'http://www.w3.org/2000/svg';

  var app = document.getElementById('app');
  var toastEl = document.getElementById('toast');
  var campusTemplate = document.getElementById('campusTemplate');

  /* ---------------- helpers ---------------- */

  function clone(v) { return JSON.parse(JSON.stringify(v)); }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastEl._t);
    toastEl._t = setTimeout(function () { toastEl.classList.remove('show'); }, 2200);
  }

  function pad2(n) { return String(n).padStart(2, '0'); }

  function parseDate(s) {
    if (!s) return null;
    var d = new Date(String(s).replace(' ', 'T'));
    return isNaN(d.getTime()) ? null : d;
  }

  function nowStr() {
    var d = new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) +
      ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes()) + ':' + pad2(d.getSeconds());
  }

  function fmtWhen(s) {
    var d = parseDate(s);
    if (!d) return s || '';
    var months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    return d.getDate() + ' ' + months[d.getMonth()] + ', ' +
      pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  function fmtSheet(s) {
    var d = parseDate(s);
    if (!d) return s || '';
    var months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    return pad2(d.getHours()) + ':' + pad2(d.getMinutes()) + ', ' +
      d.getDate() + ' ' + months[d.getMonth()];
  }

  function isLive(it) { return LIVE.indexOf(it.state) >= 0; }

  function liveItems() { return state.items.filter(isLive); }

  function getItem(id) {
    for (var i = 0; i < state.items.length; i++) {
      if (state.items[i].id === id) return state.items[i];
    }
    return null;
  }

  function deskName(id) {
    return DESK_BY_ID[id] ? DESK_BY_ID[id].name : (id || '');
  }

  function sortNewest(list) {
    return list.slice().sort(function (a, b) {
      var da = parseDate(a.created_at), db = parseDate(b.created_at);
      return (db ? db.getTime() : 0) - (da ? da.getTime() : 0);
    });
  }

  function countsNow() {
    var c = { found: 0, at_desk: 0, lost: 0, collected: 0, archived: 0 };
    state.items.forEach(function (it) {
      if (c[it.state] != null) c[it.state] += 1;
    });
    c.live = c.found + c.at_desk + c.lost;
    c.reported = state.items.filter(function (it) {
      return it.report_count > 0 && isLive(it);
    }).length;
    return c;
  }

  function makeCode() {
    var alphabet = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ';
    var out = '';
    for (var i = 0; i < 6; i++) out += alphabet[Math.floor(Math.random() * alphabet.length)];
    return out;
  }

  function nextId() {
    return state.items.reduce(function (m, it) { return Math.max(m, it.id); }, 0) + 1;
  }

  function publicPhoto(it) {
    return (it.photo && !it.photo_hidden) ? it.photo : null;
  }

  function publicThumb(it) {
    return (it.thumb && !it.photo_hidden) ? it.thumb : null;
  }

  function photoOrPlaceholder(it, allowPrivate) {
    var src = allowPrivate ? (it.thumb || it.photo) : publicThumb(it);
    if (!src && allowPrivate) src = it.photo;
    if (!src && !allowPrivate) src = publicPhoto(it);
    if (src) return '<img src="' + src + '" alt="">';
    return it.photo_hidden ? 'photo kept private' : 'no photo';
  }

  /* ---------------- shared chrome ---------------- */

  function demoBar(active) {
    var links = [
      ['map', 'Map', '#/map'],
      ['list', 'List', '#/list'],
      ['post', 'Post', '#/post/found'],
      ['desks', 'Desks', '#/desks'],
      ['admin', 'Admin', '#/admin'],
      ['queue', 'Queue', '#/admin/queue']
    ];
    return '<nav class="demo-bar" aria-label="Demo views">' +
      '<span class="demo-tag">DEMO</span>' +
      links.map(function (l) {
        return '<a href="' + l[2] + '"' + (l[0] === active ? ' class="on"' : '') + '>' + l[1] + '</a>';
      }).join('') +
      '<span class="spacer"></span>' +
      '<span class="demo-note">offline snapshot · changes are simulated · reload resets</span>' +
      '<button type="button" id="demoReset">Reset</button>' +
      '</nav>';
  }

  function adminToolbarHtml() {
    var counts = countsNow();
    return '<nav class="admintoolbar">' +
      '<span class="abadge">ADMIN</span>' +
      '<span class="alabel">desk view</span>' +
      DESKS.map(function (d) {
        return '<a class="alink" href="#/desk/' + esc(d.id) + '">' + esc(d.short) + '</a>';
      }).join('') +
      '<span class="asep"></span>' +
      '<a class="alink' + (counts.reported ? ' warn' : '') + '" href="#/admin/queue">Report queue' + (counts.reported ? ' · ' + counts.reported : '') + '</a>' +
      '<a class="alink" href="#/admin">Map</a>' +
      '<span class="agrow"></span>' +
      '<span class="astat">' + counts.live + ' live · ' + counts.collected + ' collected · ' + counts.archived + ' archived</span>' +
      '<a class="alink" href="#/map">Sign out</a>' +
      '</nav>';
  }

  function mountCampus(host) {
    host.insertBefore(campusTemplate.content.cloneNode(true), host.firstChild);
    return host.querySelector('#campus');
  }

  function sideRow(p) {
    var src = publicThumb(p);
    return '<a class="rowitem" href="#/item/' + p.id + '">' +
      (src ? '<img src="' + src + '" alt="">' : '<div class="ph">?</div>') +
      '<div class="bd"><b>' + esc(p.title) + '</b>' +
      '<small>' + (p.kind === 'lost' ? 'Lost item' : esc(deskName(p.desk))) + ' · ' +
      esc(String(p.found_at || '').slice(11, 16)) + '</small></div></a>';
  }

  /* ---------------- map page ---------------- */

  function renderMap(admin) {
    var pins = sortNewest(liveItems());
    var side = pins.slice(0, 9).map(sideRow).join('');
    app.innerHTML = demoBar(admin ? 'admin' : 'map') +
      (admin ? adminToolbarHtml() : '') +
      '<header class="topbar">' +
        '<div class="brand">Found<span>It</span></div>' +
        '<a class="iconbtn" href="#/list" title="List view" aria-label="List view">' +
          '<svg class="ic"><use href="#i-list"/></svg></a>' +
        '<div class="stats"><b id="count">' + pins.length + '</b> on the map · 4 desks</div>' +
      '</header>' +
      '<nav class="chips" id="chips">' +
        '<button class="chip active" data-cat="all">All</button>' +
        CATS.map(function (c) {
          return '<button class="chip" data-cat="' + esc(c[0]) + '">' + esc(c[1]) + '</button>';
        }).join('') +
        '<button class="chip" id="clearDesk" style="display:none" data-desk="all">Clear desk filter ×</button>' +
      '</nav>' +
      '<main class="layout">' +
        '<div class="mapwrap" id="mapWrap">' +
          '<div class="mapctl">' +
            '<button id="zin" title="Zoom in" aria-label="Zoom in">+</button>' +
            '<button id="zout" title="Zoom out" aria-label="Zoom out">−</button>' +
            '<button id="zreset" title="Whole campus" aria-label="Whole campus">⌂</button>' +
          '</div>' +
          '<div class="legend">' +
            '<span><i class="dot-pin"></i>found item</span>' +
            '<span><i class="dot-lost"></i>lost item</span>' +
            '<span><i class="dot-desk"></i>desk</span>' +
          '</div>' +
        '</div>' +
        '<aside class="side">' +
          '<a class="btn primary sidepost" href="#/post/found">' +
            '<svg class="ic"><use href="#i-plus"/></svg> Report an item</a>' +
          '<div class="sidehead">On the map</div>' + side +
          '<a class="btn seeall" href="#/list">See all ' + pins.length + '</a>' +
        '</aside>' +
      '</main>' +
      '<a class="fab" href="#/post/found"><span class="plus">+</span> Report an item</a>' +
      '<aside class="sheet" id="sheet" aria-live="polite"><div class="grab"></div><div id="sheetBody"></div></aside>';
    mountCampus(document.getElementById('mapWrap'));
    setupMap(admin, pins);
  }

  function setupMap(admin, allPins) {
    var svg = document.getElementById('campus');
    var pinsG = svg.querySelector('#pins');
    var sheet = document.getElementById('sheet');
    var sheetBody = document.getElementById('sheetBody');
    var chipBar = document.getElementById('chips');
    var clearDesk = document.getElementById('clearDesk');
    var countEl = document.getElementById('count');
    var items = allPins.slice();
    var filter = { cat: 'all', desk: 'all' };
    var vb = { x: 0, y: 0, w: 1000, h: 1000 };
    var selectedId = null;
    var dragging = null, startClient = null, moved = 0, vbAtStart = null, invAtStart = null;
    var pointers = new Map();
    var pinch = null;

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
      vb = { x: cx - w / 2, y: cy - w / 2, w: w };
      clampView();
      tweenTo(vb);
    }

    function renderPins() {
      var k = vb.w / 1000;
      var r = 9.5 * k;
      pinsG.textContent = '';
      items.forEach(function (it) {
        var lost = it.kind === 'lost';
        var g = document.createElementNS(NS, 'g');
        g.setAttribute('class', 'pin' + (lost ? ' lost' : '') + (it.id === selectedId ? ' sel' : ''));
        g.setAttribute('transform', 'translate(' + it.x + ',' + it.y + ')');
        g.setAttribute('role', 'button');
        g.setAttribute('tabindex', '0');
        g.setAttribute('aria-label', it.title + (lost ? ', lost item' : ', waiting at ' + deskName(it.desk)));

        var ring = document.createElementNS(NS, 'circle');
        ring.setAttribute('class', 'ring');
        ring.setAttribute('r', (r * 2.1).toFixed(2));
        ring.setAttribute('stroke-width', (2.2 * k).toFixed(2));

        var tail = document.createElementNS(NS, 'path');
        var tr = r * 0.95;
        tail.setAttribute('d', 'M0,' + (r * 2.05).toFixed(2) +
          ' L' + (-tr).toFixed(2) + ',' + (r * 0.5).toFixed(2) +
          ' L' + tr.toFixed(2) + ',' + (r * 0.5).toFixed(2) + ' Z');
        tail.setAttribute('fill', it.id === selectedId ? '#014A8F' :
          (lost ? '#014A8F' : '#F08F04'));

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

    function openItem(it) {
      selectedId = it.id;
      renderPins();
      var lost = it.kind === 'lost';
      var desk = DESK_BY_ID[it.desk];
      var photo = publicPhoto(it);
      var photoHtml = photo
        ? '<img class="photo" src="' + photo + '" alt="">'
        : '<div class="ph">' + (it.photo_hidden ? 'photo kept<br>private' : 'no photo') + '</div>';
      sheetBody.innerHTML =
        '<div class="row">' + photoHtml +
          '<div style="min-width:0">' +
            '<h3>' + esc(it.title) + '</h3>' +
            '<div class="meta">' + esc(CAT_LABEL[it.category] || it.category) +
              ' · ' + (lost ? 'lost ' : 'found ') + esc(fmtSheet(it.found_at)) + '</div>' +
          '</div>' +
        '</div>' +
        (lost ? '' :
          '<div class="deskbox"><div class="k">Waiting at</div>' +
            '<div class="v">' + esc(desk ? desk.name : deskName(it.desk)) +
            (desk && desk.open ? ' · open ' + esc(desk.open) : '') + '</div></div>') +
        (it.note ? '<div class="note">' + esc(it.note) + '</div>' : '') +
        '<div class="actions">' +
          '<a class="btn primary grow" href="#/item/' + it.id + '">Open item page</a>' +
          (admin
            ? '<button class="btn danger" id="takeDownBtn">Take down</button>'
            : '<button class="btn ghost danger" id="reportBtn">Report</button>') +
        '</div>';
      sheet.classList.add('open');

      var down = document.getElementById('takeDownBtn');
      if (down) {
        down.addEventListener('click', function () {
          if (!confirm('Take this pin down? The record stays in the log.')) return;
          var rec = getItem(it.id);
          if (!rec || !isLive(rec)) { toast('That pin is already gone.'); return; }
          rec.state = 'collected';
          rec.collected_at = nowStr();
          items = items.filter(function (x) { return x.id !== it.id; });
          selectedId = null;
          closeSheet();
          countEl.textContent = items.length;
          renderPins();
          toast('Pin removed. The row is still in the log.');
        });
      }
      var btn = document.getElementById('reportBtn');
      if (btn) {
        btn.addEventListener('click', function () {
          var rec = getItem(it.id);
          if (rec) rec.report_count = (rec.report_count || 0) + 1;
          btn.disabled = true;
          btn.textContent = 'Reported';
          toast('Reported. Two staff will look at it.');
        });
      }
    }

    function closeSheet() {
      sheet.classList.remove('open');
      selectedId = null;
      renderPins();
    }

    function refreshItems() {
      items = liveItems().filter(function (it) {
        if (filter.cat !== 'all' && it.category !== filter.cat) return false;
        if (filter.desk !== 'all' && it.desk !== filter.desk) return false;
        return true;
      });
      countEl.textContent = items.length;
    }

    chipBar.addEventListener('click', function (e) {
      var b = e.target.closest('.chip');
      if (!b) return;
      if (b.id === 'clearDesk') {
        filter.desk = 'all';
        clearDesk.style.display = 'none';
        svg.querySelectorAll('#desktags .desk').forEach(function (g) { g.classList.remove('on'); });
        svg.querySelectorAll('.bld').forEach(function (p) { p.classList.remove('is-active'); });
        refreshItems();
        renderPins();
        return;
      }
      if (!b.dataset.cat) return;
      filter.cat = b.dataset.cat;
      chipBar.querySelectorAll('.chip[data-cat]').forEach(function (c) {
        c.classList.toggle('active', c === b);
      });
      refreshItems();
      renderPins();
    });

    function deskTapped(deskId) {
      location.hash = '#/desk/' + encodeURIComponent(deskId);
    }

    svg.querySelectorAll('#desktags .desk').forEach(function (g) {
      g.addEventListener('click', function (e) {
        e.stopPropagation();
        deskTapped(g.dataset.desk);
      });
      g.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); deskTapped(g.dataset.desk); }
      });
    });

    svg.addEventListener('pointerdown', function (e) {
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

      if (pointers.size === 2) {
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

    applyViewBox();
  }

  /* ---------------- list ---------------- */

  function listCard(p) {
    var src = publicThumb(p);
    var label = p.kind === 'lost' ? 'Lost item' : deskName(p.desk);
    return '<a class="tile" href="#/item/' + p.id + '">' +
      (src ? '<img class="im" src="' + src + '" alt="">'
           : '<div class="ph">' + (p.photo_hidden ? 'photo kept private' : 'no photo') + '</div>') +
      '<div class="bd"><b>' + esc(p.title) + '</b><small>' + esc(label) + '</small></div>' +
      '</a>';
  }

  function renderList(params) {
    var q = (params.get('q') || '').trim();
    var cat = params.get('cat') || 'all';
    var rows = sortNewest(liveItems().filter(function (it) {
      if (cat !== 'all' && it.category !== cat) return false;
      if (q) {
        var hay = (it.title + ' ' + (it.note || '')).toLowerCase();
        if (hay.indexOf(q.toLowerCase()) < 0) return false;
      }
      return true;
    }));
    var cards = rows.map(listCard).join('');
    app.innerHTML = demoBar('list') +
      '<header class="topbar">' +
        '<a class="iconbtn" href="#/map" aria-label="Back to map">' +
          '<svg class="ic"><use href="#i-arrow"/></svg></a>' +
        '<div class="brand" style="font-size:16px">List view</div>' +
        '<div class="stats"><b>' + rows.length + '</b> on the map</div>' +
      '</header>' +
      '<div class="page">' +
        '<form class="card" id="listForm" style="display:flex;gap:10px;align-items:center">' +
          '<input type="search" id="listQ" value="' + esc(q) + '" placeholder="Search title or note" style="flex:1">' +
          '<select id="listCat" style="padding:11px 12px;border:1px solid #DDE4EB;border-radius:11px;font:inherit;background:#fff">' +
            '<option value="all"' + (cat === 'all' ? ' selected' : '') + '>All</option>' +
            CATS.map(function (c) {
              return '<option value="' + esc(c[0]) + '"' + (cat === c[0] ? ' selected' : '') + '>' + esc(c[1]) + '</option>';
            }).join('') +
          '</select>' +
          '<button class="btn primary" type="submit">Go</button>' +
        '</form>' +
        (rows.length
          ? '<div class="grid">' + cards + '</div>'
          : '<div class="card"><p class="hint" style="margin:0">Nothing waiting here right now.</p></div>') +
      '</div>';

    document.getElementById('listForm').addEventListener('submit', function (e) {
      e.preventDefault();
      var qv = document.getElementById('listQ').value.trim();
      var cv = document.getElementById('listCat').value;
      var p = new URLSearchParams();
      if (qv) p.set('q', qv);
      if (cv && cv !== 'all') p.set('cat', cv);
      var qs = p.toString();
      location.hash = '#/list' + (qs ? '?' + qs : '');
    });
  }

  /* ---------------- item detail ---------------- */

  function stateText(it) {
    if (it.state === 'lost') return 'Reported by its owner. The item is still missing.';
    if (it.state === 'found') return 'Reported by the finder. Not yet handed to the desk.';
    if (it.state === 'at_desk') return 'On the shelf at ' + esc(deskName(it.desk)) + '. Waiting for its owner.';
    if (it.state === 'collected') {
      return it.kind === 'lost'
        ? 'Resolved. The pin is gone from the map.'
        : 'Collected. The pin is gone from the map.';
    }
    return 'Archived after 30 days. Kept as a record only.';
  }

  function renderItem(id) {
    var it = getItem(id);
    if (!it) {
      app.innerHTML = demoBar('') +
        '<div class="page"><div class="card"><p class="hint">No such item. <a href="#/map">Back to the map</a></p></div></div>';
      return;
    }
    var photo = publicPhoto(it);
    var desk = DESK_BY_ID[it.desk];
    var photoHtml = photo
      ? '<img src="' + photo + '" alt="" style="width:100%;max-height:320px;object-fit:cover;display:block">'
      : '<div style="height:180px;background:#F4F7FA;display:grid;place-items:center;color:#8A959E;font-size:12.5px;text-align:center">' +
          (it.photo_hidden
            ? 'This category is never photographed in public.<br>The photo is kept private.'
            : 'No photo was added for this item.') + '</div>';

    app.innerHTML = demoBar('') +
      '<header class="topbar">' +
        '<a class="iconbtn" href="#/map" aria-label="Back to map">' +
          '<svg class="ic"><use href="#i-arrow"/></svg></a>' +
        '<div class="brand" style="font-size:16px">Item</div>' +
      '</header>' +
      '<div class="page">' +
        '<div class="card" style="padding:0;overflow:hidden">' +
          photoHtml +
          '<div style="padding:18px">' +
            '<h1 style="font-size:21px;color:var(--navy)">' + esc(it.title) + '</h1>' +
            '<div class="meta" style="font-size:12.5px;color:#8A959E;margin-top:4px">' +
              esc(CAT_LABEL[it.category] || it.category) + ' · ' +
              (it.kind === 'lost' ? 'lost' : 'found') + ' ' + esc(fmtWhen(it.found_at)) +
            '</div>' +
            (it.kind === 'lost' ? '' :
              '<div class="deskbox" style="margin-top:14px"><div class="k">Waiting at</div>' +
                '<div class="v">' + esc(deskName(it.desk)) +
                (desk && desk.open ? ' · open ' + esc(desk.open) : '') + '</div></div>') +
            (it.note ? '<p style="font-size:13.5px;color:#5B6770;margin-top:14px">' + esc(it.note) + '</p>' : '') +
            (it.kind === 'lost' ? '' :
              '<p style="font-size:12.5px;color:#8A959E;margin-top:16px">' +
              'Collect it in person with your student card. The desk checks it, not us.</p>') +
          '</div>' +
        '</div>' +
        '<div class="card"><h2>State</h2>' +
          '<p class="hint" style="margin-bottom:0">' + stateText(it) + '</p></div>' +
        '<button class="btn" id="reportBtn" style="width:100%">Report this post</button>' +
      '</div>';

    document.getElementById('reportBtn').addEventListener('click', function () {
      var rec = getItem(id);
      if (rec) rec.report_count = (rec.report_count || 0) + 1;
      this.textContent = 'Reported — two staff will look at it';
      this.disabled = true;
      toast('Reported.');
    });
  }

  /* ---------------- desk consoles ---------------- */

  function renderDesks() {
    app.innerHTML = demoBar('desks') +
      '<header class="topbar">' +
        '<a class="iconbtn" href="#/map" aria-label="Back to map">' +
          '<svg class="ic"><use href="#i-arrow"/></svg></a>' +
        '<div class="brand" style="font-size:16px">Desks</div>' +
      '</header>' +
      '<div class="page"><div class="card">' +
        '<h2>Desk consoles</h2>' +
        '<p class="hint">Each desk has its own two buckets: arriving and on the shelf.</p>' +
        '<div class="deskgrid">' +
          DESKS.map(function (d) {
            return '<a class="deskopt" href="#/desk/' + esc(d.id) + '" style="text-decoration:none;color:inherit">' +
              '<b>' + esc(d.name) + '</b><span>open ' + esc(d.open) + '</span></a>';
          }).join('') +
        '</div>' +
      '</div></div>';
  }

  function deskRow(it, action) {
    var photo = it.thumb || it.photo;
    return '<div class="rowitem" data-id="' + it.id + '">' +
      (photo ? '<img src="' + photo + '" alt="">' : '<div class="ph">◆</div>') +
      '<div class="bd"><b>' + esc(it.title) + '</b>' +
      '<small>' + esc(CAT_LABEL[it.category] || it.category) + ' · ' +
      esc(fmtWhen(it.found_at)) +
      (action === 'receive' && it.note ? ' · ' + esc(it.note) : '') +
      '</small></div>' +
      (action === 'receive'
        ? '<button class="btn" data-act="receive">Received</button>'
        : '<button class="btn primary" data-act="handover">✓ Handed over</button>') +
      '</div>';
  }

  function renderDesk(deskId) {
    var desk = DESK_BY_ID[deskId];
    if (!desk) {
      app.innerHTML = demoBar('desks') +
        '<div class="page"><div class="card"><p class="hint">No such desk. <a href="#/desks">Back to the desks</a></p></div></div>';
      return;
    }
    var incoming = sortNewest(state.items.filter(function (it) {
      return it.kind === 'found' && it.desk === deskId && it.state === 'found';
    }));
    var shelf = sortNewest(state.items.filter(function (it) {
      return it.kind === 'found' && it.desk === deskId && it.state === 'at_desk';
    }));
    app.innerHTML = demoBar('desks') +
      '<header class="deskhead"><div class="inner">' +
        '<a class="back" href="#/desks">← back to all desks</a>' +
        '<h1>' + esc(desk.name) + '</h1>' +
        '<div class="sub">open ' + esc(desk.open) +
          ' · desk key <code style="font-family:Consolas,monospace">' + esc(deskId) + '-demo</code></div>' +
      '</div></header>' +
      '<div class="deskbody">' +
        '<div class="sec"><h2>Arriving soon <span class="pill">' + incoming.length + '</span></h2>' +
          '<div id="incoming">' +
            (incoming.map(function (it) { return deskRow(it, 'receive'); }).join('') ||
              '<p class="empty">Nothing on its way. New reports show up here.</p>') +
          '</div></div>' +
        '<div class="sec"><h2>On the shelf <span class="pill">' + shelf.length + '</span></h2>' +
          '<div id="shelf">' +
            (shelf.map(function (it) { return deskRow(it, 'handover'); }).join('') ||
              '<p class="empty">Shelf is empty.</p>') +
          '</div></div>' +
      '</div>';

    app.querySelectorAll('button[data-act]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var row = btn.closest('.rowitem');
        var itemId = parseInt(row.dataset.id, 10);
        var rec = getItem(itemId);
        var act = btn.dataset.act;
        if (!rec || rec.desk !== deskId) { toast('That did not work.'); return; }
        if (act === 'receive' && rec.state === 'found') {
          rec.state = 'at_desk';
          rec.received_at = nowStr();
          toast('Received. Now on the shelf.');
          renderDesk(deskId);
        } else if (act === 'handover' && (rec.state === 'found' || rec.state === 'at_desk')) {
          rec.state = 'collected';
          rec.collected_at = nowStr();
          toast('Handed over. The pin is gone from every map.');
          renderDesk(deskId);
        } else {
          toast('That did not work.');
        }
      });
    });
  }

  /* ---------------- admin queue ---------------- */

  function renderQueue() {
    var counts = countsNow();
    var queue = state.items.filter(function (it) {
      return it.report_count > 0 && isLive(it);
    }).sort(function (a, b) {
      return (b.report_count - a.report_count) || (b.id - a.id);
    });
    app.innerHTML = demoBar('queue') +
      adminToolbarHtml() +
      '<header class="deskhead"><div class="inner">' +
        '<a class="back" href="#/admin">← back to the admin map</a>' +
        '<h1>Report queue</h1>' +
        '<div class="sub">a pin leaves this queue in exactly two ways: taken down, or kept</div>' +
      '</div></header>' +
      '<div class="statgrid">' +
        '<div class="stat"><b>' + counts.live + '</b><span>on the map</span></div>' +
        '<div class="stat"><b>' + counts.collected + '</b><span>collected</span></div>' +
        '<div class="stat"><b>' + counts.archived + '</b><span>archived</span></div>' +
        '<div class="stat' + (counts.reported ? ' hot' : '') + '"><b>' + counts.reported + '</b><span>reported</span></div>' +
      '</div>' +
      '<div class="deskbody">' +
        '<div class="sec"><h2>Waiting for a decision <span class="pill">' + queue.length + '</span></h2>' +
          (queue.map(function (it) {
            var photo = it.thumb || it.photo;
            
            return '<div class="rowitem">' +
              (photo ? '<img src="' + photo + '" alt="">' : '<div class="ph">?</div>') +
              '<div class="bd"><b>' + esc(it.title) + '</b><small>' +
                esc(CAT_LABEL[it.category] || it.category) + ' · ' +
                (it.kind === 'lost' ? 'lost item' : esc(deskName(it.desk))) + ' · ' +
                it.report_count + ' report' + (it.report_count === 1 ? '' : 's') +
                (it.note ? ' · ' + esc(it.note) : '') +
              '</small></div>' +
              '<div style="display:flex;gap:8px">' +
                '<button class="btn" data-act="dismiss" data-id="' + it.id + '">Keep</button>' +
                '<button class="btn danger" data-act="remove" data-id="' + it.id + '">Take down</button>' +
              '</div></div>';
          }).join('') || '<p class="empty">Nothing reported. The map is clean.</p>') +
        '</div>' +
        '<div class="sec"><h2>Housekeeping</h2>' +
          '<button class="btn" id="archiveBtn" style="margin-bottom:8px">Archive anything older than 30 days</button>' +
          '<p class="hintline" style="margin-top:0">Covers both cases: never collected, and collected 30 days ago. ' +
            'The row stays; only the pin leaves the map.</p>' +
          '<button class="btn danger" id="purgeBtn" style="margin-top:12px">Delete old photos</button>' +
          '<p class="hintline" style="margin-top:8px">Only for items archived more than 30 days ago. ' +
            'The photo goes, the item and its text stay.</p>' +
        '</div>' +
      '</div>';

    app.querySelectorAll('button[data-act]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var id = parseInt(btn.dataset.id, 10);
        var rec = getItem(id);
        if (!rec) return;
        if (btn.dataset.act === 'dismiss') {
          rec.report_count = 0;
          toast('Kept. The report flag is cleared.');
          renderQueue();
        } else if (btn.dataset.act === 'remove') {
          if (!isLive(rec)) { toast('That pin is already gone.'); return; }
          rec.state = 'collected';
          rec.collected_at = nowStr();
          toast('Pin removed. The row is still in the log.');
          renderQueue();
        }
      });
    });

    document.getElementById('archiveBtn').addEventListener('click', function () {
      var cutoff = Date.now() - 30 * 864e5;
      var n = 0;
      state.items.forEach(function (it) {
        var created = it.created_at ? parseDate(it.created_at) : null;
        var collected = it.collected_at ? parseDate(it.collected_at) : null;
        var oldLive = isLive(it) && created && created.getTime() < cutoff;
        var oldCollected = it.state === 'collected' && collected && collected.getTime() < cutoff;
        if (oldLive || oldCollected) {
          it.state = 'archived';
          it.archived_at = nowStr();
          n += 1;
        }
      });
      toast(n ? 'Archived ' + n + ' item(s).' : 'Nothing is old enough yet.');
      renderQueue();
    });

    document.getElementById('purgeBtn').addEventListener('click', function () {
      var cutoff = Date.now() - 30 * 864e5;
      var n = 0;
      state.items.forEach(function (it) {
        var archived = it.archived_at ? parseDate(it.archived_at) : null;
        if (it.state === 'archived' && it.photo && archived && archived.getTime() < cutoff) {
          it.photo = null;
          it.thumb = null;
          n += 1;
        }
      });
      toast(n ? 'Removed photos from ' + n + ' item(s).' : 'No photos are old enough yet.');
      renderQueue();
    });
  }

  /* ---------------- post page ---------------- */

  function readPhoto(file, cb) {
    var reader = new FileReader();
    reader.onload = function () {
      var img = new Image();
      img.onload = function () {
        var max = 800;
        var w = img.width, h = img.height;
        if (w > max || h > max) {
          var k = Math.min(max / w, max / h);
          w = Math.round(w * k); h = Math.round(h * k);
        }
        var canvas = document.createElement('canvas');
        canvas.width = w; canvas.height = h;
        canvas.getContext('2d').drawImage(img, 0, 0, w, h);
        try { cb(canvas.toDataURL('image/jpeg', 0.85)); }
        catch (e) { cb(reader.result); }
      };
      img.onerror = function () { cb(reader.result); };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  }

  function renderPost(kind) {
    kind = (kind === 'lost') ? 'lost' : 'found';
    document.body.setAttribute('data-kind', kind);
    document.title = (kind === 'lost' ? 'Report a lost item' : 'Report a found item') + ' · FoundIt';

    app.innerHTML = demoBar('post') +
      '<header class="topbar">' +
        '<a class="iconbtn" href="#/map" aria-label="Back to map">' +
          '<svg class="ic"><use href="#i-arrow"/></svg></a>' +
        '<div class="brand" style="font-size:16px">' +
          '<span class="only-found">Report a found item</span>' +
          '<span class="only-lost">Report a lost item</span>' +
        '</div>' +
      '</header>' +
      '<div class="page" id="formWrap">' +
        '<div class="kindswitch" id="kindSwitch" role="tablist" aria-label="What are you reporting?">' +
          '<button type="button" class="kindtab' + (kind !== 'lost' ? ' active' : '') +
            '" data-kind="found" role="tab" aria-selected="' + (kind !== 'lost' ? 'true' : 'false') +
            '">I found an item</button>' +
          '<button type="button" class="kindtab' + (kind === 'lost' ? ' active' : '') +
            '" data-kind="lost" role="tab" aria-selected="' + (kind === 'lost' ? 'true' : 'false') +
            '">I lost an item</button>' +
        '</div>' +
        '<form id="postForm" novalidate>' +
          '<section class="card">' +
            '<div class="step"><span class="n">1</span>' +
              '<b class="only-found">Take a photo</b>' +
              '<b class="only-lost">Add a photo (optional)</b></div>' +
            '<p class="hint only-found">A photo helps identify it. The report time is recorded when you post.</p>' +
            '<p class="hint only-lost">A photo makes it easier to recognise. You can post without one.</p>' +
            '<label class="drop" id="drop" for="photo">' +
              '<span id="dropText">' +
                '<span class="only-found">Tap to take a photo or choose one<br>' +
                  '<span class="muted" style="font-size:11.5px">jpeg · png · webp · up to 8 MB</span></span>' +
                '<span class="only-lost">Tap to add a photo<br>' +
                  '<span class="muted" style="font-size:11.5px">optional — jpeg · png · webp · up to 8 MB</span></span>' +
              '</span>' +
              '<img id="preview" class="hidden" alt="">' +
            '</label>' +
            '<input type="file" id="photo" accept="image/*"' +
              (kind !== 'lost' ? ' capture="environment"' : '') + ' class="hidden">' +
            '<label class="field" for="title">What is it?</label>' +
            '<input type="text" id="title" name="title" maxlength="60" placeholder="Black umbrella" required>' +
            '<label class="field">Category</label>' +
            '<div class="chips" style="padding:0;border:none;position:static;overflow:visible;flex-wrap:wrap" id="catChips">' +
              CATS.map(function (c) {
                return '<button type="button" class="chip' + (c[0] === 'other' ? ' active' : '') +
                  '" data-cat="' + esc(c[0]) + '">' + esc(c[1]) + '</button>';
              }).join('') +
            '</div>' +
          '</section>' +
          '<section class="card">' +
            '<div class="step"><span class="n">2</span>' +
              '<b class="only-found">Tap the spot</b>' +
              '<b class="only-lost">Tap where you lost it</b></div>' +
            '<p class="hint only-found">Tap the map where you picked it up.</p>' +
            '<p class="hint only-lost">Tap the place where you last saw it.</p>' +
            '<div class="minimap" id="miniWrap"></div>' +
            '<div class="hintline" style="text-align:center">Position: ' +
              '<span id="picked" class="picked">not set yet</span></div>' +
            '<label class="field" for="note">' +
              '<span class="only-found">Anything else? (optional)</span>' +
              '<span class="only-lost">Description (optional)</span></label>' +
            '<textarea id="note" maxlength="140" placeholder="Third floor, by the printer."></textarea>' +
          '</section>' +
          '<section class="card only-found">' +
            '<div class="step"><span class="n">3</span><b>Choose the desk</b></div>' +
            '<p class="hint">Where will you hand it in? The pin tells everyone.</p>' +
            '<div class="deskgrid" id="deskGrid">' +
              DESKS.map(function (d, i) {
                return '<button type="button" class="deskopt' + (i === 0 ? ' active' : '') +
                  '" data-desk="' + esc(d.id) + '"><b>' + esc(d.name) + '</b>' +
                  '<span>open ' + esc(d.open) + '</span></button>';
              }).join('') +
            '</div>' +
          '</section>' +
          '<button class="btn primary" id="submitBtn" type="submit" style="width:100%;padding:15px;font-size:15px">' +
            'Post this pin</button>' +
          '<p class="hintline" style="text-align:center">No account needed. You will get a code to edit it later.</p>' +
        '</form>' +
      '</div>' +
      '<div class="page hidden" id="doneWrap">' +
        '<div class="card done">' +
          '<div class="tick">✓</div>' +
          '<h2 style="font-size:19px">It is on the map</h2>' +
          '<p class="hint" style="margin-top:6px">Keep this code — it is the only way to edit your post for the next 12 hours.</p>' +
          '<div class="code" id="codeBox">------</div>' +
          '<p class="hintline only-found">Hand the item to the desk, and they will mark it as received.</p>' +
          '<p class="hintline only-lost">Come back to the map to see if it turns up.</p>' +
          '<div style="display:flex;gap:10px;margin-top:18px">' +
            '<a class="btn grow" id="itemLink" href="#/map">Open item page</a>' +
            '<a class="btn primary grow" href="#/map">Back to map</a>' +
          '</div>' +
        '</div>' +
      '</div>';

    var svg = mountCampus(document.getElementById('miniWrap'));
    var pinsG = svg.querySelector('#pins');
    var photoInput = document.getElementById('photo');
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

    var post = { x: null, y: null, category: 'other', desk: DESKS[0].id, photo: null };

    function drawPickPin() {
      pinsG.textContent = '';
      if (post.x === null) return;
      var r = 11;
      var g = document.createElementNS(NS, 'g');
      g.setAttribute('transform', 'translate(' + post.x + ',' + post.y + ')');
      var tail = document.createElementNS(NS, 'path');
      tail.setAttribute('d', 'M0,' + (r * 2.05) + ' L' + (-r * 0.95) + ',' + (r * 0.5) +
        ' L' + (r * 0.95) + ',' + (r * 0.5) + ' Z');
      tail.setAttribute('fill', kind === 'lost' ? '#014A8F' : '#F08F04');
      var dot = document.createElementNS(NS, 'circle');
      dot.setAttribute('r', r);
      dot.setAttribute('fill', kind === 'lost' ? '#014A8F' : '#F08F04');
      dot.setAttribute('stroke', '#fff');
      dot.setAttribute('stroke-width', 2.2);
      g.appendChild(tail); g.appendChild(dot);
      pinsG.appendChild(g);
    }

    function setKind(k) {
      if (k !== 'found' && k !== 'lost') return;
      kind = k;
      document.body.setAttribute('data-kind', k);
      kindSwitch.querySelectorAll('.kindtab').forEach(function (b) {
        var on = b.dataset.kind === k;
        b.classList.toggle('active', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      if (k === 'lost') photoInput.removeAttribute('capture');
      else photoInput.setAttribute('capture', 'environment');
      document.title = (k === 'lost' ? 'Report a lost item' : 'Report a found item') + ' · FoundIt';
      drawPickPin();
    }

    kindSwitch.addEventListener('click', function (e) {
      var b = e.target.closest('.kindtab');
      if (b) setKind(b.dataset.kind);
    });

    catChips.addEventListener('click', function (e) {
      var b = e.target.closest('.chip');
      if (!b) return;
      post.category = b.dataset.cat;
      catChips.querySelectorAll('.chip').forEach(function (c) {
        c.classList.toggle('active', c === b);
      });
    });

    if (deskGrid) {
      deskGrid.addEventListener('click', function (e) {
        var b = e.target.closest('.deskopt');
        if (!b) return;
        post.desk = b.dataset.desk;
        deskGrid.querySelectorAll('.deskopt').forEach(function (c) {
          c.classList.toggle('active', c === b);
        });
      });
    }

    photoInput.addEventListener('change', function () {
      var f = photoInput.files && photoInput.files[0];
      if (!f) return;
      if (!/^image\//.test(f.type)) { alert('That is not an image.'); photoInput.value = ''; return; }
      if (f.size > 8 * 1024 * 1024) { alert('That photo is over 8 MB.'); photoInput.value = ''; return; }
      readPhoto(f, function (dataUrl) {
        post.photo = dataUrl;
        preview.src = dataUrl;
        preview.classList.remove('hidden');
        dropText.classList.add('hidden');
        drop.classList.add('has');
      });
    });

    svg.addEventListener('click', function (e) {
      var p = svg.createSVGPoint();
      p.x = e.clientX; p.y = e.clientY;
      var q = p.matrixTransform(svg.getScreenCTM().inverse());
      post.x = Math.max(0, Math.min(1000, Math.round(q.x)));
      post.y = Math.max(0, Math.min(1000, Math.round(q.y)));
      pickedEl.textContent = post.x + ', ' + post.y;
      drawPickPin();
    });

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (kind !== 'lost' && !post.photo) { alert('Add a photo of the item first.'); return; }
      var title = titleInput.value.trim();
      if (title.length < 2) { alert('Give the item a short name.'); titleInput.focus(); return; }
      if (post.x === null) {
        alert(kind === 'lost' ? 'Tap the map to mark where you lost it.'
                              : 'Tap the map to mark where you found it.');
        return;
      }
      var now = nowStr();
      var id = nextId();
      var hidden = SENSITIVE.indexOf(post.category) >= 0;
      state.items.push({
        id: id,
        title: title,
        category: post.category,
        note: noteInput.value.trim().slice(0, 140),
        x: post.x, y: post.y,
        desk: kind === 'lost' ? '' : post.desk,
        kind: kind,
        state: kind === 'lost' ? 'lost' : 'found',
        found_at: now,
        created_at: now,
        received_at: null,
        collected_at: null,
        archived_at: null,
        photo: post.photo || null,
        thumb: post.photo || null,
        photo_hidden: hidden,
        report_count: 0,
        code: makeCode()
      });
      var code = state.items[state.items.length - 1].code;

      document.getElementById('codeBox').textContent = code;
      document.getElementById('itemLink').href = '#/item/' + id;
      document.getElementById('formWrap').classList.add('hidden');
      document.getElementById('doneWrap').classList.remove('hidden');
      window.scrollTo(0, 0);
      submitBtn.disabled = true;
    });
  }

  /* ---------------- router ---------------- */

  function route() {
    document.body.removeAttribute('data-kind');
    document.title = 'FoundIt · offline demo';
    var raw = location.hash.replace(/^#/, '') || '/map';
    var qi = raw.indexOf('?');
    var path = qi >= 0 ? raw.slice(0, qi) : raw;
    var params = new URLSearchParams(qi >= 0 ? raw.slice(qi + 1) : '');
    var m;

    window.scrollTo(0, 0);
    if (path === '/' || path === '/map') return renderMap(false);
    if (path === '/admin') return renderMap(true);
    if (path === '/list') return renderList(params);
    if (path === '/desks') return renderDesks();
    if ((m = path.match(/^\/desk\/([^/]+)$/))) return renderDesk(decodeURIComponent(m[1]));
    if ((m = path.match(/^\/item\/(\d+)$/))) return renderItem(parseInt(m[1], 10));
    if (path === '/admin/queue') return renderQueue();
    if (path === '/post' || path === '/post/found') return renderPost('found');
    if (path === '/post/lost') return renderPost('lost');

    app.innerHTML = demoBar('') +
      '<div class="page"><div class="card"><p class="hint">No such page. <a href="#/map">Back to the map</a></p></div></div>';
  }

  document.addEventListener('click', function (e) {
    if (!e.target.closest('#demoReset')) return;
    e.preventDefault();
    if (!confirm('Reset the demo data? Any pins you added or moved will be restored.')) return;
    state.items = clone(INITIAL);
    if (location.hash === '#/map' || location.hash === '' || location.hash === '#/') {
      route();
    } else {
      location.hash = '#/map';
    }
    toast('Demo reset.');
  });

  window.addEventListener('hashchange', route);
  route();
})();
