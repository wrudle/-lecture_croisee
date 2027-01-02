def fmt: split("-") | "\(.[2])/\(.[1])/\(.[0])";

def occurrence:
  . as $occ |
  ($occ.event | del(.date, .text, .url, .org)) +
  {sujet: $occ.sujet, texte: ($occ.event.text // "")} +
  (if ($occ.event.url // "") != "" then {url: $occ.event.url} else {} end) +
  (if ($occ.event.org // "") != "" then {org: $occ.event.org} else {} end);

def document_depuis_seance($c; $events):
  . as $s |
  ($s | del(.date, .themes, .url)) +
  {
    id: ("doc-" + $s.date),
    categorie: "comptes_rendus_officiels",
    nature: (
      if ($s.url // "") | test("\\.pdf($|\\?)"; "i") then "pdf"
      elif ($s.url // "") != "" then "page_web"
      elif $c.nom == "Optevoz" then "pdf"
      else "autre"
      end
    ),
    date: $s.date,
    titre: ((if $c.type == "intercommunalité" then "Conseil communautaire du " else "Séance du " end) + ($s.date | fmt)),
    source: "",
    themes: ($s.themes // []),
    note: "",
    afficher_dans_seances: true,
    occurrences: [$events[] | select(.date == $s.date) | occurrence]
  } +
  (if ($s.url // "") != "" then {url: $s.url} else {} end);

def document_orphelin($c; $groupe):
  ($groupe[0].date) as $date |
  {
    id: ("doc-" + $date + "-evenement"),
    categorie: "comptes_rendus_officiels",
    nature: "autre",
    date: $date,
    titre: ("Événement du " + ($date | fmt)),
    source: "",
    themes: [],
    note: "Document reconstitué depuis une occurrence qui n’avait pas de séance correspondante dans l’ancien modèle.",
    afficher_dans_seances: false,
    occurrences: [$groupe[] | occurrence]
  };

def document_depuis_presse($a; $index):
  ($a | del(.commune, .sujet, .date, .source, .titre, .url, .note)) +
  {
    id: ("presse-" + $a.date + "-" + ($index | tostring)),
    categorie: "presse_et_autres_sources",
    nature: "article_presse",
    date: $a.date,
    titre: $a.titre,
    source: ($a.source // ""),
    note: ($a.note // ""),
    occurrences: [{sujet: $a.sujet, texte: ""}]
  } +
  (if ($a.url // "") != "" then {url: $a.url} else {} end);

.[0] as $c |
.[1] as $p |
($c.sujets // []) as $sujets |
([
  $sujets[] as $su |
  ($su.events // [])[] as $e |
  {date: $e.date, sujet: $su.id, event: $e}
]) as $events |
([
  ($c.seances // [])[] | document_depuis_seance($c; $events)
]) as $seances |
([
  ($events | group_by(.date)[]) as $groupe |
  select(([$c.seances[]?.date] | index($groupe[0].date)) == null) |
  document_orphelin($c; $groupe)
]) as $orphelins |
([
  ($p.articles // []) | to_entries[] |
  .key as $index | .value as $a |
  select($a.commune == $c.nom) |
  document_depuis_presse($a; $index)
]) as $articles |
($c | del(.seances, .sujets)) +
{
  version: 2,
  sujets: [$sujets[] | del(.events)],
  documents: (($seances + $orphelins + $articles) | sort_by(.date, .categorie, .id))
}
