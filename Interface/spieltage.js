(() => {
  const el = id => document.getElementById(id);
  const liga = el("archiv-liga"), saison = el("saison"), runde = el("runde");
  const namen = ["", "1. Bundesliga", "2. Bundesliga", "3. Liga"];
  const daten = window.saisons || {};
  function options(select, obj, label, reverse=false) {
    const keys = Object.keys(obj).sort((a,b)=>a-b);
    if (reverse) keys.reverse();
    select.replaceChildren(...keys.map(k=>new Option(label(k),k)));
  }
  function seasons() {
    const alt = saison.value;
    options(saison,daten[liga.value],j=>j+"/"+String(+j+1).slice(-2),true);
    if (daten[liga.value][alt]) saison.value = alt;
    days();
  }
  function days() {
    options(runde,daten[liga.value][saison.value],t=>t+". Spieltag");
    const tage = daten[liga.value][saison.value];
    runde.value = Object.keys(tage).filter(t=>tage[t].some(m=>Number.isFinite(m[2]))).pop() || runde.options[0].value;
    render();
  }
  function render() {
    const spiele = daten[liga.value][saison.value];
    el("vorher").disabled = runde.selectedIndex===0;
    el("nachher").disabled = runde.selectedIndex===runde.length-1;
    el("stand").textContent = "Tabelle bis einschließlich "+runde.value+". Spieltag";
    const teams = new Map();
    const liste = el("partien");
    liste.replaceChildren();
    for (const [tag, matches] of Object.entries(spiele)) {
      for (const [h,g,x,y,ph,pg,status] of matches) {
        if (!status) for (const name of [h,g]) {
          if (!teams.has(name)) teams.set(name,{name,s:0,u:0,n:0,t:0,gt:0,p:0});
        }
        const fertig = Number.isFinite(x) && Number.isFinite(y);
        if (tag===runde.value) {
          const row = document.createElement("div");
          for (const v of [h,fertig ? x+" : "+y : (status || "offen"),g]) {
            const span = document.createElement("span");
            span.textContent = v;
            if (v===h || v===g) {
              span.className = "vereinszeile";
              const bild = wappenElement(v);
              bild.setAttribute("aria-hidden","true");
              span.prepend(bild);
            }
            row.append(span);
          }
          liste.append(row);
        }
        if (!fertig || +tag>+runde.value) continue;
        for (const [name,a,b,p] of [[h,x,y,ph],[g,y,x,pg]]) {
          const team = teams.get(name);
          team[a>b?"s":a===b?"u":"n"]++;
          team.t+=a;
          team.gt+=b;
          team.p+=p ?? (a>b?3:a===b?1:0);
        }
      }
    }
    const body = el("rangliste");
    body.replaceChildren();
    const diff = a=>a.t-a.gt;
    const wert = a=>+saison.value<1995 ? a.t/(a.gt || 0.00001) : diff(a);
    const offen = Object.entries(spiele).filter(([t])=>+t<=+runde.value).flatMap(([,r])=>r).filter(m=>m[2]===null && !m[6]).length;
    el("regel-info").hidden = false;
    el("regel-info").textContent = (+saison.value<1995 ? "Zwei-Punkte-Regel · Torquotient" : "Drei-Punkte-Regel") + (offen ? " · Ohne Wertung für "+offen+" offene Spiele" : "");
    [...teams.values()].sort((a,b)=>b.p-a.p || wert(b)-wert(a) || b.t-a.t || a.name.localeCompare(b.name,"de"))
      .forEach((a,i)=>{
        const row = body.insertRow();
        for (const v of [i+1,a.name,a.s+a.u+a.n,a.s,a.u,a.n,a.t+":"+a.gt,diff(a),a.p])
          row.insertCell().textContent = v;
      });
  }
  liga.onchange = seasons;
  saison.onchange = days;
  runde.onchange = render;
  el("vorher").onclick = ()=>{ runde.selectedIndex--; render(); };
  el("nachher").onclick = ()=>{ runde.selectedIndex++; render(); };
  options(liga,daten,k=>namen[k]);
  seasons();
})();
