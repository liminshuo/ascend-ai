(function () {
  var STAGE_SEL = "#mechanism .an-stage[data-shot], #types .an-stage[data-shot], #anatomy .an-stage[data-shot], #anatomy .file-sample[data-shot], #path .file-sample[data-shot], #path .af-figure[data-shot]";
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

  function fragmentBoxes(el, origin) {
    var rects = el.getClientRects();
    var out = [];
    for (var i = 0; i < rects.length; i++) {
      var r = rects[i];
      if (r.width <= 0 || r.height <= 0) continue;
      out.push({
        x: r.left - origin.left,
        y: r.top - origin.top,
        w: r.width,
        h: r.height
      });
    }
    return out;
  }

  function paintListMarker(ctx, el, origin, cs) {
    if (el.tagName.toLowerCase() !== "li") return;
    var parent = el.parentElement;
    if (!parent) return;
    var type = getComputedStyle(parent).listStyleType;
    if (!type || type === "none") return;
    var fr = el.getClientRects()[0];
    if (!fr) return;
    var indent = parseFloat(getComputedStyle(parent).paddingLeft) || 16;
    var x = fr.left - origin.left - Math.max(8, indent * 0.55);
    var y = fr.top - origin.top + fr.height / 2;
    ctx.fillStyle = cs.color || "#191919";
    if (type === "square") {
      ctx.fillRect(x - 2, y - 2, 4, 4);
      return;
    }
    ctx.beginPath();
    ctx.arc(x, y, type === "circle" ? 2.25 : 2, 0, Math.PI * 2);
    if (type === "circle") {
      ctx.strokeStyle = cs.color || "#191919";
      ctx.lineWidth = 1;
      ctx.stroke();
    } else {
      ctx.fill();
    }
  }

  function ownText(el) {
    var t = "";
    el.childNodes.forEach(function (n) {
      if (n.nodeType === 3) t += n.textContent;
    });
    return t.trim();
  }

  var ANNO_SANS = '"Microsoft YaHei","微软雅黑","Microsoft YaHei UI"';
  var CJK_RE = /[\u2E80-\u2FFF\u3000-\u303F\u3040-\u30FF\u3100-\u312F\u31A0-\u31BF\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF\uFF00-\uFFEF]/;
  var SHOT_CJK_FACE =
    "@font-face{font-family:ShotYaHei;src:local('Microsoft YaHei'),local('微软雅黑'),local('Microsoft YaHei UI');unicode-range:U+2E80-2FFF,U+3000-303F,U+3040-30FF,U+3100-312F,U+31A0-31BF,U+3400-4DBF,U+4E00-9FFF,U+F900-FAFF,U+FF00-FFEF;}";

  function isCjkChar(ch) {
    return !!(ch && CJK_RE.test(ch));
  }

  function fontOf(el) {
    var cs = getComputedStyle(el);
    var weight = cs.fontWeight;
    if (weight === "650") weight = "600";
    if (cs.font && cs.font !== "inherit") return cs.font;
    return weight + " " + cs.fontSize + " " + cs.fontFamily;
  }

  function cjkFontOf(el) {
    var cs = getComputedStyle(el);
    var weight = cs.fontWeight;
    if (weight === "650") weight = "600";
    return weight + " " + cs.fontSize + " " + ANNO_SANS;
  }

  function fontForChar(el, ch) {
    return isCjkChar(ch) ? cjkFontOf(el) : fontOf(el);
  }

  function fillTextMixed(ctx, text, x, y, el, align) {
    if (!text) return;
    ctx.textAlign = "left";
    var i;
    if (align === "center") {
      var total = 0;
      for (i = 0; i < text.length; i++) {
        ctx.font = fontForChar(el, text[i]);
        total += ctx.measureText(text[i]).width;
      }
      x -= total / 2;
    }
    for (i = 0; i < text.length; i++) {
      ctx.font = fontForChar(el, text[i]);
      ctx.fillText(text[i], x, y);
      x += ctx.measureText(text[i]).width;
    }
  }

  function readyAnnoFont() {
    if (!document.fonts || !document.fonts.load) return Promise.resolve();
    return document.fonts.load('650 12px "Microsoft YaHei"').catch(function () {
      return document.fonts.load('12px "微软雅黑"');
    }).catch(function () {});
  }

  function prependShotCjk(el) {
    if (!el || el.nodeType !== 1) return;
    var fam = el.style.fontFamily;
    if (fam && fam.indexOf("ShotYaHei") < 0) el.style.fontFamily = "ShotYaHei, " + fam;
    for (var i = 0; i < el.children.length; i++) prependShotCjk(el.children[i]);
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

  function roundPath4(ctx, x, y, w, h, tl, tr, br, bl) {
    tl = Math.max(0, Math.min(tl || 0, w / 2, h / 2));
    tr = Math.max(0, Math.min(tr || 0, w / 2, h / 2));
    br = Math.max(0, Math.min(br || 0, w / 2, h / 2));
    bl = Math.max(0, Math.min(bl || 0, w / 2, h / 2));
    ctx.beginPath();
    ctx.moveTo(x + tl, y);
    ctx.lineTo(x + w - tr, y);
    ctx.arcTo(x + w, y, x + w, y + h, tr);
    ctx.lineTo(x + w, y + h - br);
    ctx.arcTo(x + w, y + h, x, y + h, br);
    ctx.lineTo(x + bl, y + h);
    ctx.arcTo(x, y + h, x, y, bl);
    ctx.lineTo(x, y + tl);
    ctx.arcTo(x, y, x + w, y, tl);
    ctx.closePath();
  }

  function paintBoxFrame(ctx, b, cs) {
    var tw = parseFloat(cs.borderTopWidth) || 0;
    var rw = parseFloat(cs.borderRightWidth) || 0;
    var bw = parseFloat(cs.borderBottomWidth) || 0;
    var lw = parseFloat(cs.borderLeftWidth) || 0;
    var rtl = Math.min(parseFloat(cs.borderTopLeftRadius) || 0, b.w / 2, b.h / 2);
    var rtr = Math.min(parseFloat(cs.borderTopRightRadius) || 0, b.w / 2, b.h / 2);
    var rbr = Math.min(parseFloat(cs.borderBottomRightRadius) || 0, b.w / 2, b.h / 2);
    var rbl = Math.min(parseFloat(cs.borderBottomLeftRadius) || 0, b.w / 2, b.h / 2);
    ctx.save();
    ctx.lineCap = "butt";
    if (tw > 0) {
      ctx.strokeStyle = cs.borderTopColor;
      ctx.lineWidth = tw;
      ctx.beginPath();
      ctx.moveTo(b.x + rtl, b.y + tw / 2);
      ctx.lineTo(b.x + b.w - rtr, b.y + tw / 2);
      ctx.stroke();
    }
    if (rw > 0) {
      ctx.strokeStyle = cs.borderRightColor;
      ctx.lineWidth = rw;
      ctx.beginPath();
      ctx.moveTo(b.x + b.w - rw / 2, b.y + rtr);
      ctx.lineTo(b.x + b.w - rw / 2, b.y + b.h - rbr);
      ctx.stroke();
    }
    if (bw > 0) {
      ctx.strokeStyle = cs.borderBottomColor;
      ctx.lineWidth = bw;
      ctx.beginPath();
      ctx.moveTo(b.x + b.w - rbr, b.y + b.h - bw / 2);
      ctx.lineTo(b.x + rbl, b.y + b.h - bw / 2);
      ctx.stroke();
    }
    if (lw > 0) {
      ctx.strokeStyle = cs.borderLeftColor;
      ctx.lineWidth = lw;
      ctx.beginPath();
      ctx.moveTo(b.x + lw / 2, b.y + b.h - rbl);
      ctx.lineTo(b.x + lw / 2, b.y + rtl);
      ctx.stroke();
    }
    function corner(cx, cy, radius, a0, a1, w, color) {
      if (radius <= 0 || w <= 0) return;
      ctx.beginPath();
      ctx.strokeStyle = color;
      ctx.lineWidth = w;
      ctx.arc(cx, cy, Math.max(0.25, radius - w / 2), a0, a1);
      ctx.stroke();
    }
    if (rtl > 0) corner(b.x + rtl, b.y + rtl, rtl, Math.PI, Math.PI * 1.5, Math.max(tw, lw), cs.borderTopColor);
    if (rtr > 0) corner(b.x + b.w - rtr, b.y + rtr, rtr, Math.PI * 1.5, 0, Math.max(tw, rw), cs.borderTopColor);
    if (rbr > 0) corner(b.x + b.w - rbr, b.y + b.h - rbr, rbr, 0, Math.PI * 0.5, Math.max(bw, rw), cs.borderBottomColor);
    if (rbl > 0) corner(b.x + rbl, b.y + b.h - rbl, rbl, Math.PI * 0.5, Math.PI, Math.max(bw, lw), cs.borderBottomColor);
    ctx.restore();
  }

  function letterSpacingOf(el) {
    var raw = getComputedStyle(el).letterSpacing;
    if (!raw || raw === "normal") return 0;
    return parseFloat(raw) || 0;
  }

  function fillTextSpaced(ctx, text, x, y, spacing, el) {
    if (!text) return;
    if (!spacing) {
      if (el) fillTextMixed(ctx, text, x, y, el);
      else ctx.fillText(text, x, y);
      return;
    }
    for (var i = 0; i < text.length; i++) {
      if (el) ctx.font = fontForChar(el, text[i]);
      ctx.fillText(text[i], x, y);
      x += ctx.measureText(text[i]).width + spacing;
    }
  }

  function paintTextNodeChars(ctx, node, el, origin) {
    var text = node.textContent;
    if (!text || !text.trim()) return;
    var cs = getComputedStyle(el);
    ctx.fillStyle = cs.color;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    var range = document.createRange();
    for (var i = 0; i < text.length; i++) {
      if (text[i] === "\n") continue;
      range.setStart(node, i);
      range.setEnd(node, i + 1);
      var r = range.getBoundingClientRect();
      if (!r.width && !r.height) continue;
      ctx.font = fontForChar(el, text[i]);
      ctx.fillText(text[i], r.left - origin.left, r.top - origin.top + r.height / 2);
    }
  }

  function drawCenteredText(ctx, text, x, y, el) {
    var cs = getComputedStyle(el);
    ctx.fillStyle = cs.color;
    ctx.font = fontOf(el);
    ctx.textBaseline = "alphabetic";
    var m = ctx.measureText(text);
    var ascent = m.actualBoundingBoxAscent;
    var descent = m.actualBoundingBoxDescent;
    if (!isFinite(ascent)) ascent = (parseFloat(cs.fontSize) || 11) * 0.8;
    if (!isFinite(descent)) descent = 0;
    fillTextMixed(ctx, text, x, y + (ascent - descent) / 2, el, "center");
  }

  function paintAnnoBadge(ctx, el, origin) {
    var n = box(el, origin);
    var cx = n.x + n.w / 2;
    var cy = n.y + n.h / 2;
    var pin = el.closest(".llms-pin");
    if (pin) {
      var leader = pin.querySelector(".anno-leader");
      if (leader) {
        var s = box(leader, origin);
        cy = s.y + s.h / 2;
      }
    }
    var r = Math.min(n.w, n.h) / 2;
    var cs = getComputedStyle(el);
    ctx.fillStyle = cs.backgroundColor && !transparent(cs.backgroundColor) ? cs.backgroundColor : "#191919";
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fill();
    var label = el.querySelector(".shot-num-label");
    var text = (label ? label.textContent : ownText(el) || el.textContent || "").trim();
    if (text) drawCenteredText(ctx, text, cx, cy, label || el);
  }

  function drawLeftText(ctx, text, b, el) {
    var cs = getComputedStyle(el);
    ctx.fillStyle = cs.color;
    ctx.textBaseline = "middle";
    fillTextMixed(ctx, text, b.x, b.y + b.h / 2, el);
  }

  function paintAnnoCap(ctx, el, origin) {
    el.childNodes.forEach(function (n) {
      if (n.nodeType === 3) paintTextNodeChars(ctx, n, el, origin);
    });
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
    ctx.textBaseline = "top";
    wrapLines(ctx, text, Math.max(8, b.w)).forEach(function (line, i) {
      fillTextMixed(ctx, line, b.x, b.y + i * lh, el);
    });
  }

  function paintCodeText(ctx, root, origin) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    var node;
    while ((node = walker.nextNode())) {
      var parent = node.parentElement;
      if (!parent || parent.closest(".llms-pin")) continue;
      paintTextNodeChars(ctx, node, parent, origin);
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
      ctx.textBaseline = "middle";
      fillTextMixed(
        ctx,
        t,
        ecs.textAlign === "center" ? b.x + b.w / 2 : b.x,
        b.y + b.h / 2,
        el,
        ecs.textAlign === "center" ? "center" : "left"
      );
    });

    card.querySelectorAll(".an-fig-cap").forEach(function (cap) {
      drawWrapped(ctx, visibleText(cap), box(cap, origin), cap);
    });

    stage.querySelectorAll(".llms-pin").forEach(function (pin) {
      paintLlmsPin(ctx, pin, origin);
    });
  }

  function paintHeroEllipsis(ctx, el, origin) {
    var cs = getComputedStyle(el, "::after");
    if (!cs || !cs.content || cs.content === "none") return;
    var b = box(el, origin);
    var h = parseFloat(cs.height) || 28;
    var inset = 8;
    var x = b.x + inset;
    var w = Math.max(0, b.w - inset * 2);
    var y = b.y + b.h - h;
    var grad = ctx.createLinearGradient(0, y, 0, y + h);
    grad.addColorStop(0, "rgba(221, 242, 252, 0)");
    grad.addColorStop(0.45, "rgba(221, 242, 252, 0.92)");
    grad.addColorStop(0.7, "#ddf2fc");
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, w, h);
    var text = cs.content.replace(/^["']|["']$/g, "");
    if (!text) return;
    ctx.fillStyle = getComputedStyle(el).color || "#191919";
    ctx.textBaseline = "top";
    fillTextMixed(ctx, text, x, y + (parseFloat(cs.paddingTop) || 10), el);
  }

  function paintToastCaret(ctx, el, origin) {
    var before = getComputedStyle(el, "::before");
    if (!before || !before.content || before.content === "none" || before.display === "none") return;
    var b = box(el, origin);
    var cs = getComputedStyle(el);
    var size = parseFloat(before.width);
    if (!isFinite(size) || size <= 0) size = 8;
    var left = parseFloat(before.left);
    if (!isFinite(left)) left = -5;
    var fill = before.backgroundColor && !transparent(before.backgroundColor) ? before.backgroundColor : "#fff";
    var edge = before.borderLeftColor && !transparent(before.borderLeftColor) ? before.borderLeftColor : "#dcdcdc";
    var lw = parseFloat(before.borderLeftWidth);
    if (!isFinite(lw) || lw <= 0) lw = 1;
    var cy = b.y + b.h / 2;
    var tipW = Math.max(3, Math.abs(Math.min(left, 0)));
    var tipH = size;
    var joinX = b.x + Math.max(lw, 1);
    var yTop = cy - tipH / 2;
    var yBot = cy + tipH / 2;
    var tipX = b.x - tipW + lw;
    ctx.save();
    ctx.fillStyle = fill;
    ctx.beginPath();
    ctx.moveTo(tipX, cy);
    ctx.lineTo(joinX, yTop);
    ctx.lineTo(joinX, yBot);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = edge;
    ctx.lineWidth = lw;
    ctx.lineJoin = "miter";
    ctx.miterLimit = 1.4;
    ctx.lineCap = "butt";
    ctx.beginPath();
    ctx.moveTo(joinX, yTop);
    ctx.lineTo(tipX, cy);
    ctx.lineTo(joinX, yBot);
    ctx.stroke();
    ctx.restore();
  }

  function paintLlmsRowBar(ctx, el, origin) {
    var before = getComputedStyle(el, "::before");
    if (!before || !before.content || before.content === "none") return;
    var b = box(el, origin);
    var w = parseFloat(before.width);
    if (!isFinite(w) || w <= 0) w = 3;
    var left = parseFloat(before.left);
    if (!isFinite(left)) left = -10;
    var top = parseFloat(before.top);
    if (!isFinite(top)) top = 2;
    var bottom = parseFloat(before.bottom);
    if (!isFinite(bottom)) bottom = 2;
    var h = Math.max(0, b.h - top - bottom);
    if (h <= 0) return;
    var r = parseFloat(before.borderTopLeftRadius);
    if (!isFinite(r)) r = 2;
    var bg = before.backgroundColor;
    if (transparent(bg)) bg = "#191919";
    fillRound(ctx, b.x + left, b.y + top, w, h, r, bg);
  }

  function paintLeaderTip(ctx, el, origin) {
    var pin = el.closest(".llms-pin");
    if (!pin) return;
    var right = pin.classList.contains("llms-pin--right");
    var cs = getComputedStyle(el, right ? "::before" : "::after");
    var content = cs && cs.content;
    if (!content || content === "none") return;
    var s = box(el, origin);
    var tw = parseFloat(cs.width) || 5;
    var th = parseFloat(cs.height) || 5;
    var cx = right ? s.x : s.x + s.w;
    var cy = s.y + s.h / 2;
    ctx.fillStyle = cs.backgroundColor && !transparent(cs.backgroundColor) ? cs.backgroundColor : getComputedStyle(pin).color || "#191919";
    ctx.beginPath();
    ctx.arc(cx, cy, Math.min(tw, th) / 2, 0, Math.PI * 2);
    ctx.fill();
  }

  function paintLlmsPin(ctx, pin, origin) {
    var ink = getComputedStyle(pin).color || "#191919";
    var leader = pin.querySelector(".anno-leader");
    var num = pin.querySelector(".anno-num");
    var cap = pin.querySelector(".anno-cap");
    var right = pin.classList.contains("llms-pin--right");
    if (leader) {
      var s = box(leader, origin);
      ctx.fillStyle = ink;
      ctx.fillRect(s.x, s.y, s.w, Math.max(1.5, s.h));
      var tx = right ? s.x : s.x + s.w;
      var ty = s.y + s.h / 2;
      ctx.beginPath();
      ctx.arc(tx, ty, 2.5, 0, Math.PI * 2);
      ctx.fill();
    }
    if (num) paintAnnoBadge(ctx, num, origin);
    if (cap) paintAnnoCap(ctx, cap, origin);
  }

  function transparent(bg) {
    return !bg || bg === "transparent" || bg === "rgba(0, 0, 0, 0)";
  }

  function gradientFromCss(ctx, img, b) {
    var inner = String(img).replace(/^.*linear-gradient\(/, "").replace(/\)\s*$/, "");
    var deg = 180;
    var dm = inner.match(/^(-?\d+(?:\.\d+)?)deg,\s*/);
    if (dm) {
      deg = parseFloat(dm[1]);
      inner = inner.slice(dm[0].length);
    }
    var stops = inner.split(/,(?![^(]*\))/);
    var rad = ((deg - 90) * Math.PI) / 180;
    var cx = b.x + b.w / 2;
    var cy = b.y + b.h / 2;
    var len = Math.abs(b.w * Math.cos(rad)) + Math.abs(b.h * Math.sin(rad));
    var g = ctx.createLinearGradient(
      cx - (Math.cos(rad) * len) / 2,
      cy - (Math.sin(rad) * len) / 2,
      cx + (Math.cos(rad) * len) / 2,
      cy + (Math.sin(rad) * len) / 2
    );
    var ok = false;
    stops.forEach(function (s, i) {
      s = s.trim();
      var m = s.match(/^(rgba?\([^)]+\)|hsla?\([^)]+\)|#[0-9a-fA-F]+)\s*(-?\d+(?:\.\d+)?)?%?/);
      if (!m) return;
      var t = m[2] !== undefined && m[2] !== "" ? parseFloat(m[2]) / 100 : i / Math.max(1, stops.length - 1);
      t = Math.max(0, Math.min(1, t));
      g.addColorStop(t, m[1]);
      ok = true;
    });
    return ok ? g : null;
  }

  function parseBoxShadow(shadow) {
    if (!shadow || shadow === "none") return null;
    var first = shadow.split(/,(?![^(]*\))/)[0].trim();
    if (/^\s*inset\b/.test(first)) return null;
    var colorMatch = first.match(/rgba?\([^)]+\)|hsla?\([^)]+\)|#[0-9a-fA-F]{3,8}/i);
    var color = colorMatch ? colorMatch[0] : "rgba(0, 0, 0, 0.16)";
    var nums = first
      .replace(color, " ")
      .replace(/\binset\b/g, " ")
      .match(/-?\d+(?:\.\d+)?/g);
    if (!nums || nums.length < 2) return null;
    return {
      x: parseFloat(nums[0]) || 0,
      y: parseFloat(nums[1]) || 0,
      blur: parseFloat(nums[2]) || 0,
      color: color
    };
  }

  function paintFill(ctx, b, radius, cs, radii) {
    var rtl = radii ? radii.tl : radius || 0;
    var rtr = radii ? radii.tr : radius || 0;
    var rbr = radii ? radii.br : radius || 0;
    var rbl = radii ? radii.bl : radius || 0;
    var sh = parseBoxShadow(cs.boxShadow);
    if (sh) {
      ctx.save();
      ctx.shadowOffsetX = sh.x;
      ctx.shadowOffsetY = sh.y;
      ctx.shadowBlur = sh.blur;
      ctx.shadowColor = sh.color;
      ctx.fillStyle = !transparent(cs.backgroundColor) ? cs.backgroundColor : "#fff";
      roundPath4(ctx, b.x, b.y, b.w, b.h, rtl, rtr, rbr, rbl);
      ctx.fill();
      ctx.restore();
    }
    var fill = null;
    var img = cs.backgroundImage;
    if (img && img.indexOf("linear-gradient") >= 0) fill = gradientFromCss(ctx, img, b);
    if (!fill && !transparent(cs.backgroundColor)) fill = cs.backgroundColor;
    if (fill) {
      ctx.fillStyle = fill;
      roundPath4(ctx, b.x, b.y, b.w, b.h, rtl, rtr, rbr, rbl);
      ctx.fill();
    }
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
    var rect = svg.getBoundingClientRect();
    var w = rect.width || parseFloat(getComputedStyle(svg).width) || 1;
    var h = rect.height || parseFloat(getComputedStyle(svg).height) || 1;
    clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    var vb = svg.getAttribute("viewBox");
    if (!vb) {
      try {
        var bb = svg.getBBox();
        if (bb && bb.width && bb.height) vb = bb.x + " " + bb.y + " " + bb.width + " " + bb.height;
      } catch (e) {}
      if (!vb) vb = "0 0 " + w + " " + h;
    }
    clone.setAttribute("viewBox", vb);
    var parts = String(vb).trim().split(/[\s,]+/).map(Number);
    if (parts.length === 4 && parts[2] > 0 && parts[3] > 0) {
      w = parts[2];
      h = parts[3];
    }
    clone.setAttribute("preserveAspectRatio", "xMinYMin meet");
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
    return new Promise(function (resolve) {
      var settled = false;
      var finish = function (img) {
        if (settled) return;
        settled = true;
        resolve(img || null);
      };
      try {
        var xml = new XMLSerializer().serializeToString(cloneSvgForPaint(svg));
        var blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
        var url = URL.createObjectURL(blob);
        var img = new Image();
        var timer = setTimeout(function () {
          URL.revokeObjectURL(url);
          finish(null);
        }, 1500);
        img.onload = function () {
          clearTimeout(timer);
          URL.revokeObjectURL(url);
          finish(img);
        };
        img.onerror = function () {
          clearTimeout(timer);
          URL.revokeObjectURL(url);
          finish(null);
        };
        img.src = url;
      } catch (e) {
        finish(null);
      }
    });
  }

  function paintSvg(ctx, svg, origin, img) {
    if (!img) return;
    var b = box(svg, origin);
    if (b.w <= 0 || b.h <= 0) return;
    var nw = img.naturalWidth || b.w;
    var nh = img.naturalHeight || b.h;
    if (!nw || !nh) return;
    if (Math.abs(nw / nh - b.w / b.h) < 0.02) {
      ctx.drawImage(img, b.x, b.y, b.w, b.h);
      return;
    }
    var scale = Math.min(b.w / nw, b.h / nh);
    var dw = nw * scale;
    var dh = nh * scale;
    ctx.drawImage(img, b.x + (b.w - dw) / 2, b.y + (b.h - dh) / 2, dw, dh);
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
    if (el.classList.contains("an-bar-lab")) {
      var ico = el.closest(".an-bar-ico");
      row = (ico && ico.querySelector("svg")) || ico || el;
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
    } else if (el.classList.contains("ck") || el.classList.contains("ck-no")) {
      row = el.closest("td") || el.closest(".table-key-item") || el;
    } else if (el.classList.contains("table-key-item") || el.tagName === "TH" || el.tagName === "TD" || el.tagName === "CAPTION") {
      row = el;
    } else if (
      el.classList.contains("num-face-label") ||
      el.classList.contains("st-rate") ||
      el.classList.contains("st-stars") ||
      el.classList.contains("anno-cap")
    ) {
      row = el;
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
    if (el.tagName.toLowerCase() === "img") {
      paintFittedImage(ctx, el, b);
      return;
    }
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
    if (el.classList.contains("anno-num")) {
      paintAnnoBadge(ctx, el, origin);
      return;
    }
    if (el.classList.contains("anno-cap")) {
      paintAnnoCap(ctx, el, origin);
      return;
    }
    if (el.classList.contains("llms-row")) paintLlmsRowBar(ctx, el, origin);
    var tag = el.tagName.toLowerCase();
    var isCell = tag === "th" || tag === "td";
    if (isCell) {
      var rtl = parseFloat(cs.borderTopLeftRadius) || 0;
      var rtr = parseFloat(cs.borderTopRightRadius) || 0;
      var rbr = parseFloat(cs.borderBottomRightRadius) || 0;
      var rbl = parseFloat(cs.borderBottomLeftRadius) || 0;
      if (!transparent(cs.backgroundColor) && b.w > 0 && b.h > 0) {
        ctx.fillStyle = cs.backgroundColor;
        roundPath4(ctx, b.x, b.y, b.w, b.h, rtl, rtr, rbr, rbl);
        ctx.fill();
      }
      paintBoxFrame(ctx, b, cs);
    } else {
      var rtl = parseFloat(cs.borderTopLeftRadius) || 0;
      var rtr = parseFloat(cs.borderTopRightRadius) || 0;
      var rbr = parseFloat(cs.borderBottomRightRadius) || 0;
      var rbl = parseFloat(cs.borderBottomLeftRadius) || 0;
      if (cs.borderTopLeftRadius.indexOf("%") >= 0) {
        rtl = Math.min(b.w, b.h) * (parseFloat(cs.borderTopLeftRadius) / 100);
      }
      var radii = { tl: rtl, tr: rtr, br: rbr, bl: rbl };
      var fillBoxes = cs.display === "inline" ? fragmentBoxes(el, origin) : [b];
      if (!fillBoxes.length && b.w > 0 && b.h > 0) fillBoxes = [b];
      fillBoxes.forEach(function (fb) {
        if (fb.w <= 0 || fb.h <= 0) return;
        paintFill(ctx, fb, radius, cs, radii);
        paintBoxFrame(ctx, fb, cs);
      });
    }
    if (el.classList.contains("an-toast")) paintToastCaret(ctx, el, origin);
    paintListMarker(ctx, el, origin, cs);
    var clipKids = cs.overflow === "hidden" || cs.overflowX === "hidden" || cs.overflowY === "hidden";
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
      paintTextNodeChars(ctx, n, el, origin);
    });
    if (el.classList.contains("anno-leader")) paintLeaderTip(ctx, el, origin);
    if (el.classList.contains("ppt-dual-block--hero")) paintHeroEllipsis(ctx, el, origin);
    if (clipKids) ctx.restore();
  }

  function paintChromeStage(stage, svgImgs) {
    var origin = originOf(stage);
    var extra = shotBounds(stage);
    var canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(extra.w * SCALE));
    canvas.height = Math.max(1, Math.round(extra.h * SCALE));
    var ctx = canvas.getContext("2d");
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    var stageCs = getComputedStyle(stage);
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, extra.w, extra.h);
    ctx.translate(extra.ox, extra.oy);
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
    stage.querySelectorAll(".ac-face-menu").forEach(function (menu) {
      paintChromeTree(ctx, menu, origin, svgImgs);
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

    if (stage.querySelector(".an-chrome--fig, .anchor-card") && !stage.querySelector(".an-link-ico")) {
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
      if (cap) paintAnnoCap(ctx, cap, origin);
    });

    return canvas;
  }

  function canvasClean(canvas) {
    try {
      canvas.toDataURL("image/png");
      return true;
    } catch (e) {
      return false;
    }
  }

  function downloadCanvas(canvas, name) {
    var href = canvas.toDataURL("image/png");
    var a = document.createElement("a");
    a.download = name || "shot-2x.png";
    a.rel = "noopener";
    a.href = href;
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

  function paintCodeChip(code) {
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
    ctx.textBaseline = "middle";
    var pad = parseFloat(cs.paddingLeft) || 0;
    fillTextMixed(ctx, (code.textContent || "").trim(), pad, h / 2, code);
    return canvas;
  }

  function captureCode(btn) {
    var code = btn.querySelector("code") || btn;
    var name = btn.getAttribute("data-shot") || "code-2x.png";
    downloadCanvas(paintCodeChip(code), name);
  }

  function captureNum(btn) {
    var labelEl = btn.querySelector(".shot-num-label");
    var label = labelEl ? labelEl.textContent.trim() : ownText(btn);
    var cs = getComputedStyle(btn);
    var r = btn.getBoundingClientRect();
    var w = Math.max(1, r.width);
    var h = Math.max(1, r.height);
    var radius = parseFloat(cs.borderTopLeftRadius) || Math.min(w, h) / 2;
    var canvas = document.createElement("canvas");
    canvas.width = Math.round(w * SCALE);
    canvas.height = Math.round(h * SCALE);
    var ctx = canvas.getContext("2d");
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.imageSmoothingEnabled = true;
    fillRound(ctx, 0, 0, w, h, radius, cs.backgroundColor && !transparent(cs.backgroundColor) ? cs.backgroundColor : "#191919");
    ctx.fillStyle = cs.color || "#fff";
    ctx.font = fontOf(labelEl || btn);
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    var m = ctx.measureText(label);
    var ascent = m.actualBoundingBoxAscent;
    var descent = m.actualBoundingBoxDescent;
    if (!isFinite(ascent)) ascent = h * 0.7;
    if (!isFinite(descent)) descent = 0;
    ctx.fillText(label, w / 2, h / 2 + (ascent - descent) / 2);
    downloadCanvas(canvas, btn.getAttribute("data-shot") || "carousel-anno-" + label + "-2x.png");
  }

  function objectPos(token, box, drawn, isY) {
    if (token === "left" || token === "top") return 0;
    if (token === "right" || token === "bottom") return box - drawn;
    if (token === "center") return (box - drawn) / 2;
    if (/%$/.test(token)) return ((box - drawn) * parseFloat(token)) / 100;
    var n = parseFloat(token);
    return isNaN(n) ? (box - drawn) / 2 : n;
  }

  function paintFittedImage(ctx, el, b) {
    if (!el.naturalWidth || b.w <= 0 || b.h <= 0) return;
    var cs = getComputedStyle(el);
    var fit = (cs.objectFit || "fill").toLowerCase();
    var nw = el.naturalWidth;
    var nh = el.naturalHeight;
    var dx = b.x;
    var dy = b.y;
    var dw = b.w;
    var dh = b.h;
    if (fit === "fill" && Math.abs(nw / nh - b.w / b.h) > 0.01) fit = "contain";
    if (fit === "contain" || fit === "cover" || fit === "none" || fit === "scale-down") {
      var scale;
      if (fit === "none") scale = 1;
      else if (fit === "contain" || fit === "scale-down") {
        scale = Math.min(b.w / nw, b.h / nh);
        if (fit === "scale-down") scale = Math.min(1, scale);
      } else scale = Math.max(b.w / nw, b.h / nh);
      dw = nw * scale;
      dh = nh * scale;
      var parts = (cs.objectPosition || "50% 50%").trim().split(/\s+/);
      var px = parts[0] || "50%";
      var py = parts[1] || "50%";
      if ((px === "top" || px === "bottom") && (py === "left" || py === "right" || py === "center" || !parts[1])) {
        var swap = px;
        px = parts[1] || "center";
        py = swap;
      }
      dx = b.x + objectPos(px, b.w, dw, false);
      dy = b.y + objectPos(py, b.h, dh, true);
    }
    ctx.save();
    ctx.beginPath();
    ctx.rect(b.x, b.y, b.w, b.h);
    ctx.clip();
    ctx.drawImage(el, dx, dy, dw, dh);
    ctx.restore();
  }

  function shotBounds(el) {
    var r = el.getBoundingClientRect();
    var left = r.left;
    var top = r.top;
    var right = r.right;
    var bottom = r.bottom;
    var nodes = el.querySelectorAll("*");
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i];
      if (n.classList.contains("shot-dl") || n.classList.contains("shot-code-icon")) continue;
      var ncs = getComputedStyle(n);
      if (ncs.display === "none" || ncs.visibility === "hidden" || parseFloat(ncs.opacity) === 0) continue;
      var nb = n.getBoundingClientRect();
      if (nb.width <= 0 || nb.height <= 0) continue;
      left = Math.min(left, nb.left);
      top = Math.min(top, nb.top);
      right = Math.max(right, nb.right);
      bottom = Math.max(bottom, nb.bottom);
    }
    return {
      w: Math.max(1, right - left),
      h: Math.max(1, bottom - top),
      ox: r.left - left,
      oy: r.top - top,
      rw: Math.max(1, r.width),
      rh: Math.max(1, r.height)
    };
  }

  function inlineTree(src, dst) {
    if (src.nodeType !== 1 || dst.nodeType !== 1) return;
    var cs = getComputedStyle(src);
    var css = "";
    for (var i = 0; i < cs.length; i++) {
      var p = cs[i];
      css += p + ":" + cs.getPropertyValue(p) + ";";
    }
    dst.style.cssText = css;
    if (src.tagName === "IMG") dst.setAttribute("src", src.currentSrc || src.src);
    var sc = src.children;
    var dc = dst.children;
    for (var j = 0; j < sc.length && j < dc.length; j++) inlineTree(sc[j], dc[j]);
  }

  var SHOT_DL_SVG =
    '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M8 2.5v7.2M8 9.7 5.4 7.1M8 9.7l2.6-2.6M3.2 12.8h9.6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  function captureDsSkel(skel, btn) {
    skel.classList.add("is-shot-exporting");
    if (btn) btn.disabled = true;
    var kind = skel.getAttribute("data-kind") || "skel";
    var name = kind + "-2x.png";
    var done = function (canvas) {
      downloadCanvas(canvas, name);
    };
    var fail = function () {
      if (btn) btn.title = "导出失败";
      setTimeout(function () {
        if (btn) btn.title = "下载 2×";
      }, 1600);
    };
    var finish = function () {
      skel.classList.remove("is-shot-exporting");
      if (btn) btn.disabled = false;
    };
    requestAnimationFrame(function () {
      captureDsSkelExact(skel).then(done, fail).then(finish, finish);
    });
  }

  function parseCssLen(v, ref) {
    v = String(v == null ? "" : v).trim();
    if (!v || v === "auto") return 0;
    if (v.charAt(v.length - 1) === "%") return (parseFloat(v) / 100) * (ref || 0);
    return parseFloat(v) || 0;
  }

  function cssOpaque(color) {
    if (!color || color === "transparent") return false;
    var m = /rgba?\(\s*[\d.]+\s*,\s*[\d.]+\s*,\s*[\d.]+(?:\s*,\s*([\d.]+))?/.exec(color);
    if (m && m[1] != null && Number(m[1]) <= 0.01) return false;
    return color !== "rgba(0, 0, 0, 0)";
  }

  function asElliptic(radii) {
    return [0, 1, 2, 3].map(function (i) {
      var r = radii[i];
      if (Array.isArray(r)) return [Math.max(0, r[0] || 0), Math.max(0, r[1] || 0)];
      r = Math.max(0, r || 0);
      return [r, r];
    });
  }

  function clampRadii(w, h, radii) {
    var r = asElliptic(radii);
    var f = 1;
    var top = r[0][0] + r[1][0];
    var bottom = r[3][0] + r[2][0];
    var left = r[0][1] + r[3][1];
    var right = r[1][1] + r[2][1];
    if (top > w) f = Math.min(f, w / top);
    if (bottom > w) f = Math.min(f, w / bottom);
    if (left > h) f = Math.min(f, h / left);
    if (right > h) f = Math.min(f, h / right);
    if (f < 1) {
      for (var i = 0; i < 4; i++) {
        r[i][0] *= f;
        r[i][1] *= f;
      }
    }
    return r;
  }

  function addRoundRect(ctx, x, y, w, h, radii) {
    var r = clampRadii(w, h, radii);
    if (typeof ctx.roundRect === "function") {
      ctx.roundRect(
        x,
        y,
        w,
        h,
        r.map(function (p) {
          return { x: p[0], y: p[1] };
        })
      );
      return;
    }
    var tl = (r[0][0] + r[0][1]) / 2;
    var tr = (r[1][0] + r[1][1]) / 2;
    var br = (r[2][0] + r[2][1]) / 2;
    var bl = (r[3][0] + r[3][1]) / 2;
    ctx.moveTo(x + tl, y);
    ctx.lineTo(x + w - tr, y);
    if (tr) ctx.quadraticCurveTo(x + w, y, x + w, y + tr);
    else ctx.lineTo(x + w, y);
    ctx.lineTo(x + w, y + h - br);
    if (br) ctx.quadraticCurveTo(x + w, y + h, x + w - br, y + h);
    else ctx.lineTo(x + w, y + h);
    ctx.lineTo(x + bl, y + h);
    if (bl) ctx.quadraticCurveTo(x, y + h, x, y + h - bl);
    else ctx.lineTo(x, y + h);
    ctx.lineTo(x, y + tl);
    if (tl) ctx.quadraticCurveTo(x, y, x + tl, y);
    else ctx.lineTo(x, y);
    ctx.closePath();
  }

  function roundRectPath(ctx, x, y, w, h, radii) {
    ctx.beginPath();
    addRoundRect(ctx, x, y, w, h, radii);
  }

  function paintEvenoddBorder(ctx, x, y, w, h, rad, bTop, bRight, bBottom, bLeft, color) {
    var outer = clampRadii(w, h, rad);
    var ix = x + bLeft;
    var iy = y + bTop;
    var iw = w - bLeft - bRight;
    var ih = h - bTop - bBottom;
    var ir = [
      [Math.max(0, outer[0][0] - bLeft), Math.max(0, outer[0][1] - bTop)],
      [Math.max(0, outer[1][0] - bRight), Math.max(0, outer[1][1] - bTop)],
      [Math.max(0, outer[2][0] - bRight), Math.max(0, outer[2][1] - bBottom)],
      [Math.max(0, outer[3][0] - bLeft), Math.max(0, outer[3][1] - bBottom)],
    ];
    ctx.beginPath();
    addRoundRect(ctx, x, y, w, h, outer);
    if (iw > 0.5 && ih > 0.5) addRoundRect(ctx, ix, iy, iw, ih, ir);
    ctx.fillStyle = color;
    ctx.fill("evenodd");
  }

  function boxRadii(cs, w, h) {
    return [
      parseCssLen(cs.borderTopLeftRadius, Math.min(w, h)),
      parseCssLen(cs.borderTopRightRadius, Math.min(w, h)),
      parseCssLen(cs.borderBottomRightRadius, Math.min(w, h)),
      parseCssLen(cs.borderBottomLeftRadius, Math.min(w, h)),
    ];
  }

  function parseShadows(raw) {
    if (!raw || raw === "none") return [];
    var out = [];
    var re =
      /(inset\s+)?(rgba?\([^)]+\)|hsla?\([^)]+\)|#[0-9a-fA-F]{3,8})\s+(-?[\d.]+)px\s+(-?[\d.]+)px\s+(-?[\d.]+)px\s+(-?[\d.]+)px/g;
    var m;
    while ((m = re.exec(raw))) {
      out.push({
        inset: !!m[1],
        color: m[2],
        x: parseFloat(m[3]),
        y: parseFloat(m[4]),
        blur: parseFloat(m[5]),
        spread: parseFloat(m[6]),
      });
    }
    return out;
  }

  function parsePolygon(clip, w, h) {
    var m = /^polygon\((.+)\)$/i.exec(String(clip || "").trim());
    if (!m) return null;
    return m[1].split(",").map(function (pt) {
      var parts = pt.trim().split(/\s+/);
      return [parseCssLen(parts[0], w), parseCssLen(parts[1], h)];
    });
  }

  function parseMatrix(tf) {
    if (!tf || tf === "none") return null;
    var m = /^matrix\((.+)\)$/.exec(tf);
    if (!m) return null;
    return m[1].split(",").map(function (n) {
      return parseFloat(n.trim());
    });
  }

  function paintCssBox(ctx, x, y, cs, isPseudo) {
    var w = parseCssLen(cs.width);
    var h = parseCssLen(cs.height);
    var bTop = parseCssLen(cs.borderTopWidth);
    var bRight = parseCssLen(cs.borderRightWidth);
    var bBottom = parseCssLen(cs.borderBottomWidth);
    var bLeft = parseCssLen(cs.borderLeftWidth);
    if (isPseudo) {
      var content = cs.content;
      if (!content || content === "none") return;
    }
    if (w <= 0 && h <= 0 && bTop + bRight + bBottom + bLeft <= 0) return;
    var rad = boxRadii(cs, w, h);
    var shadows = parseShadows(cs.boxShadow);
    var opacity = parseFloat(cs.opacity);
    if (isNaN(opacity)) opacity = 1;
    ctx.save();
    ctx.globalAlpha *= opacity;
    var mx = parseMatrix(cs.transform);
    if (mx) {
      ctx.translate(x + w / 2, y + h / 2);
      ctx.transform(mx[0], mx[1], mx[2], mx[3], mx[4], mx[5]);
      ctx.translate(-(x + w / 2), -(y + h / 2));
    }
    shadows.forEach(function (sh) {
      if (sh.inset) return;
      roundRectPath(
        ctx,
        x + sh.x - sh.spread,
        y + sh.y - sh.spread,
        w + sh.spread * 2,
        h + sh.spread * 2,
        rad
      );
      ctx.fillStyle = sh.color;
      ctx.fill();
    });
    var clipPts = parsePolygon(cs.clipPath, w, h);
    if (clipPts && clipPts.length) {
      ctx.beginPath();
      ctx.moveTo(x + clipPts[0][0], y + clipPts[0][1]);
      for (var i = 1; i < clipPts.length; i++) ctx.lineTo(x + clipPts[i][0], y + clipPts[i][1]);
      ctx.closePath();
      ctx.clip();
    }
    if (cssOpaque(cs.backgroundColor) && w > 0 && h > 0) {
      roundRectPath(ctx, x, y, w, h, rad);
      ctx.fillStyle = cs.backgroundColor;
      ctx.fill();
    }
    shadows.forEach(function (sh) {
      if (!sh.inset || sh.blur) return;
      ctx.save();
      roundRectPath(ctx, x, y, w, h, rad);
      ctx.clip();
      ctx.fillStyle = sh.color;
      if (sh.y > 0 && Math.abs(sh.x) < 0.5) ctx.fillRect(x, y, w, sh.y);
      else if (sh.x > 0 && Math.abs(sh.y) < 0.5) ctx.fillRect(x, y, sh.x, h);
      else {
        roundRectPath(ctx, x + sh.x, y + sh.y, w, h, rad);
        ctx.fill();
      }
      ctx.restore();
    });
    var sides = [
      ["Top", 0, 0, w, 0, bTop, cs.borderTopColor, cs.borderTopStyle],
      ["Right", w, 0, w, h, bRight, cs.borderRightColor, cs.borderRightStyle],
      ["Bottom", w, h, 0, h, bBottom, cs.borderBottomColor, cs.borderBottomStyle],
      ["Left", 0, h, 0, 0, bLeft, cs.borderLeftColor, cs.borderLeftStyle],
    ];
    var maxRad = Math.max(rad[0], rad[1], rad[2], rad[3]);
    var openFrame =
      !cssOpaque(cs.backgroundColor) &&
      bTop + bRight + bBottom + bLeft > 0 &&
      (maxRad > 1 || (bLeft > 0) !== (bRight > 0));
    var triangle =
      !cssOpaque(cs.backgroundColor) &&
      maxRad <= 1 &&
      ((bLeft > 0 && bTop > 0 && bBottom > 0 && bRight <= 0) ||
        (bTop > 0 && bRight > 0 && bLeft <= 0 && bBottom <= 0));
    if (openFrame) {
      var bcol =
        (bLeft > 0 && cssOpaque(cs.borderLeftColor) && cs.borderLeftColor) ||
        (bRight > 0 && cssOpaque(cs.borderRightColor) && cs.borderRightColor) ||
        (bTop > 0 && cssOpaque(cs.borderTopColor) && cs.borderTopColor) ||
        cs.borderBottomColor;
      paintEvenoddBorder(ctx, x, y, w, h, rad, bTop, bRight, bBottom, bLeft, bcol);
    } else if (triangle && bLeft > 0 && bRight <= 0) {
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + bLeft, y + bTop);
      ctx.lineTo(x, y + h);
      ctx.closePath();
      ctx.fillStyle = cs.borderLeftColor;
      ctx.fill();
    } else if (!cssOpaque(cs.backgroundColor) && bRight > 0 && bBottom > 0 && bTop <= 0 && bLeft <= 0) {
      ctx.save();
      ctx.strokeStyle = cs.borderRightColor;
      ctx.lineWidth = bRight;
      ctx.lineCap = "square";
      ctx.beginPath();
      ctx.moveTo(x + w - bRight / 2, y);
      ctx.lineTo(x + w - bRight / 2, y + h);
      ctx.stroke();
      ctx.strokeStyle = cs.borderBottomColor;
      ctx.lineWidth = bBottom;
      ctx.beginPath();
      ctx.moveTo(x, y + h - bBottom / 2);
      ctx.lineTo(x + w, y + h - bBottom / 2);
      ctx.stroke();
      ctx.restore();
    } else {
      sides.forEach(function (s) {
        if (s[5] <= 0 || String(s[7]).indexOf("solid") === -1 || !cssOpaque(s[6])) return;
        ctx.strokeStyle = s[6];
        ctx.lineWidth = s[5];
        ctx.beginPath();
        ctx.moveTo(x + s[1], y + s[2]);
        ctx.lineTo(x + s[3], y + s[4]);
        ctx.stroke();
      });
    }
    ctx.restore();
  }

  function fillSkelStripes(ctx, w, h) {
    var rad = (-32 * Math.PI) / 180;
    var dx = Math.sin(rad);
    var dy = -Math.cos(rad);
    var half = (Math.abs(w * dx) + Math.abs(h * dy)) / 2;
    var span = Math.sqrt(w * w + h * h) + 22;
    ctx.save();
    ctx.translate(w / 2, h / 2);
    ctx.rotate(Math.atan2(dy, dx));
    ctx.fillStyle = "#f8fafc";
    ctx.fillRect(-span, -span, span * 2, span * 2);
    var x0 = half;
    var x = x0 + 11;
    while (x > -half - 22) x -= 22;
    ctx.fillStyle = "#eef3fb";
    while (x < half + 22) {
      ctx.fillRect(x - 0.5, -span, 12, span * 2);
      x += 22;
    }
    ctx.restore();
  }

  function borderBoxSize(cs) {
    return {
      w:
        parseCssLen(cs.width) +
        parseCssLen(cs.paddingLeft) +
        parseCssLen(cs.paddingRight) +
        parseCssLen(cs.borderLeftWidth) +
        parseCssLen(cs.borderRightWidth),
      h:
        parseCssLen(cs.height) +
        parseCssLen(cs.paddingTop) +
        parseCssLen(cs.paddingBottom) +
        parseCssLen(cs.borderTopWidth) +
        parseCssLen(cs.borderBottomWidth),
    };
  }

  function pseudoOrigin(gx, gy, gw, gh, pcs) {
    var box = borderBoxSize(pcs);
    var x;
    var y;
    if (pcs.left !== "auto" && pcs.left !== "") x = gx + parseCssLen(pcs.left);
    else if (pcs.right !== "auto" && pcs.right !== "") x = gx + gw - parseCssLen(pcs.right) - box.w;
    else x = gx;
    if (pcs.top !== "auto" && pcs.top !== "") y = gy + parseCssLen(pcs.top);
    else if (pcs.bottom !== "auto" && pcs.bottom !== "") y = gy + gh - parseCssLen(pcs.bottom) - box.h;
    else y = gy;
    return { x: x, y: y };
  }

  function paintMaskedStroke(ctx, gx, gy, kind) {
    ctx.save();
    ctx.strokeStyle = "#5b8def";
    ctx.lineWidth = 8;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    if (kind === "robots") {
      ctx.beginPath();
      ctx.moveTo(gx + 18, gy + 28);
      ctx.lineTo(gx + 25, gy + 35);
      ctx.lineTo(gx + 38, gy + 20);
      ctx.stroke();
    } else if (kind === "time") {
      ctx.beginPath();
      ctx.moveTo(gx + 32, gy + 16);
      ctx.lineTo(gx + 32, gy + 32);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(gx + 32, gy + 32);
      ctx.lineTo(gx + 48, gy + 32);
      ctx.stroke();
    }
    ctx.restore();
  }

  function copyComputedStyle(src, dst, pseudo) {
    var cs = pseudo ? getComputedStyle(src, pseudo) : getComputedStyle(src);
    var css = "";
    for (var i = 0; i < cs.length; i++) {
      var p = cs[i];
      css += p + ":" + cs.getPropertyValue(p) + ";";
    }
    dst.style.cssText = css;
  }

  function materializePseudos(src, dst) {
    ["::before", "::after"].forEach(function (pseudo) {
      var cs = getComputedStyle(src, pseudo);
      if (!cs.content || cs.content === "none") return;
      var node = document.createElement("span");
      copyComputedStyle(src, node, pseudo);
      node.style.setProperty("content", "none", "important");
      node.style.setProperty("pointer-events", "none", "important");
      if (pseudo === "::before") dst.insertBefore(node, dst.firstChild);
      else dst.appendChild(node);
    });
  }

  function materializeSkel(src) {
    var dst = src.cloneNode(false);
    copyComputedStyle(src, dst);
    materializePseudos(src, dst);
    var kids = src.children;
    for (var i = 0; i < kids.length; i++) {
      if (kids[i].classList.contains("shot-dl")) continue;
      dst.appendChild(materializeSkel(kids[i]));
    }
    return dst;
  }

  function captureDsSkelDom(el) {
    return new Promise(function (resolve, reject) {
      var r = el.getBoundingClientRect();
      var w = Math.max(1, Math.round(r.width));
      var h = Math.max(1, Math.round(r.height));
      var clone = materializeSkel(el);
      clone.classList.remove("is-shot-exporting");
      clone.style.setProperty("position", "relative", "important");
      clone.style.setProperty("left", "0", "important");
      clone.style.setProperty("top", "0", "important");
      clone.style.setProperty("width", w + "px", "important");
      clone.style.setProperty("height", h + "px", "important");
      clone.style.setProperty("margin", "0", "important");
      clone.style.setProperty("transform", "none", "important");
      clone.style.setProperty("inset", "auto", "important");
      var wrap = document.createElement("div");
      wrap.setAttribute("xmlns", "http://www.w3.org/1999/xhtml");
      wrap.style.cssText =
        "width:" + w + "px;height:" + h + "px;margin:0;padding:0;background:transparent;overflow:hidden;position:relative;";
      wrap.appendChild(clone);
      var xhtml = new XMLSerializer().serializeToString(wrap);
      var cw = w * SCALE;
      var ch = h * SCALE;
      var svg =
        '<svg xmlns="http://www.w3.org/2000/svg" width="' +
        cw +
        '" height="' +
        ch +
        '" viewBox="0 0 ' +
        w +
        " " +
        h +
        '">' +
        '<foreignObject x="0" y="0" width="' +
        w +
        '" height="' +
        h +
        '">' +
        xhtml +
        "</foreignObject></svg>";
      var url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }));
      var settled = false;
      var img = new Image();
      var timer = setTimeout(function () {
        if (settled) return;
        settled = true;
        URL.revokeObjectURL(url);
        reject(new Error("shot-timeout"));
      }, 1800);
      img.onload = function () {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        var canvas = document.createElement("canvas");
        canvas.width = cw;
        canvas.height = ch;
        var ctx = canvas.getContext("2d");
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.drawImage(img, 0, 0, cw, ch);
        URL.revokeObjectURL(url);
        if (!canvasClean(canvas)) {
          reject(new Error("shot-tainted"));
          return;
        }
        resolve(canvas);
      };
      img.onerror = function () {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        URL.revokeObjectURL(url);
        reject(new Error("shot"));
      };
      img.src = url;
    });
  }

  function captureDsSkelExact(el) {
    return captureDsSkelPainted(el);
  }

  function captureDsSkelPainted(el) {
    return new Promise(function (resolve, reject) {
      try {
        var r = el.getBoundingClientRect();
        var w = r.width;
        var h = r.height;
        if (w < 2 || h < 2) {
          reject(new Error("shot-empty"));
          return;
        }
        var canvas = document.createElement("canvas");
        canvas.width = Math.max(2, Math.round(w * SCALE));
        canvas.height = Math.max(2, Math.round(h * SCALE));
        var ctx = canvas.getContext("2d");
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.setTransform(canvas.width / w, 0, 0, canvas.height / h, 0, 0);
        ctx.fillStyle = "#f8fafc";
        ctx.fillRect(0, 0, w, h);
        var scs = getComputedStyle(el);
        ctx.save();
        roundRectPath(ctx, 0, 0, w, h, boxRadii(scs, w, h));
        ctx.clip();
        fillSkelStripes(ctx, w, h);
        var glyph = el.querySelector(".ds-glyph");
        if (glyph) {
          var gcs = getComputedStyle(glyph);
          var gw = parseCssLen(gcs.width);
          var gh = parseCssLen(gcs.height);
          var gr = glyph.getBoundingClientRect();
          var gx = gr.left - r.left;
          var gy = gr.top - r.top;
          paintCssBox(ctx, gx, gy, gcs, false);
          ctx.save();
          if (gcs.overflow === "hidden") {
            roundRectPath(ctx, gx, gy, gw, gh, boxRadii(gcs, gw, gh));
            ctx.clip();
          }
          var kind = el.getAttribute("data-kind");
          if (kind === "robots" || kind === "time") {
            paintMaskedStroke(ctx, gx, gy, kind);
          } else {
            ["::before", "::after"].forEach(function (pseudo) {
              var pcs = getComputedStyle(glyph, pseudo);
              var origin = pseudoOrigin(gx, gy, gw, gh, pcs);
              var cx = origin.x;
              var cy = origin.y;
              if (pcs.boxSizing !== "border-box") {
                cx += parseCssLen(pcs.borderLeftWidth) + parseCssLen(pcs.paddingLeft);
                cy += parseCssLen(pcs.borderTopWidth) + parseCssLen(pcs.paddingTop);
              }
              paintCssBox(ctx, cx, cy, pcs, true);
            });
          }
          ctx.restore();
        }
        ctx.restore();
        if (!canvasClean(canvas)) {
          reject(new Error("shot-tainted"));
          return;
        }
        resolve(canvas);
      } catch (err) {
        reject(err);
      }
    });
  }

  function ensureDsSkelButtons() {
    document.querySelectorAll(".ds-catalog .ds-skel[data-kind]").forEach(function (skel) {
      if (skel.querySelector(".shot-dl")) return;
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "shot-dl";
      btn.setAttribute("aria-label", "下载 2×");
      btn.title = "下载 2×";
      btn.innerHTML = SHOT_DL_SVG;
      skel.appendChild(btn);
    });
  }

  function captureExact(el) {
    return new Promise(function (resolve, reject) {
      if (el.querySelector(".reach-chart, .rc-wires, .file-sample, .llms-pin, .shot-code")) {
        reject(new Error("paint-stage"));
        return;
      }
      var b = shotBounds(el);
      var clone = el.cloneNode(true);
      inlineTree(el, clone);
      prependShotCjk(clone);
      clone.querySelectorAll(".shot-dl, .shot-code-icon").forEach(function (n) {
        n.remove();
      });
      var wrap = document.createElement("div");
      wrap.setAttribute("xmlns", "http://www.w3.org/1999/xhtml");
      var face = document.createElement("style");
      face.textContent = SHOT_CJK_FACE;
      wrap.appendChild(face);
      wrap.style.cssText =
        "width:" +
        b.w +
        "px;height:" +
        b.h +
        "px;margin:0;padding:0;background:transparent;overflow:visible;position:relative;";
      clone.style.setProperty("position", "absolute", "important");
      clone.style.setProperty("left", b.ox + "px", "important");
      clone.style.setProperty("top", b.oy + "px", "important");
      clone.style.setProperty("width", b.rw + "px", "important");
      clone.style.setProperty("height", b.rh + "px", "important");
      clone.style.setProperty("margin", "0", "important");
      clone.style.setProperty("transform", "none", "important");
      wrap.appendChild(clone);
      var xhtml = new XMLSerializer().serializeToString(wrap);
      var cw = Math.max(1, Math.round(b.w * SCALE));
      var ch = Math.max(1, Math.round(b.h * SCALE));
      var svg =
        '<svg xmlns="http://www.w3.org/2000/svg" width="' +
        cw +
        '" height="' +
        ch +
        '" viewBox="0 0 ' +
        b.w +
        " " +
        b.h +
        '" preserveAspectRatio="xMinYMin meet">' +
        '<foreignObject width="' +
        b.w +
        '" height="' +
        b.h +
        '">' +
        xhtml +
        "</foreignObject></svg>";
      var url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }));
      var settled = false;
      var img = new Image();
      var timer = setTimeout(function () {
        if (settled) return;
        settled = true;
        URL.revokeObjectURL(url);
        reject(new Error("shot-timeout"));
      }, 1800);
      img.onload = function () {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        var canvas = document.createElement("canvas");
        canvas.width = cw;
        canvas.height = ch;
        var ctx = canvas.getContext("2d");
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        var nw = img.naturalWidth || cw;
        var nh = img.naturalHeight || ch;
        if (Math.abs(nw / nh - cw / ch) < 0.01) {
          ctx.drawImage(img, 0, 0, cw, ch);
        } else {
          var s = Math.min(cw / nw, ch / nh);
          var dw = nw * s;
          var dh = nh * s;
          ctx.drawImage(img, (cw - dw) / 2, (ch - dh) / 2, dw, dh);
        }
        URL.revokeObjectURL(url);
        if (!canvasClean(canvas)) {
          reject(new Error("shot-tainted"));
          return;
        }
        resolve(canvas);
      };
      img.onerror = function () {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        URL.revokeObjectURL(url);
        reject(new Error("shot"));
      };
      img.src = url;
    });
  }

  function capturePainted(stage) {
    return new Promise(function (resolve, reject) {
      var carouselOnly = stage.querySelector(".mock-carousel--shot") && !stage.querySelector(".an-chrome, .anchor-card, .file-sample, .icon-chrome");
      if (carouselOnly) {
        var imgs = stage.querySelectorAll("img");
        Promise.all([].map.call(imgs, waitImage).concat([readyAnnoFont()]))
          .then(function () {
            resolve(paintStage(stage));
          })
          .catch(reject);
        return;
      }
      var svgs = [].filter.call(stage.querySelectorAll("svg"), function (s) {
        return !s.closest(".shot-dl") && !s.closest(".shot-code");
      });
      var photos = [].filter.call(stage.querySelectorAll("img"), function (i) {
        return !i.closest(".shot-dl");
      });
      Promise.all(svgs.map(loadSvgImage).concat(photos.map(waitImage)).concat([readyAnnoFont()]))
        .then(function (loaded) {
          var map = new Map();
          svgs.forEach(function (s, i) {
            map.set(s, loaded[i]);
          });
          resolve(paintChromeStage(stage, map));
        })
        .catch(function () {
          resolve(paintChromeStage(stage, new Map()));
        });
    });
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
    if (typeof window.__reachWiresLayout === "function") window.__reachWiresLayout();
    requestAnimationFrame(function () {
      var run = stage.querySelector(".reach-chart, .rc-wires, .file-sample, .llms-pin, .shot-code, .an-chrome, .anchor-card")
        ? capturePainted(stage)
        : captureExact(stage)
            .then(function (canvas) {
              if (!canvasClean(canvas)) throw new Error("shot-tainted");
              return canvas;
            })
            .catch(function () {
              return capturePainted(stage);
            });
      run
        .then(function (canvas) {
          try {
            if (!canvasClean(canvas)) throw new Error("shot-tainted");
            done(canvas);
          } catch (e) {
            fail();
          }
        }, fail)
        .then(finish, finish);
    });
  }

  document.addEventListener("click", function (e) {
    var dl = e.target.closest(".shot-dl");
    if (dl) {
      e.preventDefault();
      e.stopPropagation();
      var skel = dl.closest(".ds-skel[data-kind]");
      if (skel) {
        captureDsSkel(skel, dl);
        return;
      }
      var stage = dl.closest(STAGE_SEL);
      if (stage) captureStage(stage, dl);
      return;
    }
    var num = e.target.closest(".shot-num");
    if (num) {
      e.preventDefault();
      e.stopPropagation();
      captureNum(num);
      return;
    }
    var codeBtn = e.target.closest(".shot-code");
    if (codeBtn) {
      e.preventDefault();
      e.stopPropagation();
      captureCode(codeBtn);
      return;
    }
    var dot = e.target.closest(".shot-dot");
    if (dot) {
      e.preventDefault();
      e.stopPropagation();
      captureDot();
      return;
    }
    var stageHit = e.target.closest(STAGE_SEL);
    if (stageHit) {
      if (e.target.closest("a, input, textarea, select, button:not(.shot-dl)")) return;
      e.preventDefault();
      e.stopPropagation();
      captureStage(stageHit, stageHit.querySelector(".shot-dl") || stageHit);
    }
  });

  window.__shotPaintStage = function (stage) {
    return paintChromeStage(stage, new Map());
  };
  window.__shotDsSkel = captureDsSkelExact;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", ensureDsSkelButtons);
  } else {
    ensureDsSkelButtons();
  }
})();
