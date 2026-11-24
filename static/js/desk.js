/* Desk console: receive, hand over. One tap each.
   Handing over removes the pin from every map; the row is kept in the database. */
(function () {
  'use strict';

  var deskId = window.DESK_ID;
  var key = window.DESK_KEY;
  var toastEl = document.getElementById('toast');

  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastEl._t);
    toastEl._t = setTimeout(function () { toastEl.classList.remove('show'); }, 2200);
  }

  function refill(listId, emptyText) {
    var list = document.getElementById(listId);
    if (!list) return;
    list.querySelectorAll('.empty').forEach(function (n) { n.remove(); });
    if (!list.querySelector('.rowitem')) {
      var p = document.createElement('p');
      p.className = 'empty';
      p.textContent = emptyText;
      list.appendChild(p);
    }
  }

  document.addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-act]');
    if (!btn) return;
    var row = btn.closest('.rowitem');
    if (!row) return;

    var itemId = row.dataset.id;
    var action = btn.dataset.act;
    var url = '/api/desk/' + deskId + '/' + action + '/' + itemId +
              '?key=' + encodeURIComponent(key);

    btn.disabled = true;
    fetch(url, { method: 'POST' })
      .then(function (r) { return r.json(); })
      .then(function (res) {
        if (!res.ok) {
          toast(res.error || 'That did not work.');
          btn.disabled = false;
          return;
        }

        if (action === 'receive') {
          toast('Received. Now on the shelf.');
          btn.outerHTML = '<button class="btn primary" data-act="handover">\u2713 Handed over</button>';
          row.classList.add('leaving');
          setTimeout(function () {
            row.classList.remove('leaving');
            document.getElementById('shelf').prepend(row);
            refill('incoming', 'Nothing on its way.');
            refill('shelf', 'Shelf is empty.');
          }, 220);
        } else {
          toast('Handed over. The pin is gone from every map.');
          row.classList.add('leaving');
          setTimeout(function () {
            row.remove();
            refill('shelf', 'Shelf is empty.');
          }, 220);
        }
      })
      .catch(function () {
        toast('Network problem.');
        btn.disabled = false;
      });
  });
})();
