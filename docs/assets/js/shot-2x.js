(function () {
  var STAGE_SEL = "#types .an-stage[data-shot], #anatomy .an-shot-anno > .an-stage[data-shot]";
  var H2C_SRC = "https://cdn.jsdelivr.net/npm/html2canvas@1.4.1/dist/html2canvas.min.js";
  var h2cLoading = null;
  var FREEZE_PROPS = [
    "fontSize", "lineHeight", "letterSpacing", "fontWeight",
    "paddingTop", "paddingRight", "paddingBottom", "paddingLeft",
    "marginTop", "marginRight", "marginBottom", "marginLeft",
    "width", "height", "minWidth", "maxWidth", "minHeight", "maxHeight",
    "gap", "rowGap", "columnGap", "borderRadius"
  ];

  function loadHtml2Canvas() {
    if (window.html2canvas) return Promise.resolve(window.html2canvas);
    if (h2cLoading) return h2cLoading;
    h2cLoading = new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = H2C_SRC;
      s.onload = function () {
        if (window.html2canvas) resolve(window.html2canvas);
        else reject(new Error("html2canvas missing"));
      };
      s.onerror = function () {
        h2cLoading = null;
        reject(new Error("html2canvas load failed"));
      };
      document.head.appendChild(s);
    });
    return h2cLoading;
  }

  function paintComputed(src, dest) {
    var cs = getComputedStyle(src);
    FREEZE_PROPS.forEach(function (prop) {
      dest.style[prop] = cs[prop];
    });
    dest.style.containerType = "normal";
    dest.style.aspectRatio = "auto";
  }

  function freezeClone(origRoot, cloneRoot) {
    paintComputed(origRoot, cloneRoot);
    var origs = origRoot.querySelectorAll("*");
    var clones = cloneRoot.querySelectorAll("*");
    var n = Math.min(origs.length, clones.length);
    for (var i = 0; i < n; i++) paintComputed(origs[i], clones[i]);
  }

  function downloadCanvas(canvas, name) {
    var a = document.createElement("a");
    a.download = name || "shot-2x.png";
    a.href = canvas.toDataURL("image/png");
    a.click();
  }

  function captureStage(stage, btn) {
    stage.classList.add("is-shot-exporting");
    btn.disabled = true;
    loadHtml2Canvas()
      .then(function (html2canvas) {
        return html2canvas(stage, {
          scale: 2,
          useCORS: true,
          backgroundColor: "#f4f4f5",
          logging: false,
          scrollX: 0,
          scrollY: 0,
          onclone: function (doc, clone) {
            freezeClone(stage, clone);
          }
        });
      })
      .then(function (canvas) {
        downloadCanvas(canvas, stage.getAttribute("data-shot") || "shot-2x.png");
      })
      .catch(function () {
        btn.title = "导出失败";
        setTimeout(function () { btn.title = "下载 2×"; }, 1600);
      })
      .then(function () {
        stage.classList.remove("is-shot-exporting");
        btn.disabled = false;
      });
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
    var num = e.target.closest(".shot-num");
    if (!num) return;
    e.preventDefault();
    e.stopPropagation();
    var stage = document.querySelector("#anatomy .an-shot-anno > .an-stage[data-shot]");
    if (stage) captureStage(stage, num);
  });
})();
