// 解析捷报 analysisJs：同赛事基准、主队主场/客队客场率、近况（全场只用 [8]/[9]）
const fs = require("fs");
const ids = { 周五001: 3041413, 周五002: 3119723, 周五003: 3019233, 周五004: 2993909, 周五005: 2996595, 周五006: 3018905, 周五007: 3008412, 周五008: 3123051 };
const rowsOf = arr => (arr || []).map(s => s.split("|"));
const out = {};
for (const [num, id] of Object.entries(ids)) {
  const src = fs.readFileSync(`${__dirname}/data${id}.js`, "utf8").replace(/^\uFEFF/, "");
  const d = new Function(src + "; return {ScoreAll, ScoreHome, ScoreGuest, h_data, a_data, v_data, teamNames, sclassNames: typeof sclassNames!=='undefined'?sclassNames:null};")();
  const name = Object.fromEntries(d.teamNames.map(t => [t.TeamId, t.cn]));
  const home = d.h_data[0] && (d.h_data[0][4]);
  const H = rowsOf(d.ScoreHome), G = rowsOf(d.ScoreGuest);
  const sum = (R, i) => R.reduce((a, r) => a + Number(r[i] || 0), 0);
  const base = H.length ? { league_home: sum(H, 9) / sum(H, 5), league_away: sum(G, 9) / sum(G, 5), n_home_games: sum(H, 5), n_away_games: sum(G, 5) } : null;
  const recent = (rows, tid) => rows.slice(0, 10).map(r => {
    const isHome = r[4] === tid; const gf = isHome ? r[8] : r[9], ga = isHome ? r[9] : r[8];
    return `${r[0]} [${r[1]}] ${isHome ? "主" : "客"} vs ${name[isHome ? r[6] : r[4]] || (isHome ? r[6] : r[4])} ${r[8]}-${r[9]} (${gf > ga ? "W" : gf < ga ? "L" : "D"})`;
  });
  // 主/客队 id：取 h_data 中两队出现最多者
  const freq = rows => { const c = {}; rows.forEach(r => { c[r[4]] = (c[r[4]] || 0) + 1; c[r[6]] = (c[r[6]] || 0) + 1; }); return Number(Object.entries(c).sort((a, b) => b[1] - a[1])[0][0]); };
  const hid = freq(d.h_data), aid = freq(d.a_data);
  const hrow = H.find(r => Number(r[2]) === hid), arow = G.find(r => Number(r[2]) === aid);
  const allH = rowsOf(d.ScoreAll).find(r => Number(r[2]) === hid), allA = rowsOf(d.ScoreAll).find(r => Number(r[2]) === aid);
  out[num] = {
    id, home: name[hid], away: name[aid], hid, aid, sclass: d.h_data[0] && d.h_data[0][1], base,
    homeAtHome: hrow && { n: +hrow[5], w: +hrow[6], d: +hrow[7], l: +hrow[8], gf: +hrow[9], ga: +hrow[10], gfpg: hrow[9] / hrow[5], gapg: hrow[10] / hrow[5] },
    awayAtAway: arow && { n: +arow[5], w: +arow[6], d: +arow[7], l: +arow[8], gf: +arow[9], ga: +arow[10], gfpg: arow[9] / arow[5], gapg: arow[10] / arow[5] },
    tableAll: { home: allH && `${allH[1]}名 ${allH[5]}场${allH[6]}胜${allH[7]}平${allH[8]}负 ${allH[9]}:${allH[10]} ${allH[17]}分`, away: allA && `${allA[1]}名 ${allA[5]}场${allA[6]}胜${allA[7]}平${allA[8]}负 ${allA[9]}:${allA[10]} ${allA[17]}分`, teams: rowsOf(d.ScoreAll).length },
    recentH: recent(d.h_data, hid), recentA: recent(d.a_data, aid),
    h2h: d.v_data.slice(0, 5).map(r => `${r[0]} ${name[r[4]] || r[4]} ${r[8]}-${r[9]} ${name[r[6]] || r[6]}`),
  };
}
fs.writeFileSync(`${__dirname}/parsed.json`, JSON.stringify(out, null, 1));
for (const [k, v] of Object.entries(out)) {
  console.log(`\n## ${k} ${v.home} vs ${v.away} sclass=${v.sclass}`);
  console.log("基准", v.base && JSON.stringify(Object.fromEntries(Object.entries(v.base).map(([a, b]) => [a, +b.toFixed(4)]))));
  console.log("主队主场", JSON.stringify(v.homeAtHome), "| 客队客场", JSON.stringify(v.awayAtAway));
  console.log("积分", JSON.stringify(v.tableAll));
}
