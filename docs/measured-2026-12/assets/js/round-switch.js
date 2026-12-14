(function () {
  var title = document.querySelector('.detail-head-bar .modal-title');
  if (!title || title.closest('[data-round-switch]')) return;

  var path = (location.pathname || '').replace(/\\/g, '/');
  var match = path.match(/measured-2026-(06|12)/);
  if (!match) return;
  var current = match[1];
  var file = path.split('/').pop() || 'problems-answer-search.html';
  if (!/\.html$/i.test(file)) file = 'problems-answer-search.html';

  var rounds = [
    { id: '06', name: '2026年6月' },
    { id: '12', name: '2026年12月' }
  ];
  var currentRound = rounds.filter(function (r) { return r.id === current; })[0] || rounds[1];

  var style = document.createElement('style');
  style.textContent = [
    '.detail-head-bar.round-switch-ready { overflow: visible; }',
    '.round-switch { position: relative; display: inline-flex; align-items: center; min-width: 0; }',
    '.round-switch-btn { display: inline-flex; align-items: center; gap: 4px; margin: 0; padding: 2px 4px 2px 0; border: 0; background: transparent; color: inherit; font: inherit; font-size: 15px; font-weight: 600; line-height: 1.2; white-space: nowrap; cursor: pointer; }',
    '.round-switch-btn:hover { color: var(--accent, #155eef); }',
    '.round-switch-caret { width: 14px; height: 14px; flex-shrink: 0; opacity: .5; transition: transform .15s; }',
    '.round-switch-btn[aria-expanded="true"] .round-switch-caret { transform: rotate(180deg); opacity: .8; }',
    '.round-switch-menu { position: absolute; top: calc(100% + 8px); left: 0; z-index: 120; min-width: 168px; margin: 0; padding: 6px; list-style: none; background: #fff; border: 1px solid var(--line, #e4e9f1); border-radius: 8px; box-shadow: 0 8px 24px rgba(16,24,40,.12); }',
    '.round-switch-menu[hidden] { display: none; }',
    '.round-switch-menu a { display: block; padding: 8px 10px; border-radius: 6px; text-decoration: none; color: var(--text, #1d2939); font-size: 14px; font-weight: 500; }',
    '.round-switch-menu a:hover { background: var(--panel2, #f4f7fb); }',
    '.round-switch-menu a[aria-current="true"] { color: var(--accent, #155eef); font-weight: 600; }'
  ].join('\n');
  document.head.appendChild(style);

  var bar = document.querySelector('.detail-head-bar');
  if (bar) bar.classList.add('round-switch-ready');

  var wrap = document.createElement('div');
  wrap.className = 'round-switch';
  wrap.setAttribute('data-round-switch', '');

  var btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'round-switch-btn';
  btn.setAttribute('aria-expanded', 'false');
  btn.setAttribute('aria-haspopup', 'listbox');
  btn.setAttribute('aria-label', '切换实测轮次');
  btn.innerHTML = '<span>实测记录 · ' + currentRound.name + '</span>' +
    '<svg class="round-switch-caret" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M6 9l6 6 6-6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  var menu = document.createElement('ul');
  menu.className = 'round-switch-menu';
  menu.setAttribute('role', 'listbox');
  menu.hidden = true;
  menu.innerHTML = rounds.map(function (r) {
    var href = '../measured-2026-' + r.id + '/' + file;
    var cur = r.id === current ? ' aria-current="true"' : '';
    return '<li role="option"><a href="' + href + '"' + cur + '>' + r.name + '</a></li>';
  }).join('');

  function close() {
    btn.setAttribute('aria-expanded', 'false');
    menu.hidden = true;
  }
  function open() {
    btn.setAttribute('aria-expanded', 'true');
    menu.hidden = false;
  }

  btn.addEventListener('click', function (e) {
    e.stopPropagation();
    if (menu.hidden) open(); else close();
  });
  document.addEventListener('click', close);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') close();
  });
  menu.addEventListener('click', function (e) { e.stopPropagation(); });

  wrap.appendChild(btn);
  wrap.appendChild(menu);
  title.replaceWith(wrap);
})();
