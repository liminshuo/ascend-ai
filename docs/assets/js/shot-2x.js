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

  function cloneWithStyles(el) {
    var clone = el.cloneNode(true);
    function walk(src, dst) {
      if (src.nodeType !== 1 || dst.nodeType !== 1) return;
      var cs = getComputedStyle(src);
      for (var i = 0; i < cs.length; i++) {
        var p = cs.item(i);
        dst.style.setProperty(p, cs.getPropertyValue(p));
      }
      var sc = src.children;
      var dc = dst.children;
      for (var j = 0; j < sc.length && j < dc.length; j++) walk(sc[j], dc[j]);
    }
    walk(el, clone);
    clone.querySelectorAll(".shot-dl").forEach(function (n) { n.remove(); });
    clone.classList.remove("is-shot-exporting");
    clone.setAttribute("xmlns", "http://www.w3.org/1999/xhtml");
    clone.style.margin = "0";
    clone.style.transform = "none";
    clone.style.position = "relative";
    clone.style.left = "0";
    clone.style.top = "0";
    clone.style.right = "auto";
    clone.style.bottom = "auto";
    return clone;
  }

  function rasterizeStage(stage) {
    var r = stage.getBoundingClientRect();
    var w = Math.max(1, Math.round(r.width));
    var h = Math.max(1, Math.round(r.height));
    var clone = cloneWithStyles(stage);
    clone.style.width = w + "px";
    clone.style.height = h + "px";
    clone.style.overflow = "visible";
    var html = new XMLSerializer().serializeToString(clone);
    var svg =
      '<svg xmlns="http://www.w3.org/2000/svg" width="' +
      w * SCALE +
      '" height="' +
      h * SCALE +
      '"><g transform="scale(' +
      SCALE +
      ')"><foreignObject width="' +
      w +
      '" height="' +
      h +
      '">' +
      html +
      "</foreignObject></g></svg>";
    return new Promise(function (resolve, reject) {
      var blob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var img = new Image();
      img.onload = function () {
        var canvas = document.createElement("canvas");
        canvas.width = w * SCALE;
        canvas.height = h * SCALE;
        var ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0);
        URL.revokeObjectURL(url);
        resolve(canvas);
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        reject(new Error("rasterize"));
      };
      img.src = url;
    });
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
    a.href = canvas.toDataURL("image/png");
    a.click();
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
      rasterizeStage(stage).then(done).catch(fail).then(finish);
      return;
    }
    var imgs = stage.querySelectorAll("img");
    Promise.all([].map.call(imgs, waitImage))
      .then(function () {
        done(paintStage(stage));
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
