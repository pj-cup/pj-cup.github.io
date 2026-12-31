// Fair match schedule for the session card maker. Pure: no page access, same input = same schedule.
// Schedule.make({players, perMatch: 2|4, courts, minutes, seed, mates, length, added}) returns
//   {rounds: [{start, matches: [[sideA, sideB], ...], rest: [...]}], counts, even, length}
// Players are numbers 0..players-1, start and length are in minutes (start counts from the session start).
// mates (doubles only): [[a, b], ...], teammates who are always on the same side when both are on court. They rest
// together where possible, but equal match counts come first, so one may rest while the other plays.
// When exactly half the players fit on court (8 in doubles on 1 court), taking turns would keep the same two groups
// for ever, so they cross over: after every 4 matches, half of each group swaps with half of the other.
// length is optional: minutes per match picked by hand. Without it, the matches share the whole booking equally.
// added is optional: rounds to put after the ones that fit, each as long as the others. Every added round is planned on
// its own after all the rounds before it, so adding (or removing) one never changes the rounds in front of it.
var Schedule = (function () {
  "use strict";
  var TARGET = 20, SHORTEST = 10; // minutes per match: aimed for, and the least an even split may use
  function gcd(a, b) { return b ? gcd(b, a % b) : a; }
  // Seeded random numbers (mulberry32).
  function random(a) {
    return function () {
      a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function shuffle(list, rnd) {
    for (var i = list.length - 1; i > 0; i--) {
      var j = Math.floor(rnd() * (i + 1)), t = list[i]; list[i] = list[j]; list[j] = t;
    }
    return list;
  }
  // Everyone can play equally often only when rounds is a multiple of players / gcd(players, places per round).
  // Of those, take the one whose matches are closest to TARGET; if all are too short, give up on an even split.
  function roundCount(players, places, minutes) {
    var unit = players / gcd(players, places), best = 0;
    for (var r = unit; minutes / r >= SHORTEST; r += unit) {
      if (!best || Math.abs(minutes / r - TARGET) < Math.abs(minutes / best - TARGET)) best = r;
    }
    if (best) return best;
    // Uneven: aim for TARGET, but add rounds if that's what it takes to get everyone on court at least once.
    var all = Math.ceil(players / places), aim = Math.max(1, Math.round(minutes / TARGET));
    return minutes / all >= SHORTEST ? Math.max(all, aim) : aim;
  }
  // With a match length picked by hand: the most rounds that fit and still split evenly, else the most that fit.
  function fixedCount(players, places, minutes, length) {
    var fits = Math.max(1, Math.floor(minutes / length)), unit = players / gcd(players, places);
    return fits - fits % unit || fits;
  }
  function table(n) { var t = []; for (var i = 0; i < n; i++) t.push(new Array(n).fill(0)); return t; }
  // Visit every pair in a match: fn(a, b, partners?).
  function pairs(match, fn) {
    var a = match[0], b = match[1];
    if (a.length === 2) { fn(a[0], a[1], true); fn(b[0], b[1], true); }
    a.forEach(function (x) { b.forEach(function (y) { fn(x, y, false); }); });
  }
  // Players on court in random order, two by two into sides, with fixed teammates kept together.
  function sides(on, mate, rnd) {
    var teams = [], loose = [];
    on.forEach(function (p) {
      if (mate[p] === undefined || on.indexOf(mate[p]) < 0) loose.push(p);
      else if (p < mate[p]) teams.push([p, mate[p]]);
    });
    shuffle(loose, rnd);
    for (var i = 0; i < loose.length; i += 2) teams.push([loose[i], loose[i + 1]]);
    return shuffle(teams, rnd);
  }
  // first: rounds to keep as they are. every: groups cross over after every so many rounds (0 = never).
  // skip: don't draw random numbers for the kept rounds. Only for added rounds: elsewhere it would change old links.
  function attempt(o, rounds, rnd, mate, first, every, skip) {
    var n = o.players, half = o.perMatch / 2, places = o.perMatch * o.courts;
    var counts = new Array(n).fill(0), rested = new Array(n).fill(0);
    var partner = table(n), rival = table(n), out = [], cost = 0, all = counts.map(function (_, i) { return i; });
    var last = []; // who played in the round before
    for (var r = 0; r < rounds; r++) {
      var kept = first && first[r], cross = every && r && r % every === 0;
      // Always taking whoever has played least keeps the counts within one of each other.
      var order, split = Infinity;
      for (var d = 0; d < (kept && skip ? 0 : mate.length ? 12 : 1) && split; d++) {
        var draw = shuffle(all.slice(), rnd), at = {};
        draw.forEach(function (p, i) { at[p] = i; });
        // Teammates share the earlier place, so they tend to be picked (or rested) together.
        if (mate.length) draw.sort(function (a, b) {
          return (mate[a] === undefined ? at[a] : Math.min(at[a], at[mate[a]])) - (mate[b] === undefined ? at[b] : Math.min(at[b], at[mate[b]]));
        });
        if (cross) {
          // Counts are equal here. Half of each group goes on now, and the other halves follow next round.
          var stay = draw.filter(function (p) { return last.indexOf(p) < 0; }), come = draw.filter(function (p) { return last.indexOf(p) >= 0; });
          draw = stay.slice(0, places / 2).concat(come.slice(0, places / 2), stay.slice(places / 2), come.slice(places / 2));
        } else draw.sort(function (a, b) { return counts[a] - counts[b] || rested[b] - rested[a]; });
        var apart = draw.slice(0, places).filter(function (p) { return mate[p] !== undefined && draw.indexOf(mate[p]) >= places; }).length;
        if (apart < split) { split = apart; order = draw; }
      }
      if (kept) order = [].concat.apply([], kept.matches.map(function (m) { return m[0].concat(m[1]); })).concat(kept.rest);
      else cost += split * 1e6;
      var on = order.slice(0, places), rest = order.slice(places).sort(function (a, b) { return a - b; });
      var best = null, bestCost = Infinity;
      for (var k = 0; k < (kept && skip ? 0 : o.courts > 1 ? 30 : 8); k++) {
        var ms = [], c = 0, i;
        if (mate.length) {
          var teams = sides(on, mate, rnd);
          for (i = 0; i < teams.length; i += 2) ms.push([teams[i], teams[i + 1]]);
        } else {
          shuffle(on, rnd);
          for (i = 0; i < places; i += o.perMatch) ms.push([on.slice(i, i + half), on.slice(i + half, i + o.perMatch)]);
        }
        ms.forEach(function (m) {
          // 2x+1 is what one more meeting adds to the sum of squares, so repeats get spread evenly.
          pairs(m, function (a, b, p) { if (p && mate[a] === b) return; c += p ? 1000 * (2 * partner[a][b] + 1) : 10 * (2 * rival[a][b] + 1); });
        });
        if (c < bestCost) { bestCost = c; best = ms; }
      }
      if (kept) best = kept.matches;
      else cost += bestCost;
      last = on;
      best.forEach(function (m) {
        pairs(m, function (a, b, p) { var t = p ? partner : rival; t[a][b]++; t[b][a]++; });
        m[0].concat(m[1]).forEach(function (p) { counts[p]++; rested[p] = 0; });
      });
      rest.forEach(function (p) { if (rested[p]) cost++; rested[p]++; });
      out.push({ start: Math.round(r * o.each), matches: best, rest: rest });
    }
    return { rounds: out, counts: counts, cost: cost };
  }
  function make(o) {
    var places = o.perMatch * o.courts;
    var rounds = o.length ? fixedCount(o.players, places, o.minutes, o.length) : roundCount(o.players, places, o.minutes);
    var rnd = random((o.seed || 0) + 1), best = null;
    o = Object.assign({}, o, { each: o.length || o.minutes / rounds });
    var mate = []; // mate[player] = their fixed teammate
    if (o.perMatch === 4) (o.mates || []).forEach(function (m) { mate[m[0]] = m[1]; mate[m[1]] = m[0]; });
    function search(first, every, skip) {
      best = null;
      for (var t = 0; t < 300; t++) {
        var a = attempt(o, rounds, rnd, mate, first, every, skip);
        if (!best || a.cost < best.cost) best = a;
      }
    }
    search();
    // Two groups taking turns: keep the first 4 matches, then plan the rest again with the groups crossing over.
    var block = 4 / o.courts;
    var turns = o.players === 2 * places;
    if (turns && rounds > block) search(best.rounds.slice(0, block), block);
    for (var i = 0; i < (o.added || 0); i++) {
      rounds++;
      search(best.rounds, turns ? block : 0, true);
    }
    return {
      rounds: best.rounds, counts: best.counts, length: o.each,
      even: Math.max.apply(null, best.counts) === Math.min.apply(null, best.counts)
    };
  }
  return { make: make };
})();
