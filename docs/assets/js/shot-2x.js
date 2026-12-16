(function () {
  var STAGE_SEL = "#types .an-stage[data-shot], #anatomy .an-stage[data-shot], #anatomy .file-sample[data-shot]";
  var SCALE = 2;

  function originOf(el) {
    return el.getBoundingClientRect();
  }

  function box(el, origin) {
    var r = el.getBoundingClientRect();
    return {
      x: r.left - origin.left,
      y: r.top - origin.top,
      w: r.width,
      h: r.height
    };
  }

  function ownText(el) {
    var t = "";
    el.childNodes.forEach(function (n) {
      if (n.nodeType === 3) t += n.textContent;
    });
    return t.trim();
  }

  function fontOf(el) {
    var cs = getComputedStyle(el);
    return cs.fontWeight + " " + cs.fontSize + " " + cs.fontFamily;
  }

  function roundPath(ctx, x, y, w, h, r) {
    var rr = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr);
    ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr);
    ctx.closePath();
  }

  function fillRound(ctx, x, y, w, h, r, color) {
    ctx.fillStyle = color;
    roundPath(ctx, x, y, w, h, r);
    ctx.fill();
  }

  function drawCenteredText(ctx, text, x, y, el) {
    var cs = getComputedStyle(el);
    ctx.fillStyle = cs.color;
    ctx.font = fontOf(el);
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, x, y);
  }

  function drawLeftText(ctx, text, b, el) {
    var cs = getComputedStyle(el);
    ctx.fillStyle = cs.color;
    ctx.font = fontOf(el);
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(text, b.x, b.y + b.h / 2);
  }

  function waitImage(img) {
    if (!img) return Promise.resolve();
    if (img.complete && img.naturalWidth) return Promise.resolve();
    if (img.decode) return img.decode().catch(function () {});
    return new Promise(function (resolve) {
      img.addEventListener("load", resolve, { once: true });
      img.addEventListener("error", resolve, { once: true });
    });
  }

  function visibleText(el) {
    var t = "";
    el.childNodes.forEach(function (n) {
      if (n.nodeType === 3) t += n.textContent;
      else if (n.nodeType === 1 && !n.classList.contains("llms-pin")) t += n.textContent;
    });
    return t.replace(/\s+/g, " ").trim();
  }

  function wrapLines(ctx, text, maxWidth) {
    var lines = [];
    var line = "";
    for (var i = 0; i < text.length; i++) {
      var test = line + text[i];
      if (line && ctx.measureText(test).width > maxWidth) {
        lines.push(line);
        line = text[i];
      } else line = test;
    }
    if (line) lines.push(line);
    return lines;
  }

  function drawWrapped(ctx, text, b, el) {
    if (!text) return;
    var cs = getComputedStyle(el);
    var lh = parseFloat(cs.lineHeight) || 20;
    ctx.fillStyle = cs.color;
    ctx.font = fontOf(el);
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    wrapLines(ctx, text, Math.max(8, b.w)).forEach(function (line, i) {
      ctx.fillText(line, b.x, b.y + i * lh);
    });
  }

  function paintCodeText(ctx, root, origin) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    var node;
    while ((node = walker.nextNode())) {
      if (!node.textContent) continue;
      var parent = node.parentElement;
      if (!parent) continue;
      var range = document.createRange();
      range.selectNodeContents(node);
      var rects = range.getClientRects();
      if (!rects.length) continue;
      var cs = getComputedStyle(parent);
      ctx.fillStyle = cs.color;
      ctx.font = fontOf(parent);
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      var lines = node.textContent.split("\n");
      var ri = 0;
      for (var i = 0; i < lines.length; i++) {
        if (i === lines.length - 1 && lines[i] === "") continue;
        var r = rects[ri++];
        if (!r) break;
        if (lines[i]) ctx.fillText(lines[i], r.left - origin.left, r.top - origin.top);
      }
    }
  }

  function paintCodeStage(ctx, stage, origin) {
    var cs = getComputedStyle(stage);
    var radius = parseFloat(cs.borderRadius) || 8;
    fillRound(ctx, 0, 0, origin.width, origin.height, radius, cs.backgroundColor || "#1e1e1e");
    paintCodeText(ctx, stage.querySelector("code") || stage, origin);
  }

  function paintFigStage(ctx, stage, origin) {
    var card = stage.querySelector(".an-chrome, .anchor-card");
    if (!card) return;
    var c = box(card, origin);
    var cs = getComputedStyle(card);
    var radius = parseFloat(cs.borderRadius) || 8;
    var bg = cs.backgroundColor;
    if (!bg || bg === "transparent" || bg === "rgba(0, 0, 0, 0)") bg = "#fff";
    fillRound(ctx, c.x, c.y, c.w, c.h, radius, bg);

    card.querySelectorAll("img").forEach(function (img) {
      if (!img.naturalWidth) return;
      var ib = box(img, origin);
      ctx.drawImage(img, ib.x, ib.y, ib.w, ib.h);
    });

    [".an-h", ".an-suite-h", ".anchor-h"].forEach(function (sel) {
      var el = card.querySelector(sel);
      if (!el) return;
      var t = visibleText(el);
      var b = box(el, origin);
      var ecs = getComputedStyle(el);
      ctx.fillStyle = ecs.color;
      ctx.font = fontOf(el);
      ctx.textAlign = ecs.textAlign === "center" ? "center" : "left";
      ctx.textBaseline = "middle";
      ctx.fillText(t, ecs.textAlign === "center" ? b.x + b.w / 2 : b.x, b.y + b.h / 2);
    });

    card.querySelectorAll(".an-fig-cap").forEach(function (cap) {
      drawWrapped(ctx, visibleText(cap), box(cap, origin), cap);
    });

    stage.querySelectorAll(".llms-pin").forEach(function (pin) {
      var ink = getComputedStyle(pin).color || "#191919";
      var leader = pin.querySelector(".anno-leader");
      var num = pin.querySelector(".anno-num");
      var cap = pin.querySelector(".anno-cap");
      if (leader) {
        var s = box(leader, origin);
        ctx.fillStyle = ink;
        ctx.fillRect(s.x, s.y, s.w, Math.max(1.5, s.h));
        ctx.beginPath();
        ctx.arc(s.x + s.w, s.y + s.h / 2, 2.5, 0, Math.PI * 2);
        ctx.fill();
      }
      if (num) {
        var n = box(num, origin);
        ctx.fillStyle = getComputedStyle(num).backgroundColor || ink;
        ctx.beginPath();
        ctx.arc(n.x + n.w / 2, n.y + n.h / 2, Math.min(n.w, n.h) / 2, 0, Math.PI * 2);
        ctx.fill();
        drawCenteredText(ctx, ownText(num), n.x + n.w / 2, n.y + n.h / 2, num);
      }
      if (cap) drawLeftText(ctx, ownText(cap) || cap.textContent.trim(), box(cap, origin), cap);
    });
  }

  function transparent(bg) {
    return !bg || bg === "transparent" || bg === "rgba(0, 0, 0, 0)";
  }

  var SVG_STYLE_PROPS = [
    "fill",
    "stroke",
    "stroke-width",
    "stroke-linecap",
    "stroke-linejoin",
    "stroke-miterlimit",
    "stroke-dasharray",
    "stroke-dashoffset",
    "stroke-opacity",
    "fill-opacity",
    "fill-rule",
    "opacity",
    "color",
    "display",
    "visibility"
  ];

  function cloneSvgForPaint(svg) {
    var clone = svg.cloneNode(true);
    function walk(src, dst) {
      if (src.nodeType !== 1 || dst.nodeType !== 1) return;
      var cs = getComputedStyle(src);
      SVG_STYLE_PROPS.forEach(function (p) {
        dst.style.setProperty(p, cs.getPropertyValue(p));
      });
      var sc = src.children;
      var dc = dst.children;
      for (var i = 0; i < sc.length && i < dc.length; i++) walk(sc[i], dc[i]);
    }
    walk(svg, clone);
    var cs = getComputedStyle(svg);
    var w = parseFloat(cs.width) || svg.getBoundingClientRect().width;
    var h = parseFloat(cs.height) || svg.getBoundingClientRect().height;
    clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    clone.setAttribute("viewBox", svg.getAttribute("viewBox") || "0 0 24 24");
    clone.setAttribute("preserveAspectRatio", "xMidYMid meet");
    clone.setAttribute("width", String(w));
    clone.setAttribute("height", String(h));
    clone.style.margin = "0";
    clone.style.position = "static";
    clone.style.transform = "none";
    clone.style.width = w + "px";
    clone.style.height = h + "px";
    return clone;
  }

  function loadSvgImage(svg) {
    return new Promise(function (resolve, reject) {
      var xml = new XMLSerializer().serializeToString(cloneSvgForPaint(svg));
      var blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var img = new Image();
      img.onload = function () {
        URL.revokeObjectURL(url);
        resolve(img);
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        reject(new Error("svg"));
      };
      img.src = url;
    });
  }

  function paintSvg(ctx, svg, origin, img) {
    if (!img) return;
    var cs = getComputedStyle(svg);
    var w = parseFloat(cs.width) || 16;
    var h = parseFloat(cs.height) || 16;
    var b = box(svg, origin);
    var x = b.x + (b.w - w) / 2;
    var y = b.y + (b.h - h) / 2;
    var parent = svg.parentElement;
    if (parent && parent.classList.contains("an-bar-ico")) {
      var pb = box(parent, origin);
      y = pb.y + (pb.h - h) / 2;
    } else if (parent && parent.classList.contains("mi")) {
      var mb = box(parent, origin);
      x = mb.x + (mb.w - w) / 2;
      y = mb.y + (mb.h - h) / 2;
    }
    ctx.drawImage(img, x, y, w, h);
  }

  function paintPie(ctx, el, origin) {
    var b = box(el, origin);
    var cx = b.x + b.w / 2;
    var cy = b.y + b.h / 2;
    var r = Math.min(b.w, b.h) / 2;
    var slices = [
      { color: "#8BB5A6", from: 0, to: 0.542 },
      { color: "#6E9BC3", from: 0.542, to: 0.847 },
      { color: "#D4B896", from: 0.847, to: 1 }
    ];
    slices.forEach(function (s) {
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, r, s.from * Math.PI * 2 - Math.PI / 2, s.to * Math.PI * 2 - Math.PI / 2);
      ctx.closePath();
      ctx.fillStyle = s.color;
      ctx.fill();
    });
  }

  function textMidY(el, origin) {
    var row = null;
    if (el.classList.contains("an-bar-lab") && el.parentElement && el.parentElement.classList.contains("an-bar-ico")) {
      row = el.parentElement;
    } else if (el.classList.contains("an-bar-date")) {
      row = el.closest(".an-bar");
    } else if (el.classList.contains("meta-lab") || el.classList.contains("meta-val")) {
      row = el.closest(".paper-card-row");
    } else if (el.classList.contains("st-cap-name") || el.classList.contains("st-word")) {
      row = el.closest(".st-cap");
    } else if (el.closest(".ppt-sem-note")) {
      row = el.closest(".ppt-sem-note p") || el.closest(".ppt-sem-note");
    } else if (el.closest(".color-legend-list")) {
      row = el.closest("p") || el;
    }
    if (!row) return null;
    var b = box(row, origin);
    return b.y + b.h / 2;
  }

  function paintChromeTree(ctx, el, origin, svgImgs) {
    if (el.nodeType !== 1) return;
    if (el.classList.contains("shot-dl")) return;
    var cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) === 0) return;
    if (el.tagName.toLowerCase() === "svg") {
      paintSvg(ctx, el, origin, svgImgs && svgImgs.get(el));
      return;
    }
    var b = box(el, origin);
    var radius = parseFloat(cs.borderTopLeftRadius) || 0;
    if (cs.borderTopLeftRadius.indexOf("%") >= 0) {
      radius = Math.min(b.w, b.h) * (parseFloat(cs.borderTopLeftRadius) / 100);
    }
    if (el.classList.contains("st-dot") || el.classList.contains("color-dot")) {
      var dw = parseFloat(cs.width) || b.w;
      var dh = parseFloat(cs.height) || b.h;
      var align = el.parentElement;
      if (el.classList.contains("color-dot")) align = el.closest("p") || align;
      var ab = box(align, origin);
      fillRound(
        ctx,
        b.x + (b.w - dw) / 2,
        ab.y + (ab.h - dh) / 2,
        dw,
        dh,
        Math.min(dw, dh) / 2,
        cs.backgroundColor && !transparent(cs.backgroundColor) ? cs.backgroundColor : cs.color
      );
      return;
    }
    if (el.classList.contains("color-legend-pie")) {
      paintPie(ctx, el, origin);
      return;
    }
    if (!transparent(cs.backgroundColor) && b.w > 0 && b.h > 0) {
      fillRound(ctx, b.x, b.y, b.w, b.h, radius, cs.backgroundColor);
    }
    var bw = parseFloat(cs.borderTopWidth) || 0;
    if (bw > 0 && cs.borderTopStyle && cs.borderTopStyle !== "none" && b.w > 0 && b.h > 0) {
      ctx.save();
      ctx.strokeStyle = cs.borderTopColor;
      ctx.lineWidth = bw;
      roundPath(
        ctx,
        b.x + bw / 2,
        b.y + bw / 2,
        Math.max(0, b.w - bw),
        Math.max(0, b.h - bw),
        Math.max(0, radius - bw / 2)
      );
      ctx.stroke();
      ctx.restore();
    }
    var clipKids = radius > 0 && (cs.overflow === "hidden" || cs.overflowX === "hidden");
    if (clipKids) {
      ctx.save();
      roundPath(ctx, b.x, b.y, b.w, b.h, radius);
      ctx.clip();
    }
    [].forEach.call(el.children, function (child) {
      paintChromeTree(ctx, child, origin, svgImgs);
    });
    el.childNodes.forEach(function (n) {
      if (n.nodeType !== 3) return;
      var text = n.textContent;
      if (!text || !text.trim()) return;
      var range = document.createRange();
      range.selectNodeContents(n);
      var rects = range.getClientRects();
      if (!rects.length) return;
      ctx.fillStyle = cs.color;
      ctx.font = fontOf(el);
      ctx.textAlign = "left";
      var midY = textMidY(el, origin);
      ctx.textBaseline = midY != null ? "middle" : "top";
      var parts = text.split("\n");
      var ri = 0;
      for (var i = 0; i < parts.length; i++) {
        if (i === parts.length - 1 && parts[i] === "") continue;
        var r = rects[ri++];
        if (!r) break;
        if (parts[i]) {
          ctx.fillText(
            parts[i],
            r.left - origin.left,
            midY != null ? midY : r.top - origin.top
          );
        }
      }
    });
    if (clipKids) ctx.restore();
  }

  function paintChromeStage(stage, svgImgs) {
    var origin = originOf(stage);
    var canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(origin.width * SCALE));
    canvas.height = Math.max(1, Math.round(origin.height * SCALE));
    var ctx = canvas.getContext("2d");
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    var stageCs = getComputedStyle(stage);
    fillRound(
      ctx,
      0,
      0,
      origin.width,
      origin.height,
      parseFloat(stageCs.borderRadius) || 12,
      stageCs.backgroundColor || "#f4f4f5"
    );
    [].forEach.call(stage.children, function (child) {
      paintChromeTree(ctx, child, origin, svgImgs);
    });
    return canvas;
  }

  function paintStage(stage) {
    var origin = originOf(stage);
    var canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(origin.width * SCALE));
    canvas.height = Math.max(1, Math.round(origin.height * SCALE));
    var ctx = canvas.getContext("2d");
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";

    var stageCs = getComputedStyle(stage);
    fillRound(ctx, 0, 0, origin.width, origin.height, 12, stageCs.backgroundColor || "#f4f4f5");

    if (stage.classList.contains("file-sample")) {
      paintCodeStage(ctx, stage, origin);
      return canvas;
    }

    if (stage.querySelector(".an-chrome--fig, .anchor-card")) {
      paintFigStage(ctx, stage, origin);
      return canvas;
    }

    var mock = stage.querySelector(".mock-carousel--shot");
    if (!mock) return canvas;
    var m = box(mock, origin);
    var img = mock.querySelector(".frame-bg");
    ctx.save();
    roundPath(ctx, m.x, m.y, m.w, m.h, 8);
    ctx.clip();
    if (img && img.naturalWidth) ctx.drawImage(img, m.x, m.y, m.w, m.h);
    else {
      ctx.fillStyle = "#fff";
      ctx.fillRect(m.x, m.y, m.w, m.h);
    }
    ctx.restore();

    var title = mock.querySelector(".frame-h");
    var lead = mock.querySelector(".frame-p");
    var cta = mock.querySelector("a.frame-cta");
    if (title) drawLeftText(ctx, ownText(title) || title.textContent.trim(), box(title, origin), title);
    if (lead) drawLeftText(ctx, ownText(lead) || lead.textContent.trim(), box(lead, origin), lead);
    if (cta) {
      var cb = box(cta, origin);
      var ccs = getComputedStyle(cta);
      fillRound(ctx, cb.x, cb.y, cb.w, cb.h, cb.h / 2, ccs.backgroundColor || "#191919");
      drawCenteredText(ctx, ownText(cta), cb.x + cb.w / 2, cb.y + cb.h / 2, cta);
    }

    mock.querySelectorAll(".frame-dots > span").forEach(function (dot) {
      var d = box(dot, origin);
      ctx.fillStyle = getComputedStyle(dot).backgroundColor;
      ctx.beginPath();
      ctx.arc(d.x + d.w / 2, d.y + d.h / 2, d.w / 2, 0, Math.PI * 2);
      ctx.fill();
    });

    stage.querySelectorAll(".an-anno-pin").forEach(function (pin) {
      var ink = getComputedStyle(pin).color || "#191919";
      var stem = pin.querySelector(".anno-stem");
      var num = pin.querySelector(".anno-num");
      var cap = pin.querySelector(".anno-cap");
      if (stem) {
        var s = box(stem, origin);
        ctx.fillStyle = ink;
        ctx.fillRect(s.x, s.y, s.w, Math.max(1.5, s.h));
        var right = pin.classList.contains("an-anno-pin--right");
        var cx = right ? s.x : s.x + s.w;
        var cy = s.y + s.h / 2;
        ctx.beginPath();
        ctx.arc(cx, cy, 2.5, 0, Math.PI * 2);
        ctx.fill();
      }
      if (num) {
        var n = box(num, origin);
        var ncs = getComputedStyle(num);
        ctx.fillStyle = ncs.backgroundColor || ink;
        ctx.beginPath();
        ctx.arc(n.x + n.w / 2, n.y + n.h / 2, Math.min(n.w, n.h) / 2, 0, Math.PI * 2);
        ctx.fill();
        drawCenteredText(ctx, ownText(num), n.x + n.w / 2, n.y + n.h / 2, num);
      }
      if (cap) drawLeftText(ctx, ownText(cap) || cap.textContent.trim(), box(cap, origin), cap);
    });

    return canvas;
  }

  function downloadCanvas(canvas, name) {
    var a = document.createElement("a");
    a.download = name || "shot-2x.png";
    a.rel = "noopener";
    a.href = canvas.toDataURL("image/png");
    document.body.appendChild(a);
    a.click();
    a.remove();
  }

  function captureDot() {
    var d = 5;
    var canvas = document.createElement("canvas");
    canvas.width = d * SCALE;
    canvas.height = d * SCALE;
    var ctx = canvas.getContext("2d");
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.beginPath();
    ctx.arc(d / 2, d / 2, d / 2, 0, Math.PI * 2);
    ctx.fillStyle = "#191919";
    ctx.fill();
    downloadCanvas(canvas, "carousel-bullet-2x.png");
  }

  function captureCode(btn) {
    var code = btn.querySelector("code") || btn;
    var r = code.getBoundingClientRect();
    var cs = getComputedStyle(code);
    var w = Math.max(1, r.width);
    var h = Math.max(1, r.height);
    var canvas = document.createElement("canvas");
    canvas.width = Math.round(w * SCALE);
    canvas.height = Math.round(h * SCALE);
    var ctx = canvas.getContext("2d");
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    fillRound(ctx, 0, 0, w, h, parseFloat(cs.borderRadius) || 4, cs.backgroundColor || "#f1f5f9");
    ctx.fillStyle = cs.color || "#1e293b";
    ctx.font = fontOf(code);
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText((code.textContent || "").trim(), w / 2, h / 2);
    downloadCanvas(canvas, btn.getAttribute("data-shot") || "code-2x.png");
  }

  function captureNum(btn) {
    var labelEl = btn.querySelector(".shot-num-label");
    var label = labelEl ? labelEl.textContent.trim() : ownText(btn);
    var size = 18;
    var canvas = document.createElement("canvas");
    canvas.width = size * SCALE;
    canvas.height = size * SCALE;
    var ctx = canvas.getContext("2d");
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.beginPath();
    ctx.arc(size / 2, size / 2, size / 2, 0, Math.PI * 2);
    ctx.fillStyle = "#191919";
    ctx.fill();
    ctx.fillStyle = "#fff";
    ctx.font = "700 11px " + (getComputedStyle(btn).fontFamily || "sans-serif");
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(label, size / 2, size / 2);
    downloadCanvas(canvas, "carousel-anno-" + label + "-2x.png");
  }

  function captureStage(stage, btn) {
    stage.classList.add("is-shot-exporting");
    btn.disabled = true;
    var name = stage.getAttribute("data-shot") || "shot-2x.png";
    var done = function (canvas) {
      downloadCanvas(canvas, name);
    };
    var fail = function () {
      btn.title = "导出失败";
      setTimeout(function () { btn.title = "下载 2×"; }, 1600);
    };
    var finish = function () {
      stage.classList.remove("is-shot-exporting");
      btn.disabled = false;
    };
    if (stage.querySelector(".icon-chrome, .color-chrome")) {
      var svgs = [].filter.call(stage.querySelectorAll("svg"), function (s) {
        return !s.closest(".shot-dl");
      });
      Promise.all(svgs.map(loadSvgImage))
        .then(function (imgs) {
          var map = new Map();
          svgs.forEach(function (s, i) {
            map.set(s, imgs[i]);
          });
          done(paintChromeStage(stage, map));
        })
        .catch(fail)
        .then(finish);
      return;
    }
    var imgs = stage.querySelectorAll("img");
    Promise.all([].map.call(imgs, waitImage))
      .then(function () {
        try {
          done(paintStage(stage));
        } catch (err) {
          fail();
        }
      })
      .catch(fail)
      .then(finish);
  }

  document.addEventListener("click", function (e) {
    var dl = e.target.closest(".shot-dl");
    if (dl) {
      e.preventDefault();
      e.stopPropagation();
      var stage = dl.closest(STAGE_SEL);
      if (stage) captureStage(stage, dl);
      return;
    }
    var dot = e.target.closest(".shot-dot");
    if (dot) {
      e.preventDefault();
      e.stopPropagation();
      captureDot();
      return;
    }
    var codeBtn = e.target.closest(".shot-code");
    if (codeBtn) {
      e.preventDefault();
      e.stopPropagation();
      captureCode(codeBtn);
      return;
    }
    var num = e.target.closest(".shot-num");
    if (!num) return;
    e.preventDefault();
    e.stopPropagation();
    captureNum(num);
  });
})();
