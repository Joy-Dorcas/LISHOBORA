"use strict";
var T = {
  en: { intro: "Enter the child's measurements. This tool supports, and does not replace, a health worker.", age: "Age (months)", sex: "Sex", weight: "Weight (kg)", height: "Length or height (cm)", muac: "MUAC (cm), optional", oedema: "Swelling of both feet", appetite: "Appetite", signs: "Danger signs", question: "Question (optional)", key: "Access key (if required)", submit: "Assess", advice: "Advice", M: "Boy", F: "Girl", good: "Good", poor: "Poor",
        levels: { urgent: "URGENT: go to a health facility today", refer: "Refer to a health facility", monitor: "Monitor and re-measure", none: "No referral needed" }, zlabel: "Z-scores", err: "Could not assess: " },
  sw: { intro: "Weka vipimo vya mtoto. Zana hii inasaidia, na haichukui nafasi ya, mhudumu wa afya.", age: "Umri (miezi)", sex: "Jinsia", weight: "Uzito (kg)", height: "Urefu (sm)", muac: "MUAC (sm), si lazima", oedema: "Uvimbe wa miguu yote miwili", appetite: "Hamu ya kula", signs: "Dalili hatari", question: "Swali (si lazima)", key: "Ufunguo wa kufikia (ikihitajika)", submit: "Tathmini", advice: "Ushauri", M: "Mvulana", F: "Msichana", good: "Nzuri", poor: "Mbaya",
        levels: { urgent: "HARAKA: nenda kituo cha afya leo", refer: "Peleka kituo cha afya", monitor: "Fuatilia na upime tena", none: "Hakuna haja ya kupelekwa" }, zlabel: "Z-scores", err: "Imeshindwa kutathmini: " }
};
var signs = [];
function $(id) { return document.getElementById(id); }
function lang() { return $("lang").value; }
function render() {
  var t = T[lang()];
  document.documentElement.lang = lang();
  $("intro").textContent = t.intro;
  document.querySelectorAll("[data-k]").forEach(function (e) { e.textContent = t[e.getAttribute("data-k")]; });
  $("sex").options[0].text = t.M; $("sex").options[1].text = t.F;
  $("appetite").options[0].text = t.good; $("appetite").options[1].text = t.poor;
  var box = $("signs"); box.textContent = "";
  signs.forEach(function (s) {
    var l = document.createElement("label"), c = document.createElement("input"), sp = document.createElement("span");
    c.type = "checkbox"; c.value = s.code; sp.textContent = s[lang()];
    l.appendChild(c); l.appendChild(sp); box.appendChild(l);
  });
}
$("lang").addEventListener("change", render);
fetch("/v1/danger-signs").then(function (r) { return r.json(); }).then(function (j) { signs = j; render(); }).catch(render);
$("f").addEventListener("submit", function (ev) {
  ev.preventDefault();
  var t = T[lang()];
  var body = { age_months: parseFloat($("age").value), sex: $("sex").value, weight_kg: parseFloat($("weight").value),
    height_cm: parseFloat($("height").value), oedema: $("oedema").checked, appetite: $("appetite").value,
    danger_signs: Array.prototype.map.call(document.querySelectorAll("#signs input:checked"), function (c) { return c.value; }),
    lang: lang() };
  if ($("muac").value) body.muac_cm = parseFloat($("muac").value);
  if ($("question").value.trim()) body.question = $("question").value.trim();
  var headers = { "Content-Type": "application/json" };
  if ($("key").value) headers["X-API-Key"] = $("key").value;
  fetch("/v1/assess", { method: "POST", headers: headers, body: JSON.stringify(body) })
    .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
    .then(function (res) {
      $("out").hidden = false;
      if (!res.ok) {
        var d = res.j.detail; $("banner").className = ""; $("banner").textContent = t.err + (typeof d === "string" ? d : JSON.stringify(d));
        $("alerts").textContent = ""; $("text").textContent = ""; $("qnote").textContent = ""; $("z").textContent = ""; return;
      }
      var j = res.j;
      $("banner").className = j.referral_level; $("banner").textContent = t.levels[j.referral_level];
      var ul = $("alerts"); ul.textContent = "";
      j.alerts.forEach(function (a) { var li = document.createElement("li"); li.textContent = a; ul.appendChild(li); });
      $("text").textContent = j.counselling.text;
      $("qnote").textContent = j.question_note || "";
      var z = j.assessment.zscores;
      $("z").textContent = t.zlabel + ": weight-for-age " + z.wfa + ", height-for-age " + z.hfa + ", weight-for-height " + z.wfh;
    })
    .catch(function (e) { $("out").hidden = false; $("banner").className = ""; $("banner").textContent = t.err + e.message; });
});
render();
