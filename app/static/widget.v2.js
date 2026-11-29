(function () {
  var script = document.currentScript;
  var url = new URL(script.src);
  var widgetId = url.searchParams.get("id");
  var apiBase = url.origin;

  function el(tag, text) {
    var node = document.createElement(tag);
    if (text) node.textContent = text;
    return node;
  }

  fetch(apiBase + "/widgets/" + encodeURIComponent(widgetId) + "/config")
    .then(function (res) {
      if (!res.ok) throw new Error("config request failed: " + res.status);
      return res.json();
    })
    .then(function (cfg) {
      var box = el("div");
      box.className = "lw-widget";
      box.appendChild(el("h3", cfg.title));
      if (cfg.description) box.appendChild(el("p", cfg.description));

      var form = el("form");
      cfg.fields.forEach(function (f) {
        var label = el("label", f.label);
        var input = f.type === "textarea" ? el("textarea") : el("input");
        if (f.type !== "textarea") input.type = f.type;
        input.name = f.name;
        input.required = !!f.required;
        label.appendChild(el("br"));
        label.appendChild(input);
        form.appendChild(label);
        form.appendChild(el("br"));
      });

            var hp = el("input");
      hp.type = "text";
      hp.name = "website";
      hp.tabIndex = -1;
      hp.autocomplete = "off";
      hp.setAttribute("aria-hidden", "true");
      hp.style.cssText = "position:absolute;left:-9999px;opacity:0;height:0;width:0";
      form.appendChild(hp);

      var button = el("button", cfg.button_text);
      button.type = "submit";
      form.appendChild(button);

      var status = el("p");
      form.appendChild(status);
      box.appendChild(form);

      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var data = {};
        cfg.fields.forEach(function (f) { data[f.name] = form.elements[f.name].value; });
        var body = { widget_id: widgetId, data: data };
        if (hp.value) body.data.website = hp.value;
        button.disabled = true;
        fetch(apiBase + "/submissions", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body)
        })
          .then(function (res) {
            return res.json().then(function (j) { return { ok: res.ok, body: j }; });
          })
          .then(function (r) {
            status.textContent = r.ok ? "Thanks, we got it." : (r.body.error || "Something went wrong.");
            if (r.ok) form.reset();
          })
          .catch(function () { status.textContent = "Network error, please try again."; })
          .then(function () { button.disabled = false; });
      });

            script.parentNode.insertBefore(box, script);
    })
    .catch(function (err) {
      console.error("widget failed to load:", err);
    });
})();