// Hourly weather forecast for the court, fetched at runtime (it goes stale too
// fast to bake in at build time). The section stays hidden unless this succeeds.
(function () {
  var API_URL = "https://diewland.com/apis/tmd/?lat=13.8137705&lon=100.5538978";
  var TZ = "Asia/Bangkok"; // the API's "time" values are Bangkok local hours

  var section = document.getElementById("forecast");
  var strip = section && section.querySelector("[data-forecast]");
  if (!strip || !window.fetch) return;

  var root = document.documentElement;
  var I18N = {
    en: {
      locale: "en-GB",
      now: "Now",
      today: "Today",
      tomorrow: "Tomorrow",
      cond: {
        1: "Clear", 2: "Partly cloudy", 3: "Cloudy", 4: "Overcast",
        5: "Light rain", 6: "Moderate rain", 7: "Heavy rain", 8: "Thunderstorm",
        9: "Very cold", 10: "Cold", 11: "Cool", 12: "Very hot",
      },
    },
    th: {
      locale: "th-TH",
      now: "ตอนนี้",
      today: "วันนี้",
      tomorrow: "พรุ่งนี้",
      cond: {
        1: "ท้องฟ้าแจ่มใส", 2: "มีเมฆบางส่วน", 3: "เมฆเป็นส่วนมาก", 4: "มีเมฆมาก",
        5: "ฝนตกเล็กน้อย", 6: "ฝนปานกลาง", 7: "ฝนตกหนัก", 8: "ฝนฟ้าคะนอง",
        9: "อากาศหนาวจัด", 10: "อากาศหนาว", 11: "อากาศเย็น", 12: "อากาศร้อนจัด",
      },
    },
  };
  var L = I18N[root.lang] || I18N.en;
  var ICON = {
    1: "☀️", 2: "⛅", 3: "🌥️", 4: "☁️", 5: "🌦️", 6: "🌧️",
    7: "🌧️", 8: "⛈️", 9: "🥶", 10: "❄️", 11: "🌬️", 12: "🥵",
  };

  // Current Bangkok hour as "YYYY-MM-DDTHH", comparable with the API's keys.
  function nowKey() {
    var parts = {};
    new Intl.DateTimeFormat("en-CA", {
      timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", hourCycle: "h23",
    }).formatToParts(new Date()).forEach(function (p) { parts[p.type] = p.value; });
    return parts.year + "-" + parts.month + "-" + parts.day + "T" + parts.hour;
  }

  function dayLabel(day, today) {
    var d = new Date(day + "T12:00:00Z");
    var diff = Math.round((d - new Date(today + "T12:00:00Z")) / 864e5);
    if (diff === 0) return L.today;
    if (diff === 1) return L.tomorrow;
    return d.toLocaleDateString(L.locale, {
      timeZone: "UTC", weekday: "short", day: "numeric", month: "short",
    });
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function render(data) {
    var times = data && data.time, conds = data && data.cond, temps = data && data.temp;
    if (!Array.isArray(times) || !Array.isArray(conds) || !Array.isArray(temps)) return false;
    if (times.length !== conds.length || times.length !== temps.length) return false;

    var now = nowKey();
    var today = now.slice(0, 10);
    var list = el("ol", "fc-list");
    var lastDay = null;
    var count = 0;

    times.forEach(function (key, i) {
      if (typeof key !== "string" || key < now) return;
      var temp = Number(temps[i]);
      if (!isFinite(temp)) return;
      var day = key.slice(0, 10);
      if (day !== lastDay) {
        list.appendChild(el("li", "fc-day", dayLabel(day, today)));
        lastDay = day;
      }
      var condText = L.cond[conds[i]] || "";
      var hour = +key.slice(11, 13);
      var item = el("li", "fc-hour"
        + (hour >= 6 && hour <= 12 ? " fc-morning" : "")
        + (key === now ? " fc-now" : ""));
      item.title = condText;
      item.appendChild(el("span", "fc-time", key === now ? L.now : key.slice(11, 13) + ":00"));
      var icon = el("span", "fc-icon", ICON[conds[i]] || "–");
      icon.setAttribute("role", "img");
      icon.setAttribute("aria-label", condText || "–");
      item.appendChild(icon);
      item.appendChild(el("span", "fc-temp", Math.round(temp) + "°"));
      list.appendChild(item);
      count++;
    });

    if (!count) return false;
    strip.textContent = "";
    strip.appendChild(list);
    section.hidden = false;
    // Let theme.js recompute its right-edge fade now the strip has content.
    strip.dispatchEvent(new Event("scroll"));
    return true;
  }

  fetch(API_URL)
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(render)
    .catch(function () { /* leave the section hidden */ });
})();
