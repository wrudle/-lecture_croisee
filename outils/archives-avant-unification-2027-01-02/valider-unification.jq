.[0] as $old |
.[1] as $new |
.[2] as $p |
([
  $old.sujets[]?.events[]? |
  {date: .date, texte: (.text // ""), url: (.url // ""), org: (.org // "")}
] | sort_by(.date, .texte, .url, .org)) as $anciens_events |
([
  $new.documents[] |
  select(.categorie == "comptes_rendus_officiels") |
  .date as $date | .occurrences[]? |
  {date: $date, texte: (.texte // ""), url: (.url // ""), org: (.org // "")}
] | sort_by(.date, .texte, .url, .org)) as $nouveaux_events |
([$old.seances[]?.date] | sort) as $anciennes_seances |
([$new.documents[] | select(.categorie == "comptes_rendus_officiels" and .afficher_dans_seances == true) | .date] | sort) as $nouvelles_seances |
([
  $p.articles[]? | select(.commune == $old.nom) |
  {date: .date, source: (.source // ""), titre: .titre, url: (.url // ""), note: (.note // ""), sujet: .sujet}
] | sort_by(.date, .titre)) as $ancienne_presse |
([
  $new.documents[] | select(.categorie == "presse_et_autres_sources") |
  {date: .date, source: (.source // ""), titre: .titre, url: (.url // ""), note: (.note // ""), sujet: .occurrences[0].sujet}
] | sort_by(.date, .titre)) as $nouvelle_presse |
{
  "collectivite": $old.nom,
  "evenements_identiques": ($anciens_events == $nouveaux_events),
  "seances_identiques": ($anciennes_seances == $nouvelles_seances),
  "presse_identique": ($ancienne_presse == $nouvelle_presse),
  "sujets_identiques": (([$old.sujets[] | del(.events)]) == $new.sujets),
  "nombre_evenements": ($nouveaux_events | length),
  "nombre_articles": ($nouvelle_presse | length)
}
