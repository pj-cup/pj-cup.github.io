// QR code maker for the session card maker. Pure: no page access, no libraries.
// QR.make(text) returns the code as rows of true (dark) / false, without the white margin, or null when the
// text is too long for any QR code (over 2953 bytes). Byte mode, error correction level L: the codes are shown
// on a screen, where fewer, bigger squares help a camera more than damage repair does.
var QR = (function () {
  "use strict";
  // Level L per version 1-40: error correction bytes per block, and number of blocks (ISO/IEC 18004, table 9).
  var ECC = [7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28, 28, 28, 30, 30, 26, 28, 30, 30, 30, 30,
    30, 30, 30, 30, 30, 30, 30, 30, 30, 30];
  var BLOCKS = [1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8, 8, 9, 9, 10, 12, 12, 12, 13, 14, 15,
    16, 17, 18, 19, 19, 20, 21, 22, 24, 25];
  var MASKS = [
    function (x, y) { return (x + y) % 2 === 0; },
    function (x, y) { return y % 2 === 0; },
    function (x) { return x % 3 === 0; },
    function (x, y) { return (x + y) % 3 === 0; },
    function (x, y) { return (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0; },
    function (x, y) { return x * y % 2 + x * y % 3 === 0; },
    function (x, y) { return (x * y % 2 + x * y % 3) % 2 === 0; },
    function (x, y) { return ((x + y) % 2 + x * y % 3) % 2 === 0; }
  ];

  // Squares left for data and error correction once the fixed patterns are placed.
  function rawBits(v) {
    var n = (16 * v + 128) * v + 64;
    if (v >= 2) {
      var a = Math.floor(v / 7) + 2;
      n -= (25 * a - 10) * a - 55;
      if (v >= 7) n -= 36;
    }
    return n;
  }
  function rawBytes(v) { return Math.floor(rawBits(v) / 8); }
  function dataBytes(v) { return rawBytes(v) - ECC[v - 1] * BLOCKS[v - 1]; }

  // Multiply in GF(2^8) / 0x11D, and Reed-Solomon on top of it.
  function mul(a, b) {
    var z = 0;
    for (var i = 7; i >= 0; i--) { z = z << 1 ^ (z >>> 7) * 0x11D; z ^= (b >>> i & 1) * a; }
    return z;
  }
  function divisor(degree) {
    var out = [], root = 1;
    for (var i = 0; i < degree; i++) out.push(i === degree - 1 ? 1 : 0);
    for (i = 0; i < degree; i++) {
      for (var j = 0; j < degree; j++) out[j] = mul(out[j], root) ^ (out[j + 1] || 0);
      root = mul(root, 2);
    }
    return out;
  }
  function remainder(data, div) {
    var out = div.map(function () { return 0; });
    data.forEach(function (b) {
      var f = b ^ out.shift(); out.push(0);
      div.forEach(function (d, i) { out[i] ^= mul(d, f); });
    });
    return out;
  }

  function encode(bytes, v) {
    var bits = [], size = dataBytes(v), i;
    function put(val, len) { for (var k = len - 1; k >= 0; k--) bits.push(val >>> k & 1); }
    put(4, 4); put(bytes.length, v < 10 ? 8 : 16);
    bytes.forEach(function (b) { put(b, 8); });
    put(0, Math.min(4, size * 8 - bits.length));
    while (bits.length % 8) bits.push(0);
    var data = [];
    for (i = 0; i < bits.length; i += 8) data.push(parseInt(bits.slice(i, i + 8).join(""), 2));
    for (i = 0; data.length < size; i++) data.push(i % 2 ? 0x11 : 0xEC);
    // Split into blocks (the later ones may be a byte longer), then interleave them.
    var n = BLOCKS[v - 1], ecc = ECC[v - 1], raw = rawBytes(v), short = n - raw % n, len = Math.floor(raw / n) - ecc;
    var div = divisor(ecc), blocks = [], at = 0, out = [];
    for (i = 0; i < n; i++) {
      var d = data.slice(at, at += len + (i < short ? 0 : 1));
      blocks.push({ d: d, e: remainder(d, div) });
    }
    for (i = 0; i <= len; i++) blocks.forEach(function (b) { if (i < b.d.length) out.push(b.d[i]); });
    for (i = 0; i < ecc; i++) blocks.forEach(function (b) { out.push(b.e[i]); });
    return out;
  }

  // Lower is easier to scan: long runs, 2x2 blocks, finder look-alikes and uneven dark/light all cost points.
  function penalty(m) {
    var size = m.length, cost = 0, dark = 0;
    function line(get) {
      var s = "";
      for (var i = 0; i < size; i++) s += get(i) ? "1" : "0";
      (s.match(/0{5,}|1{5,}/g) || []).forEach(function (r) { cost += r.length - 2; });
      for (i = 0; i + 11 <= size; i++) {
        var w = s.substr(i, 11);
        if (w === "10111010000" || w === "00001011101") cost += 40;
      }
    }
    for (var a = 0; a < size; a++) {
      line(function (i) { return m[a][i]; });
      line(function (i) { return m[i][a]; });
      for (var b = 0; b < size; b++) {
        if (m[a][b]) dark++;
        if (a && b && m[a][b] === m[a - 1][b] && m[a][b] === m[a][b - 1] && m[a][b] === m[a - 1][b - 1]) cost += 3;
      }
    }
    return cost + Math.floor(Math.abs(dark / (size * size) - 0.5) * 20) * 10;
  }

  function make(text) {
    var bytes = Array.from(new TextEncoder().encode(text)), v = 1;
    while (v <= 40 && bytes.length + (v < 10 ? 2 : 3) > dataBytes(v)) v++;
    if (v > 40) return null;
    var size = v * 4 + 17, m = [], fixed = [], i, j;
    for (i = 0; i < size; i++) { m.push(new Array(size).fill(false)); fixed.push(new Array(size).fill(false)); }
    function set(x, y, on) { if (x >= 0 && y >= 0 && x < size && y < size) { m[y][x] = !!on; fixed[y][x] = true; } }
    function square(cx, cy, r) { // finder (r 4, with its white border) or alignment pattern (r 2)
      for (var dy = -r; dy <= r; dy++) for (var dx = -r; dx <= r; dx++) {
        var d = Math.max(Math.abs(dx), Math.abs(dy));
        set(cx + dx, cy + dy, r === 4 ? d !== 2 && d !== 4 : d !== 1);
      }
    }
    for (i = 0; i < size; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }
    square(3, 3, 4); square(size - 4, 3, 4); square(3, size - 4, 4);
    if (v > 1) {
      var n = Math.floor(v / 7) + 2, step = v === 32 ? 26 : Math.ceil((v * 4 + 4) / (n * 2 - 2)) * 2, pos = [6];
      for (i = n - 2; i >= 0; i--) pos.push(size - 7 - i * step);
      for (i = 0; i < n; i++) for (j = 0; j < n; j++) {
        if (!(i === 0 && j === 0 || i === 0 && j === n - 1 || i === n - 1 && j === 0)) square(pos[i], pos[j], 2);
      }
    }
    function format(mask) {
      var data = 1 << 3 | mask, rem = data, k;
      for (k = 0; k < 10; k++) rem = rem << 1 ^ (rem >>> 9) * 0x537;
      var bits = (data << 10 | rem) ^ 0x5412;
      function bit(b) { return bits >>> b & 1; }
      for (k = 0; k <= 5; k++) set(8, k, bit(k));
      set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8));
      for (k = 9; k < 15; k++) set(14 - k, 8, bit(k));
      for (k = 0; k < 8; k++) set(size - 1 - k, 8, bit(k));
      for (k = 8; k < 15; k++) set(8, size - 15 + k, bit(k));
      set(8, size - 8, 1);
    }
    format(0); // reserves the squares; the real mask is written below
    if (v >= 7) {
      var rem = v;
      for (i = 0; i < 12; i++) rem = rem << 1 ^ (rem >>> 11) * 0x1F25;
      var info = v << 12 | rem;
      for (i = 0; i < 18; i++) {
        var a = size - 11 + i % 3, b = Math.floor(i / 3);
        set(a, b, info >>> i & 1); set(b, a, info >>> i & 1);
      }
    }
    // Data zigzags up and down in two-square columns from the right, skipping the timing column.
    var code = encode(bytes, v), at = 0;
    for (var right = size - 1; right >= 1; right -= 2) {
      if (right === 6) right = 5;
      for (var k = 0; k < size; k++) for (j = 0; j < 2; j++) {
        var x = right - j, y = (right + 1 & 2) === 0 ? size - 1 - k : k;
        if (!fixed[y][x] && at < code.length * 8) { m[y][x] = !!(code[at >>> 3] >>> 7 - (at & 7) & 1); at++; }
      }
    }
    function flip(mask) {
      for (var y = 0; y < size; y++) for (var x = 0; x < size; x++) if (!fixed[y][x] && MASKS[mask](x, y)) m[y][x] = !m[y][x];
    }
    var best = 0, low = Infinity;
    for (i = 0; i < 8; i++) {
      flip(i); format(i);
      var cost = penalty(m);
      if (cost < low) { low = cost; best = i; }
      flip(i); // flipping twice undoes it
    }
    flip(best); format(best);
    return m;
  }

  return { make: make };
})();
