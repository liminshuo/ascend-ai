/** 亲和原则 · 原则导航（主题 + 细项折叠；线性 Arrow） */
(function () {
  var NAV = {
    problems: [
      { group: "读不懂", id: "content-image", href: "problems-content-image.html", label: "图片语义缺失" },
      { group: null, id: "content-hotzone", href: "problems-content-hotzone.html", label: "热区信息缺失" },
      { group: null, id: "content-table", href: "problems-content-table.html", label: "表格语义缺失" },
      { group: null, id: "content-code", href: "problems-content-code.html", label: "代码块语义缺失" },
      { group: null, id: "content-note", href: "problems-content-note.html", label: "警示级别缺失" },
      { group: null, id: "content-collapse", href: "problems-content-collapse.html", label: "折叠隐藏语义", pageIds: ["content-collapse", "content-tab"] }
    ],
    principles: [
      { group: "可达", id: "robots", href: "principles-robots.html", label: "robots.txt 授权许可" },
      { group: null, id: "llms", href: "principles-llms.html", label: "llms.txt 索引入口可发现", pageIds: ["llms", "llms-volume"] },
      { group: null, id: "llms-full", href: "principles-llms-full.html", label: "llms-full.txt 全文可抓取" },
      { group: null, id: "sitemap", href: "principles-sitemap.html", label: "sitemap 路径清单可发现" },
      {
        group: null, id: "site-locate", href: "principles-breadcrumb.html", label: "章节锚点可定位",
        pageIds: ["site-locate", "page-context", "breadcrumb", "neighbor", "section-locate", "section-anchor", "locate"]
      },
      {
        group: "可读", id: "content-retrievable", href: "principles-content-retrievable.html", label: "HTML 页面正文可读",
        pageIds: ["page-readable", "content-retrievable"]
      },
      {
        group: null, id: "format", href: "principles-format.html", label: "Markdown 正文可直取",
        pageIds: ["machine-track", "format", "dual-track", "page-md", "block-md"]
      },
      {
        group: null, id: "carrier", href: "principles-image.html", label: "载体内容可转写",
        pageIds: ["carrier", "nontext", "image", "icon-text", "style-semantic", "media", "structured", "table", "code"],
        children: [
          { id: "image", href: "principles-image.html", label: "图片内容可转写" },
          { id: "media", href: "principles-media.html", label: "音视频内容可转写" },
          { id: "icon-text", href: "principles-icon-text.html", label: "图标含义可读" },
          { id: "style-semantic", href: "principles-style-semantic.html", label: "颜色含义可读" },
          { id: "table", href: "principles-table.html", label: "表格结构可读" },
          { id: "code", href: "principles-code.html", label: "代码块语义可读" }
        ]
      },
      {
        group: null, id: "interactive", href: "principles-hidden.html", label: "交互内容可抓取",
        pageIds: ["interactive", "hidden", "tab", "collapse", "default-visible", "mask-clear", "page-elements", "controls", "control-label", "gui-map"],
        children: [
          { id: "hidden", href: "principles-hidden.html", label: "关键正文不默认隐藏",
            pageIds: ["hidden", "tab", "collapse", "default-visible", "mask-clear"] },
          { id: "control-label", href: "principles-control-label.html", label: "控件名称与值可读",
            pageIds: ["controls", "page-elements", "control-label", "gui-map"] }
        ]
      },
      {
        group: "可理解", id: "doc-structure", href: "principles-hierarchy.html", label: "内容结构可识别",
        pageIds: ["doc-structure", "hierarchy", "noise", "structure-pattern"],
        children: [
          { id: "hierarchy", href: "principles-hierarchy.html", label: "标题层级可识别" },
          { id: "noise", href: "principles-noise.html", label: "推荐内容后置" },
          { id: "structure-pattern", href: "principles-structure-pattern.html", label: "页内结构模式化" }
        ]
      },
      {
        group: null, id: "lifecycle", href: "principles-timeliness.html", label: "必要信息完整",
        pageIds: ["lifecycle", "timeliness", "date-modified", "a2", "structure-metadata"],
        children: [
          { id: "timeliness", href: "principles-timeliness.html", label: "版本与时效信息可识别" },
          { id: "structure-metadata", href: "principles-structure-metadata.html", label: "页面元数据完整一致" }
        ]
      },
      {
        group: null, id: "meaning", href: "principles-link.html", label: "内容含义明确",
        pageIds: ["meaning", "status-word", "note", "link", "term"],
        children: [
          { id: "link", href: "principles-link.html", label: "链接目标可识别" },
          { id: "term", href: "principles-term.html", label: "内容表述清晰可指代" }
        ]
      },
      { group: null, id: "structure-align", href: "principles-structure-align.html", label: "全站规范一致性" },
      {
        group: "可验证", id: "outcome", href: "principles-expected.html", label: "任务结果可确认",
        pageIds: ["outcome", "verify", "expected"]
      },
      {
        group: null, id: "failure-handle", href: "principles-exception.html", label: "失败状态可处理",
        pageIds: ["failure-handle", "default-empty", "exception"]
      },
      {
        group: "实测记录", id: "probe-discover", href: "principles-discover-probe.html", label: "发现层实测",
        pageIds: ["machine-entry-verify", "probe-discover"]
      },
      { group: null, id: "llms-parse", href: "principles-llms-parse.html", label: "根 llms 解析",
        pageIds: ["llms-parse", "llms-parse-mintlify", "llms-parse-mintlify-path", "llms-parse-mintlify-path-cross", "llms-parse-mintlify-path-insight", "llms-parse-nvidia", "llms-parse-nvidia-path", "llms-parse-nvidia-path-cross", "llms-parse-nvidia-path-insight", "llms-parse-hiascend", "llms-parse-root-compare"] },
      { group: null, id: "llms-parse-book", href: "principles-llms-parse-book.html", label: "分册 llms 解析",
        pageIds: ["llms-parse-book", "llms-parse-mintlify-docs", "llms-parse-nvidia-docs", "llms-parse-nvidia-cuda"] },
      { group: null, id: "llms-parse-nvidia-path-sample", href: "principles-llms-parse-nvidia-path-sample.html", label: "材料准备" }
    ],
    "design-system": [
      {
        group: "界面元素亲和", id: "ds-section-anchor", href: "design-system-section-anchor.html", label: "锚点可引用",
        pageIds: ["ds-section-anchor"]
      },
      {
        group: "界面元素亲和", id: "ds-carrier", href: "design-system-carousel.html", label: "载体内容可转写",
        pageIds: ["ds-carrier", "ds-carousel", "ds-image", "ds-icon-text", "ds-style-semantic", "ds-table", "ds-code"],
        children: [
          { id: "ds-carousel", href: "design-system-carousel.html", label: "轮播内容可转写" },
          { id: "ds-image", href: "design-system-image.html", label: "图片内容可转写" },
          { id: "ds-icon-text", href: "design-system-icon-text.html", label: "图标含义可读" },
          { id: "ds-style-semantic", href: "design-system-style-semantic.html", label: "颜色含义可读" },
          { id: "ds-table", href: "design-system-table.html", label: "表格结构可读" },
          { id: "ds-code", href: "design-system-code.html", label: "代码块语义可读" }
        ]
      },
      {
        group: "界面元素亲和", id: "ds-interactive", href: "design-system-control-label.html", label: "交互内容可抓取",
        pageIds: ["ds-interactive", "ds-control-label"],
        children: [
          { id: "ds-control-label", href: "design-system-control-label.html", label: "控件名称与值可读" }
        ]
      },
      {
        group: "知识内容亲和", id: "ds-format", href: "design-system-format.html", label: "Markdown 正文可读",
        pageIds: ["ds-format"]
      },
      {
        group: "知识内容亲和", id: "ds-doc-structure", href: "design-system-hierarchy.html", label: "内容结构可识别",
        pageIds: ["ds-doc-structure", "ds-hierarchy", "ds-structure-pattern", "ds-abstract", "ds-faq"],
        children: [
          { id: "ds-hierarchy", href: "design-system-hierarchy.html", label: "标题层级可识别" },
          { id: "ds-structure-pattern", href: "design-system-structure-pattern.html", label: "页内结构模式化" },
          { id: "ds-abstract", href: "design-system-abstract.html", label: "文章摘要可识别" },
          { id: "ds-faq", href: "design-system-faq.html", label: "问答结构可识别" }
        ]
      },
      {
        group: "知识内容亲和", id: "ds-lifecycle", href: "design-system-timeliness.html", label: "必要信息完整",
        pageIds: ["ds-lifecycle", "ds-timeliness"],
        children: [
          { id: "ds-timeliness", href: "design-system-timeliness.html", label: "版本与时效信息可识别" }
        ]
      },
      {
        group: "知识内容亲和", id: "ds-meaning", href: "design-system-link.html", label: "内容含义明确",
        pageIds: ["ds-meaning", "ds-link"],
        children: [
          { id: "ds-link", href: "design-system-link.html", label: "链接目标可识别" }
        ]
      },
      {
        group: "知识内容亲和", id: "ds-outcome", href: "design-system-expected.html", label: "任务结果可确认",
        pageIds: ["ds-outcome", "ds-expected"]
      },
      { group: "知识内容亲和", id: "ds-structure-align", href: "design-system-structure-align.html", label: "全站规范一致性",
        pageIds: ["ds-structure-align"] }
    ],
    dlc: [
      { group: null, id: "dlc-llms", href: "dlc-llms.html", label: "llms.txt 索引" },
      { group: null, id: "dlc-path", href: "dlc-path.html", label: "学习路径" },
      { group: null, id: "dlc-course", href: "dlc-course.html", label: "学习课程" },
      { group: null, id: "dlc-cert", href: "dlc-cert.html", label: "开发者认证" },
      { group: null, id: "dlc-microcert", href: "dlc-microcert.html", label: "微认证" },
      { group: null, id: "dlc-readme", href: "dlc-readme.html", label: "README", below: true },
      { group: null, id: "dlc-example", href: "dlc-example.html", label: "学习旅程地图示例", below: true }
    ]
  };

  NAV["design-system-ucd"] = (function remap(items) {
    function href(h) {
      if (!h) return h;
      if (h === "design-system.html") return "design-system-ucd.html";
      if (h.indexOf("design-system-") === 0) return h.replace("design-system-", "design-system-ucd-");
      return h;
    }
    var nav = items.map(function (item) {
      var copy = {};
      Object.keys(item).forEach(function (k) { copy[k] = item[k]; });
      copy.href = href(item.href);
      if (item.pageIds) copy.pageIds = item.pageIds.slice();
      if (item.children) {
        copy.children = item.children.map(function (ch) {
          var c = {};
          Object.keys(ch).forEach(function (k) { c[k] = ch[k]; });
          c.href = href(ch.href);
          if (ch.pageIds) c.pageIds = ch.pageIds.slice();
          return c;
        });
      }
      return copy;
    });
    nav.forEach(function (item) {
      if (item.id === "ds-carrier") {
        item.pageIds = (item.pageIds || []).concat(["ds-media"]);
        item.children.splice(2, 0, {
          id: "ds-media",
          href: "design-system-ucd-media.html",
          label: "音视频内容可转写"
        });
      }
      if (item.id === "ds-interactive") {
        item.href = "design-system-ucd-hidden.html";
        item.pageIds = ["ds-interactive", "ds-hidden", "ds-control-label"];
        item.children = [
          { id: "ds-hidden", href: "design-system-ucd-hidden.html", label: "关键正文不默认隐藏", pageIds: ["ds-hidden"] },
          { id: "ds-control-label", href: "design-system-ucd-control-label.html", label: "控件名称与值可读", pageIds: ["ds-control-label"] }
        ];
      }
      if (item.id === "ds-lifecycle") {
        item.pageIds = ["ds-lifecycle", "ds-timeliness", "ds-structure-metadata"];
        item.children = item.children.concat([{
          id: "ds-structure-metadata",
          href: "design-system-ucd-structure-metadata.html",
          label: "页面元数据完整一致",
          pageIds: ["ds-structure-metadata"]
        }]);
      }
    });
    nav.push({
      group: "可读",
      id: "ds-content-retrievable",
      href: "design-system-ucd-content-retrievable.html",
      label: "HTML 页面正文可读",
      pageIds: ["ds-content-retrievable"]
    });
    nav.push({
      group: null,
      id: "ds-exception",
      href: "design-system-ucd-exception.html",
      label: "失败状态可处理",
      pageIds: ["ds-exception"]
    });
    nav = [
      { group: "可达", id: "ds-robots", href: "design-system-ucd-robots.html", label: "robots.txt 授权许可声明" },
      { group: null, id: "ds-llms", href: "design-system-ucd-llms.html", label: "llms.txt 索引目录可发现" },
      { group: null, id: "ds-sitemap", href: "design-system-ucd-sitemap.html", label: "Sitemap 路径清单可发现" }
    ].concat(nav);
    var ucdGroup = {
      "ds-robots": "可达",
      "ds-content-retrievable": "可读",
      "ds-doc-structure": "可理解",
      "ds-outcome": "可验证"
    };
    var ucdOrder = {
      "ds-robots": 0,
      "ds-llms": 1,
      "ds-sitemap": 2,
      "ds-section-anchor": 3,
      "ds-content-retrievable": 4,
      "ds-carrier": 5,
      "ds-interactive": 6,
      "ds-format": 7,
      "ds-doc-structure": 8,
      "ds-lifecycle": 9,
      "ds-meaning": 10,
      "ds-structure-align": 11,
      "ds-outcome": 12,
      "ds-exception": 13
    };
    nav.forEach(function (item) {
      item.group = ucdGroup.hasOwnProperty(item.id) ? ucdGroup[item.id] : null;
    });
    nav.sort(function (a, b) {
      var oa = ucdOrder.hasOwnProperty(a.id) ? ucdOrder[a.id] : 99;
      var ob = ucdOrder.hasOwnProperty(b.id) ? ucdOrder[b.id] : 99;
      return oa - ob;
    });
    return nav;
  })(NAV["design-system"]);

  var module = document.body.getAttribute("data-module");
  var page = document.body.getAttribute("data-page");
  var SURFACE_KEY = "geo-nav-surface";
  var surface = "";
  try { surface = sessionStorage.getItem(SURFACE_KEY) || ""; } catch (e) {}
  function collectIds(list) {
    var ids = {};
    (list || []).forEach(function (item) {
      ids[item.id] = true;
      (item.pageIds || []).forEach(function (id) { ids[id] = true; });
      (item.children || []).forEach(function (ch) {
        ids[ch.id] = true;
        (ch.pageIds || []).forEach(function (id) { ids[id] = true; });
      });
    });
    return ids;
  }
  if (module === "principles" && surface === "design-system" && collectIds(NAV["design-system"])[page]) {
    module = "design-system";
  }
  var items = NAV[module];
  var aside = document.getElementById("module-sidebar");
  if (!aside) return;
  if (!items || !items.length) {
    aside.remove();
    return;
  }

  // 一级菜单无独立页：链接一律指向首个二级
  items.forEach(function (item) {
    if (item.children && item.children.length) {
      item.href = item.children[0].href;
    }
  });

  var STORE_KEY = module === "design-system-ucd" ? "ds-ucd-nav-open" : (module === "design-system" ? "ds-nav-open" : (module === "dlc" ? "dlc-nav-open" : "aff-nav-open"));
  var openMap = {};
  try {
    openMap = JSON.parse(sessionStorage.getItem(STORE_KEY) || "{}") || {};
  } catch (e) {
    openMap = {};
  }

  function navItemActive(item) {
    if (item.id === page) return true;
    if (item.pageIds && item.pageIds.indexOf(page) !== -1) return true;
    return childActive(item);
  }

  function childActive(child) {
    if (child.pageIds && child.pageIds.indexOf(page) !== -1) return true;
    if (child.id === page) return true;
    var href = child.href || "";
    var hashIdx = href.indexOf("#");
    if (hashIdx === -1) return false;
    var file = href.slice(0, hashIdx);
    var hash = href.slice(hashIdx);
    var path = location.pathname || "";
    var onFile = !file || path === file || path.endsWith("/" + file) || path.endsWith(file);
    return onFile && location.hash === hash;
  }

  function isOpen(item) {
    // 用户显式收起/展开优先；否则当前主题默认展开
    if (Object.prototype.hasOwnProperty.call(openMap, item.id)) return !!openMap[item.id];
    if (navItemActive(item) && item.children && item.children.length) return true;
    return false;
  }

  function setOpen(li, openNow) {
    if (!li) return;
    li.classList.toggle("is-open", openNow);
    var fold = li.querySelector(".nav-fold");
    if (fold) fold.setAttribute("aria-expanded", openNow ? "true" : "false");
    var sub = li.querySelector(".nav-sub");
    if (sub) sub.hidden = !openNow;
    var id = li.getAttribute("data-nav-id");
    if (id) {
      openMap[id] = openNow;
      try {
        sessionStorage.setItem(STORE_KEY, JSON.stringify(openMap));
      } catch (err) {}
    }
    syncExpandAllBtn();
  }

  function allParentsOpen() {
    var nodes = aside.querySelectorAll(".sidebar-phase-nav:not(.sidebar-module-title) .nav-item.has-children");
    if (!nodes.length) return false;
    for (var i = 0; i < nodes.length; i++) {
      if (!nodes[i].classList.contains("is-open")) return false;
    }
    return true;
  }

  function setAllParentsOpen(openNow) {
    aside.querySelectorAll(".sidebar-phase-nav:not(.sidebar-module-title) .nav-item.has-children").forEach(function (li) {
      li.classList.toggle("is-open", openNow);
      var fold = li.querySelector(".nav-fold");
      if (fold) fold.setAttribute("aria-expanded", openNow ? "true" : "false");
      var sub = li.querySelector(".nav-sub");
      if (sub) sub.hidden = !openNow;
      var id = li.getAttribute("data-nav-id");
      if (id) openMap[id] = openNow;
    });
    try {
      sessionStorage.setItem(STORE_KEY, JSON.stringify(openMap));
    } catch (err) {}
    syncExpandAllBtn();
  }

  function syncExpandAllBtn() {
    var btn = aside.querySelector(".nav-expand-all");
    if (!btn) return;
    var allOpen = allParentsOpen();
    btn.classList.toggle("is-all-open", allOpen);
    btn.setAttribute("aria-expanded", allOpen ? "true" : "false");
    btn.setAttribute("aria-label", allOpen ? "收起全部一级菜单" : "展开全部一级菜单");
    btn.title = allOpen ? "收起全部" : "展开全部";
  }

  var EXTRA_GROUPS = { "实测记录": true };
  var extraGroup = null;
  items.forEach(function (item) {
    if (item.group) extraGroup = EXTRA_GROUPS[item.group] ? item.group : null;
    item.extraGroup = extraGroup;
  });

  function setSettingsOpen(open) {
    var wrap = aside.querySelector(".nav-settings-wrap");
    var btn = aside.querySelector(".nav-settings");
    var panel = aside.querySelector(".nav-settings-panel");
    if (!wrap || !btn || !panel) return;
    wrap.classList.toggle("is-open", open);
    btn.setAttribute("aria-expanded", open ? "true" : "false");
    panel.hidden = !open;
  }

  var html = "";
  if (module === "principles") {
    html += "<ul class=\"sidebar-nav sidebar-phase-nav sidebar-module-title\">";
    html += "<li class=\"nav-group-label nav-group-label--toggle\">";
    html += "<span class=\"nav-group-label-text\">亲和原则</span>";
    html += "<span class=\"nav-title-actions\">";
    html += "<span class=\"nav-settings-wrap\">";
    html += "<button type=\"button\" class=\"nav-settings\" aria-expanded=\"false\" aria-haspopup=\"true\" aria-controls=\"nav-scene-menu\" aria-label=\"设置\" title=\"设置\">";
    html += "<img class=\"nav-settings-icon\" src=\"assets/icons/nav-settings.png\" width=\"14\" height=\"14\" alt=\"\" aria-hidden=\"true\">";
    html += "</button>";
    html += "<div class=\"nav-settings-panel\" id=\"nav-scene-menu\" hidden role=\"menu\" aria-label=\"设置\">";
    var extraLast = null;
    items.forEach(function (item) {
      if (!item.extraGroup) return;
      if (item.extraGroup !== extraLast) {
        if (extraLast) html += "<div class=\"nav-settings-sep\" role=\"separator\"></div>";
        html += "<div class=\"nav-settings-heading\">" + item.extraGroup + "</div>";
        extraLast = item.extraGroup;
      }
      var extraActive = navItemActive(item);
      html += "<a class=\"nav-settings-link" + (extraActive ? " is-active" : "") + "\" role=\"menuitem\" href=\"" + item.href + "\">" + item.label + "</a>";
    });
    if (extraLast) html += "<div class=\"nav-settings-sep\" role=\"separator\"></div>";
    html += "<a class=\"nav-settings-link\" role=\"menuitem\" href=\"design-guide-image-text.html\">设计模式</a>";
    html += "</div>";
    html += "</span>";
    html += "<button type=\"button\" class=\"nav-expand-all\" aria-expanded=\"false\" aria-label=\"展开全部一级菜单\" title=\"展开/收起全部\">";
    html += "<img class=\"nav-expand-all-icon nav-expand-all-icon--expand\" src=\"assets/icons/nav-expand-all.png\" width=\"14\" height=\"14\" alt=\"\" aria-hidden=\"true\">";
    html += "<img class=\"nav-expand-all-icon nav-expand-all-icon--collapse\" src=\"assets/icons/nav-collapse-all.png\" width=\"14\" height=\"14\" alt=\"\" aria-hidden=\"true\">";
    html += "</button>";
    html += "</span>";
    html += "</li>";
    html += "<li><a href=\"principles-background.html\"" + (page === "background" ? " class=\"active\"" : "") + ">设计背景</a></li>";
    html += "<li><a href=\"principles-overview.html\"" + (page === "overview" ? " class=\"active\"" : "") + ">设计原则</a></li>";
    html += "<li><a href=\"principles-full-catalog.html\"" + (page === "full-catalog" ? " class=\"active\"" : "") + ">全量亲和原则</a></li>";
    html += "</ul>";
  } else if (module === "design-system" || module === "design-system-ucd") {
    var dsTitle = module === "design-system-ucd" ? "设计系统（UCD）" : "设计系统（3MS）";
    var dsHome = module === "design-system-ucd" ? "design-system-ucd.html" : "design-system.html";
    html += "<ul class=\"sidebar-nav sidebar-phase-nav sidebar-module-title\">";
    html += "<li class=\"nav-group-label nav-group-label--toggle\">";
    html += "<span class=\"nav-group-label-text\">" + dsTitle + "</span>";
    html += "<span class=\"nav-title-actions\">";
    html += "<button type=\"button\" class=\"nav-expand-all\" aria-expanded=\"false\" aria-label=\"展开全部一级菜单\" title=\"展开/收起全部\">";
    html += "<img class=\"nav-expand-all-icon nav-expand-all-icon--expand\" src=\"assets/icons/nav-expand-all.png\" width=\"14\" height=\"14\" alt=\"\" aria-hidden=\"true\">";
    html += "<img class=\"nav-expand-all-icon nav-expand-all-icon--collapse\" src=\"assets/icons/nav-collapse-all.png\" width=\"14\" height=\"14\" alt=\"\" aria-hidden=\"true\">";
    html += "</button>";
    html += "</span>";
    html += "</li>";
    if (module === "design-system-ucd") {
      html += "<li><a href=\"design-system-ucd-principles.html\"" + (page === "principles" ? " class=\"active\"" : "") + ">亲和设计原则</a></li>";
    }
    html += "<li><a href=\"" + dsHome + "\"" + (page === "home" ? " class=\"active\"" : "") + ">设计项总览</a></li>";
    html += "</ul>";
  } else if (module === "problems") {
    html += "<ul class=\"sidebar-nav sidebar-phase-nav sidebar-module-title\">";
    html += "<li class=\"nav-group-label\">内容载体实测</li>";
    html += "<li><a href=\"community-ui.html\">← 返回组件清单</a></li>";
    html += "</ul>";
  }

  function renderNavItem(item) {
    var hasKids = item.children && item.children.length;
    var active = navItemActive(item);
    var open = hasKids && isOpen(item);
    var liClass = "nav-item" + (hasKids ? " has-children" : "") + (open ? " is-open" : "");
    var out = "<li class=\"" + liClass + "\" data-nav-id=\"" + item.id + "\">";

    if (hasKids) {
      out += "<div class=\"nav-row\">";
      out += "<a class=\"nav-link" + (active && !item.children.some(childActive) ? " active" : "") + (active ? " is-current" : "") + "\" href=\"" + item.href + "\">" + item.label + "</a>";
      out += "<button type=\"button\" class=\"nav-fold\" aria-expanded=\"" + (open ? "true" : "false") + "\" aria-label=\"展开或收起「" + item.label + "」\"></button>";
      out += "</div>";
      out += "<ul class=\"nav-sub\"" + (open ? "" : " hidden") + ">";
      item.children.forEach(function (child) {
        var ca = childActive(child) ? " class=\"active\"" : "";
        out += "<li><a href=\"" + child.href + "\"" + ca + ">" + child.label + "</a></li>";
      });
      out += "</ul>";
    } else {
      out += "<a href=\"" + item.href + "\"" + (active ? " class=\"active\"" : "") + ">" + item.label + "</a>";
    }
    out += "</li>";
    return out;
  }

  html += "<ul class=\"sidebar-nav sidebar-phase-nav\">";
  var lastGroup = null;
  var belowItems = [];
  items.forEach(function (item) {
    if (item.extraGroup) return;
    if (item.below) {
      belowItems.push(item);
      return;
    }
    if (item.group && item.group !== lastGroup) {
      html += "<li class=\"nav-group-label\">" + item.group + "</li>";
      lastGroup = item.group;
    }
    html += renderNavItem(item);
  });
  html += "</ul>";

  if (belowItems.length) {
    html += "<ul class=\"sidebar-nav sidebar-phase-nav sidebar-nav-below\">";
    belowItems.forEach(function (item) {
      html += renderNavItem(item);
    });
    html += "</ul>";
  }

  aside.className = "sidebar";
  aside.innerHTML = html;

  aside.querySelectorAll(".nav-item.has-children").forEach(function (li) {
    var subActive = li.querySelector(".nav-sub a.active");
    var link = li.querySelector(".nav-link");
    if (subActive && link) link.classList.add("is-current");
  });

  window.addEventListener("hashchange", function () {
    aside.querySelectorAll(".sidebar-phase-nav:not(.sidebar-module-title) a[href*='#']").forEach(function (a) {
      var href = a.getAttribute("href") || "";
      var hashIdx = href.indexOf("#");
      if (hashIdx === -1) return;
      var file = href.slice(0, hashIdx);
      var hash = href.slice(hashIdx);
      var path = location.pathname || "";
      var onFile = !file || path === file || path.endsWith("/" + file) || path.endsWith(file);
      a.classList.toggle("active", onFile && location.hash === hash);
    });
    aside.querySelectorAll(".nav-item.has-children").forEach(function (li) {
      var link = li.querySelector(".nav-link");
      if (!link) return;
      var subActive = li.querySelector(".nav-sub a.active");
      link.classList.toggle("is-current", !!subActive || link.classList.contains("active"));
    });
  });

  function pathEndsWith(href) {
    if (!href) return false;
    var path = location.pathname || "";
    return path === href || path.endsWith("/" + href) || path.endsWith(href);
  }

  aside.addEventListener("click", function (e) {
    if (!e.target.closest(".nav-settings-wrap")) setSettingsOpen(false);

    var extraLink = e.target.closest(".nav-settings-link");
    if (extraLink) {
      setSettingsOpen(false);
      return;
    }

    var settings = e.target.closest(".nav-settings");
    if (settings) {
      e.preventDefault();
      e.stopPropagation();
      var wrap = settings.closest(".nav-settings-wrap");
      setSettingsOpen(!(wrap && wrap.classList.contains("is-open")));
      return;
    }

    var expandAll = e.target.closest(".nav-expand-all");
    if (expandAll) {
      e.preventDefault();
      e.stopPropagation();
      setSettingsOpen(false);
      setAllParentsOpen(!allParentsOpen());
      return;
    }

    var fold = e.target.closest(".nav-fold");
    if (fold) {
      e.preventDefault();
      e.stopPropagation();
      var liFold = fold.closest(".nav-item");
      setOpen(liFold, !liFold.classList.contains("is-open"));
      return;
    }

    var parentLink = e.target.closest("a.nav-link");
    if (parentLink) {
      var li = parentLink.closest(".nav-item.has-children");
      if (li) {
        // 一级点击：展开并进入首个二级（href 已指向 children[0]）
        var id = li.getAttribute("data-nav-id");
        if (id) {
          openMap[id] = true;
          try {
            sessionStorage.setItem(STORE_KEY, JSON.stringify(openMap));
          } catch (err3) {}
        }
        setOpen(li, true);
        var href = parentLink.getAttribute("href") || "";
        var file = href.split("#")[0];
        var hashIdx = href.indexOf("#");
        var hash = hashIdx >= 0 ? href.slice(hashIdx) : "";
        if (pathEndsWith(file) && (!hash || location.hash === hash)) {
          e.preventDefault();
          try {
            sessionStorage.setItem("aff-sidebar-scroll", String(aside.scrollTop));
          } catch (err0) {}
          return;
        }
      }
    }

    var a = e.target.closest("a[href]");
    if (!a || a.getAttribute("href").charAt(0) === "#") return;
    if (module === "design-system" || module === "design-system-ucd") {
      try { sessionStorage.setItem(SURFACE_KEY, module); } catch (errDs) {}
    }
    if (module === "dlc") {
      try { sessionStorage.setItem(SURFACE_KEY, "dlc"); } catch (errDlc) {}
    }
    try {
      sessionStorage.setItem("aff-sidebar-scroll", String(aside.scrollTop));
    } catch (err2) {}
  });

  if (module === "principles" || module === "design-system" || module === "design-system-ucd" || module === "dlc") {
    document.documentElement.style.scrollBehavior = "auto";
    if ("scrollRestoration" in history) history.scrollRestoration = "manual";
    window.scrollTo(0, 0);
    try {
      var saved = sessionStorage.getItem("aff-sidebar-scroll");
      if (saved != null) aside.scrollTop = Number(saved) || 0;
    } catch (err) {}
    syncExpandAllBtn();
    if (module === "principles") {
      document.addEventListener("click", function (ev) {
        if (!ev.target.closest(".nav-settings-wrap")) setSettingsOpen(false);
      });
      document.addEventListener("keydown", function (ev) {
        if (ev.key === "Escape") setSettingsOpen(false);
      });
    }
  }
})();
