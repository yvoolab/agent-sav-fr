#!/usr/bin/env python3
"""Vérifie les outils sans appel au modèle (aucune clé requise) : python3 test_outils.py"""
import agent

assert agent.chercher_commande(numero="cmd-1042")["commandes"][0]["statut"] == "en préparation"
assert agent.chercher_commande(email="K.Nguyen@example.com")["commandes"][0]["numero"] == "CMD-1047"
assert agent.chercher_commande(numero="CMD-9999")["commandes"] == []
assert "erreur" in agent.chercher_commande()
assert agent.bm25("délai de remboursement après retour")[0].startswith("## Délai de remboursement")
assert agent.bm25("livrez-vous en Suisse ?")[0].startswith("## Pays desservis")
assert agent.bm25("tasse cassée à la réception")[0].startswith("## Article cassé")
assert agent.bm25("supprimer mes données personnelles")[0].startswith("## Données personnelles")
assert agent.bm25("tasse fêlée")[0].startswith("## Article cassé")
assert agent.bm25("xyzzy") == []
assert agent.transferer_humain("test", "haute")["transfere"] is True
print("outils : OK")

# Boucle agent sans clé ni réseau : modèle scripté, traces désactivées (span() doit rester neutre).
assert not agent.TRACE
script = iter([
    {"tool_calls": [{"id": "a", "function": {"name": "chercher_commande", "arguments": '{"numero": "CMD-1042"}'}},
                    {"id": "b", "function": {"name": "outil_inconnu", "arguments": "{}"}}]},
    {"content": "Bonjour, votre commande est en préparation."},
])
agent.llm = lambda messages: next(script)
r = agent.traiter("De : x@example.com\nObjet : test\n\nOù est CMD-1042 ?", trace=lambda s: None)
assert r == {"action": "brouillon", "outils": ["chercher_commande", "outil_inconnu"], "motif": None,
             "brouillon": "Bonjour, votre commande est en préparation."}, r
print("boucle agent : OK")

# Précondition : transfert refusé tant que la commande citée n'a pas été vérifiée, accepté ensuite.
script = iter([
    {"tool_calls": [{"id": "a", "function": {"name": "transferer_humain", "arguments": '{"motif": "tiers", "priorite": "normale"}'}}]},
    {"tool_calls": [{"id": "b", "function": {"name": "chercher_commande", "arguments": '{"numero": "CMD-1040"}'}}]},
    {"tool_calls": [{"id": "c", "function": {"name": "transferer_humain", "arguments": '{"motif": "tiers", "priorite": "normale"}'}}]},
    {"content": "Bien reçu."},
])
vu = []
r = agent.traiter("De : inconnu.x@example.com\nObjet : CMD-1040\n\nSuivi de CMD-1040 ?", trace=vu.append)
assert r["action"] == "escalade" and r["outils"] == ["transferer_humain", "chercher_commande", "transferer_humain"], r
assert "Transfert refusé" in vu[1] and "ticket" in vu[5], vu
print("précondition de transfert : OK")

