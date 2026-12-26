(function () {
  function filenameFrom(a) {
    return a.getAttribute("download") || (a.getAttribute("href") || "").split("/").pop() || "download.zip";
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[download]");
    if (!a) return;
    var href = a.getAttribute("href") || "";
    if (!/\.zip(\?|#|$)/i.test(href)) return;
    e.preventDefault();
    fetch(a.href)
      .then(function (res) {
        if (!res.ok) throw new Error(String(res.status));
        return res.blob();
      })
      .then(function (blob) {
        var url = URL.createObjectURL(blob);
        var tmp = document.createElement("a");
        tmp.href = url;
        tmp.download = filenameFrom(a);
        document.body.appendChild(tmp);
        tmp.click();
        tmp.remove();
        setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
      })
      .catch(function () {
        window.location.href = a.href;
      });
  });
})();
