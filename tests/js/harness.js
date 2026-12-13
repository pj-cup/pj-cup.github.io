// Injected into <head> of a page under test, before the page's own scripts (see tests/browser.py).
// Stubs the browser APIs a headless run can't use and records what the page hands them.
(function () {
  "use strict";
  window.__copied = [];
  window.__prompts = [];
  // No share sheet: pages fall back to the clipboard, which we record.
  Object.defineProperty(Navigator.prototype, "share", { value: undefined, configurable: true });
  Object.defineProperty(Navigator.prototype, "canShare", { value: undefined, configurable: true });
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: {
      writeText: function (t) { window.__copied.push(String(t)); return Promise.resolve(); },
      write: function () { return Promise.resolve(); }
    }
  });
  window.prompt = function (msg, value) { window.__prompts.push([msg, value]); return null; };

  var T = {
    $: function (sel, root) { return (root || document).querySelector(sel); },
    $$: function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); },
    wait: function (ms) { return new Promise(function (r) { setTimeout(r, ms || 0); }); },
    click: function (sel) {
      var el = typeof sel === "string" ? T.$(sel) : sel;
      if (!el) throw new Error("click: no element for " + sel);
      el.click();
      return el;
    },
    // Set a form control and fire the event the page listens for.
    set: function (sel, value, type) {
      var el = typeof sel === "string" ? T.$(sel) : sel;
      if (!el) throw new Error("set: no element for " + sel);
      el.value = value;
      el.dispatchEvent(new Event(type || "change", { bubbles: true }));
      return el;
    },
    text: function (sel) { var el = T.$(sel); return el ? el.textContent : null; },
    done: function (result) { T._write({ ok: true, result: result === undefined ? null : result }); },
    fail: function (e) { T._write({ ok: false, error: String(e && e.stack || e) }); },
    _write: function (obj) {
      var pre = document.createElement("pre");
      pre.id = "__result";
      pre.textContent = JSON.stringify(obj);
      document.documentElement.appendChild(pre);
    }
  };
  window.T = T;
  window.addEventListener("error", function (e) { (window.__errors = window.__errors || []).push(String(e.message)); });
})();
