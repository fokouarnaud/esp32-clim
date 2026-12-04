#include "ddf/web/page_tableau.h"

namespace ddf {

namespace {

// Thème clair / sombre selon le téléphone, polices système, aucune ressource externe.
// L'état n'est jamais porté par la seule couleur : un libellé l'accompagne toujours.
const char kPage[] = R"CFDDF(<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CF-DDF</title>
<style>
:root{--fond:#f3f4f6;--surf:#fff;--txt:#15191e;--doux:#5b6470;--ligne:#dcdfe4;--acc:#0a63b8;--ok:#1d7442;--sus:#9a5800;--al:#b3261e;--neu:#5b6470}
@media (prefers-color-scheme:dark){:root{--fond:#0e1114;--surf:#161a1f;--txt:#e7eaee;--doux:#9aa3ad;--ligne:#29303a;--acc:#62a8ee;--ok:#53c483;--sus:#f0a443;--al:#ff7468;--neu:#9aa3ad}}
*{box-sizing:border-box}
body{margin:0;background:var(--fond);color:var(--txt);font:15px/1.4 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:960px;margin:0 auto;padding:12px 14px 32px}
header{display:flex;justify-content:space-between;align-items:baseline;gap:8px;padding:4px 2px 12px}
h1{font-size:18px;margin:0;letter-spacing:-.01em}
#lien{font-size:13px;color:var(--doux);text-align:right}
#lien b{color:var(--acc);font-weight:600}
.etat{background:var(--surf);border:1px solid var(--ligne);border-left:6px solid var(--neu);border-radius:10px;padding:14px 16px;margin-bottom:14px}
.etat.ok{border-left-color:var(--ok)}.etat.sus{border-left-color:var(--sus)}.etat.al{border-left-color:var(--al)}
#titre{font-size:22px;font-weight:650;margin:0 0 2px}
.etat.ok #titre{color:var(--ok)}.etat.sus #titre{color:var(--sus)}.etat.al #titre{color:var(--al)}
#defaut{font-size:16px;margin:0 0 8px}
.lignes{display:grid;gap:2px;font-size:14px;color:var(--doux)}
#surete.coupe{color:var(--al);font-weight:600}
h2{font-size:13px;font-weight:600;color:var(--doux);margin:18px 2px 8px}
.grille{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.grille.p{grid-template-columns:repeat(2,1fr)}
.m{background:var(--surf);border:1px solid var(--ligne);border-radius:10px;padding:10px 12px}
.l{display:block;font-size:12.5px;color:var(--doux)}
.v{display:block;font:600 21px/1.25 ui-monospace,"SF Mono",Consolas,monospace;font-variant-numeric:tabular-nums;margin-top:2px}
.p .v{font-size:28px}
.s{display:block;font-size:12.5px;color:var(--doux);margin-top:2px}
.v.inv,.v.t{font:500 17px/1.6 system-ui,sans-serif}.v.inv{color:var(--al)}
.u{font-size:13px;font-weight:500;color:var(--doux);margin-left:3px}
details{background:var(--surf);border:1px solid var(--ligne);border-radius:10px;padding:10px 14px;margin-top:14px}
summary{font-weight:600;color:var(--acc);cursor:pointer}
#fiche{white-space:pre-wrap;font-size:14px;margin:8px 0 0}
footer{font-size:12px;color:var(--doux);margin-top:20px}
</style>
</head>
<body>
<main>
<header><h1>CF-DDF</h1><div id="lien">Connexion à l'armoire…</div></header>
<section class="etat" id="bloc"><p id="titre">En attente des mesures</p><p id="defaut"></p>
<div class="lignes"><span id="surete"></span><span id="ref"></span></div></section>
<details id="dep" hidden><summary>Que faire ?</summary><p id="fiche"></p></details>
<h2>Pressions</h2><div class="grille p" id="g0"></div>
<h2>Grandeurs du cycle</h2><div class="grille" id="g1"></div>
<h2>Températures</h2><div class="grille" id="g2"></div>
<h2>Électrique et contacts</h2><div class="grille" id="g3"></div>
<footer id="pied">Lecture libre. Réglages, acquittement et bypass : connexion administrateur.</footer>
</main>
<script>
const G=[
 [["P_HP","Haute pression","bar",2,"TSAT_CD","Tsat cond."],["P_BP","Basse pression","bar",2,"TSAT_EV","Tsat évap."]],
 [["SH","Surchauffe","°C",1],["SC","Sous-refroidissement","°C",1],["APP_CD","Approche condenseur","°C",1],["DT_REF","Écart refoulement","°C",1]],
 [["T_AMB","Enceinte","°C",1],["T_REF","Refoulement","°C",1],["T_LIQ","Ligne liquide","°C",1],["T_EVI","Entrée évaporateur","°C",1],["T_ASP","Aspiration","°C",1],["T_ACO","Air condenseur","°C",1],["HR_LOC","Humidité locale","%",0]],
 [["I_CMP","Courant compresseur","A",2],["I_VEV","Courant ventilateur évap.","A",2],["U_SEC","Tension secteur","V",0],["PORTE","Porte","",-1],["DEGIV","Dégivrage","",-2]]];
const E={AUCUN:["Fonctionnement normal","ok"],INHIBE:["Diagnostic en attente (démarrage ou dégivrage)",""],SUSPECT:["Défaut suspecté","sus"],CONFIRME:["Défaut confirmé","al"]};
const $=i=>document.getElementById(i);
G.forEach((g,k)=>{$("g"+k).innerHTML=g.map(d=>'<div class="m"><span class="l">'+d[1]+'</span><span class="v" id="v-'+d[0]+'">--</span>'+(d[4]?'<span class="s" id="s-'+d[0]+'"></span>':'')+'</div>').join("")});
function txt(x,n){return x.toFixed(n).replace(".",",")}
function put(id,x,d){const e=$(id);if(x===null||x===undefined){e.className="v inv";e.textContent="invalide";return}
 e.className="v";if(d[3]<0){e.className="v t";e.textContent=d[3]===-1?(x>0.5?"Ouverte":"Fermée"):(x>0.5?"En cours":"Arrêté");return}
 e.innerHTML=txt(x,d[3])+'<span class="u">'+d[2]+'</span>'}
let dernier=0,defaut=null,mode="";
function maj(j){dernier=Date.now();const t=Object.assign({},j.voies,j.derivees);
 G.forEach(g=>g.forEach(d=>{put("v-"+d[0],t[d[0]],d);if(d[4]){const s=t[d[4]];$("s-"+d[0]).textContent=d[5]+" "+(s===null||s===undefined?"invalide":txt(s,1)+" °C")}}));
 const e=E[j.diag.etat]||[j.diag.etat,""];$("bloc").className="etat "+e[1];$("titre").textContent=e[0];
 $("defaut").textContent=j.diag.defaut?j.diag.defaut+" · "+j.diag.libelle+" (score "+Math.round(j.diag.score*100)+" %)":"";
 const s=j.surete;$("surete").textContent=(s.coupe?"Compresseur coupé par sécurité : "+(s.causeLibelle||s.cause)+(s.action?". À faire : "+s.action:""):"Compresseur autorisé")+(s.verrou?" Verrouillé (3 coupures/h) : réarmer sur place.":"")+(s.bypass?", bypass actif":"");
 $("surete").className=s.coupe?"coupe":"";
 $("ref").textContent=j.reference==="apprise"?"Référence saine apprise sur site":"Seuils par défaut (référence non apprise)";
 const h=Date.parse(j.ts)/1000;$("pied").textContent=(h<946684800?"Horloge non réglée (t = "+h+" s)":"Mesure du "+j.ts.replace("T"," à ").replace("Z"," UTC"))+". Lecture libre ; réglages sous connexion administrateur.";
 if(j.diag.defaut!==defaut){defaut=j.diag.defaut;if(defaut){fetch("/api/depannage").then(r=>r.text()).then(f=>{$("fiche").textContent=f;$("dep").hidden=false;$("dep").open=true})}else $("dep").hidden=true}}
function lien(t){mode=t;$("lien").innerHTML=t}
let ws=null,releve=null;
function sonde(){fetch("/api/etat").then(r=>r.json()).then(j=>{if(j.diag)maj(j)}).catch(()=>{})}
function ouvrir(){try{ws=new WebSocket("ws://"+location.host+"/ws")}catch(e){return repli()}
 ws.onopen=()=>{clearInterval(releve);releve=null;lien("<b>En direct</b>")};
 ws.onmessage=m=>{try{maj(JSON.parse(m.data))}catch(e){}};
 ws.onclose=()=>{repli();setTimeout(ouvrir,10000)}}
function repli(){if(!releve){releve=setInterval(sonde,2000);sonde()}lien("Relevé toutes les 2 s")}
setInterval(()=>{const a=Math.round((Date.now()-dernier)/1000);if(dernier&&a>15)$("lien").innerHTML="Données figées depuis "+a+" s"},1000);
ouvrir();
</script>
</body>
</html>
)CFDDF";

}  // namespace

const char* pageTableauDeBord() { return kPage; }

}  // namespace ddf
