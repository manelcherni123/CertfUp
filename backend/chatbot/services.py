import re
import time
import unicodedata

from accounts.constants import DOMAINE_LABELS, FILIERES, NIVEAUX_ETUDE
from ai_engine import llm
from catalog.models import Certification
from exam_requests.models import DemandeExamen
from results.models import ResultatDeclare

from .models import FAQ

GENERIQUES = set(
    "certification certifications certif certifs certified certificate examen exam associate "
    "professional fundamentals foundation de des du la le les un une en et the of for est sont "
    "dans avec pour sur quel quelle quels quelles bourse frais tekup disponible demande "
    "comment pourquoi quand ou où quoi qui est-ce c'est ce cette ces mon ma mes son sa ses "
    "je tu vous nous ils elles on ai as a avons avez ont etre être faire savoir veux peut "
    "bonjour bonsoir salut merci aussi très bien oui non s'il vous plait".split()
)

SYSTEME = (
    "Tu es l'assistant Certi-Up, l'assistant administratif de TEK-UP. "
    "Réponds comme une personne chaleureuse et naturelle, dans la langue de l'étudiant, "
    "en phrases courtes et claires, sans Markdown. "
    "Tu connais tout l'environnement TEK-UP : filières, cycles et niveaux d'étude, catalogue "
    "des certifications, domaines, disponibilité, bourse, frais TEK-UP, démarches d'examen, "
    "résultats déclarés et informations officielles de la FAQ. "
    "Tu peux expliquer les prérequis, le niveau ou le programme d'une certification uniquement "
    "à partir des DONNÉES fournies, mais tu ne rédiges pas d'exercices ni de sujets d'examen. "
    "Reste dans ce périmètre TEK-UP / Certi-Up ; pour tout autre sujet, réponds poliment que "
    "tu ne peux pas aider et propose de revenir aux questions administratives. "
    "Utilise uniquement les DONNÉES fournies. « Non renseigné » ne veut dire ni oui ni non. "
    "Si une information manque, dis-le simplement et invite à contacter l'administration. "
    "N'invente rien, ne generalize pas à partir d'un seul cas."
)

CONTACT = "Je n'ai pas cette information. Veuillez contacter l'administration."
CACHE_TTL = 180
_CACHE: dict[tuple, tuple[float, str]] = {}


def normaliser(texte):
    texte = unicodedata.normalize("NFKD", (texte or "").lower())
    return "".join(c for c in texte if not unicodedata.combining(c))


def mots(texte):
    return set(re.findall(r"[a-z0-9+#]+", normaliser(texte)))


def certifications_citees(question, limite=4):
    texte = f" {' '.join(re.findall(r'[a-z0-9+#-]+', normaliser(question)))} "
    utiles = mots(question) - GENERIQUES
    scores = []
    for c in Certification.objects.all():
        codes = [normaliser(x) for x in (c.code, c.code_examen) if x]
        score = 100 if any(f" {code} " in texte for code in codes) else 0
        score += 10 * len(utiles & (mots(c.nom) - GENERIQUES))
        score += 3 * len(utiles & mots(f"{c.fournisseur} {c.get_domaine_display()}"))
        if score:
            scores.append((score, c.est_active, c.pk, c))
    scores.sort(key=lambda s: s[:3], reverse=True)
    if scores and scores[0][0] >= 100:
        scores = [s for s in scores if s[0] >= 100]
    return [s[3] for s in scores[:limite]]


def faq_pertinente(question, limite=8):
    utiles = mots(question) - GENERIQUES
    scores = []
    for f in FAQ.objects.filter(est_active=True):
        score = len(utiles & mots(f.question)) * 3 + len(utiles & mots(f.reponse))
        scores.append((score, -f.pk, f))
    scores.sort(key=lambda s: (s[0], s[1]), reverse=True)
    return [s[2] for s in scores[:limite]]


def oui_non(valeur):
    return {True: "Oui", False: "Non", None: "Non renseigné"}[valeur]


def fiche(c):
    return (
        f"- {c.nom} (code {c.code}, {c.fournisseur}) : disponible au catalogue : {oui_non(c.est_active)} ; "
        f"incluse dans la bourse : {oui_non(c.incluse_bourse)} ; "
        f"incluse dans les frais TEK-UP : {oui_non(c.incluse_frais_tekup)} ; "
        f"niveau : {c.get_niveau_display() if c.niveau else 'Non renseigné'} ; "
        f"prérequis : {(c.prerequis or 'Non renseigné')[:200]}"
    )


def concerne_ses_demandes(question):
    t = normaliser(question)
    if "demande" not in t or re.search(r"\bcomment\b", t):
        return False
    return bool(re.search(r"\b(ma|mes|statut|traite\w*|acceptee?|refusee?|avancement|suivi)\b|ou en est", t))


def reponse_demandes(etudiant, certifications):
    """Construite sans IA : aucune donnée personnelle n'est envoyée au fournisseur."""
    demandes = DemandeExamen.objects.filter(student=etudiant).select_related("certification")
    if certifications:
        demandes = demandes.filter(certification__in=certifications)
    demandes = list(demandes[:5])
    if not demandes:
        return "Je ne trouve aucune demande d'examen correspondante sur votre compte."
    lignes = []
    for d in demandes:
        ligne = f"• {d.certification.nom} (demande du {d.date_demande:%d/%m/%Y}) : {d.get_statut_display()}"
        if d.commentaire_administration:
            ligne += f". Commentaire de l'administration : {d.commentaire_administration}"
        lignes.append(ligne)
    return "Voici vos demandes d'examen :\n" + "\n".join(lignes)


def concerne_ses_resultats(question):
    t = normaliser(question)
    if not re.search(r"resultat|reussi|score|attestation", t):
        return False
    return bool(re.search(r"\b(mon|ma|mes|declare\w*|valide\w*|statut|reussi|non reussi)\b", t))


def reponse_resultats(etudiant, certifications):
    resultats = ResultatDeclare.objects.filter(student=etudiant).select_related("certification")
    if certifications:
        resultats = resultats.filter(certification__in=certifications)
    resultats = list(resultats[:5])
    if not resultats:
        return "Je ne trouve aucun résultat déclaré correspondant sur votre compte."
    lignes = []
    for r in resultats:
        ligne = f"• {r.certification.nom} : {r.get_issue_display()}, {r.get_statut_display()} (déclaré le {r.date_declaration:%d/%m/%Y})"
        if r.score is not None:
            ligne += f", score {r.score}/100"
        if r.commentaire_administration:
            ligne += f". Commentaire de l'administration : {r.commentaire_administration}"
        lignes.append(ligne)
    return "Voici vos résultats déclarés :\n" + "\n".join(lignes)


def reponse_rapide(question):
    t = normaliser(question)
    mots_q = mots(question)
    if re.fullmatch(r"(bonjour|bonsoir|salut|hello|hi|coucou|hey|salam|bonjour !|salut !)", t.strip()):
        return "Bonjour ! Je suis l'assistant Certi-Up. Comment puis-je vous aider avec TEK-UP, vos certifications, la bourse ou vos démarches ?"
    if re.search(r"\b(merci|remercie|thx|thanks)\b", t) and len(mots_q) <= 5:
        return "Avec plaisir ! Si vous avez une autre question sur TEK-UP, je suis là."
    if re.search(r"\b(que peux-tu faire|que fais-tu|aide|capa\w*|comment ca marche|qui es-tu)\b", t) and len(mots_q) <= 10:
        return (
            "Je peux vous renseigner sur les certifications du catalogue TEK-UP (disponibilité, prérequis, "
            "bourse, frais), sur les filières et niveaux, sur la FAQ officielle et sur le suivi de vos "
            "demandes d'examen ou de vos résultats déclarés. Posez-moi votre question !"
        )
    return ""


def _historique_normalise(historique, precedente=""):
    tours = []
    for item in (historique or [])[-6:]:
        q = str(item.get("question", ""))[:500].strip()
        r = str(item.get("reponse", ""))[:600].strip()
        if q:
            tours.append((q, r))
    if not tours and precedente:
        tours.append((precedente[:500], ""))
    return tours


def construire_donnees(question, tours, certifs):
    blocs = ["CERTIFICATIONS CITÉES :\n" + ("\n".join(map(fiche, certifs)) or "aucune")]
    if "bourse" in mots(f"{question} {' '.join(q for q, _ in tours)}"):
        incluses = Certification.objects.filter(est_active=True, incluse_bourse=True)
        noms = ", ".join(c.nom for c in incluses[:15]) or "aucune n'est renseignée comme incluse"
        blocs.append(f"INCLUSES DANS LA BOURSE ({incluses.count()}) : {noms}")
    actives = Certification.objects.filter(est_active=True).count()
    blocs.append(
        f"TEK-UP : {len(FILIERES)} filières ({', '.join(label for _, label in FILIERES)}) ; "
        f"niveaux : {', '.join(label for _, label in NIVEAUX_ETUDE)} ; "
        f"domaines : {', '.join(DOMAINE_LABELS.values())} ; "
        f"certifications disponibles au catalogue : {actives}."
    )
    faq = faq_pertinente(question)
    blocs.append("FAQ OFFICIELLE :\n" + ("\n".join(f"Q: {f.question}\nR: {f.reponse}" for f in faq) or "aucune entrée correspondante"))
    if tours:
        blocs.append("HISTORIQUE :\n" + "\n".join(f"Étudiant : {q}\nAssistant : {r}" for q, r in tours))
    return "\n\n".join(blocs)


def _cache_get(key):
    hit = _CACHE.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    if hit:
        _CACHE.pop(key, None)
    return None


def _cache_set(key, valeur):
    if len(_CACHE) >= 200:
        now = time.monotonic()
        for k in [k for k, (expire, _) in _CACHE.items() if expire <= now][:50]:
            _CACHE.pop(k, None)
        if len(_CACHE) >= 200:
            _CACHE.clear()
    _CACHE[key] = (time.monotonic() + CACHE_TTL, valeur)


def preparer(etudiant, question, historique=None, precedente=""):
    """Retourne une réponse directe (str) ou un couple (systeme, user) pour le LLM."""
    tours = _historique_normalise(historique, precedente)
    certifs = certifications_citees(question)
    if not certifs and tours:
        certifs = certifications_citees(tours[-1][0])

    if concerne_ses_demandes(question):
        return reponse_demandes(etudiant, certifs)
    if concerne_ses_resultats(question):
        return reponse_resultats(etudiant, certifs)
    rapide = reponse_rapide(question)
    if rapide:
        return rapide

    contexte = construire_donnees(question, tours, certifs)
    user = f"DONNÉES :\n{contexte}\n\nQUESTION : {question}"
    return SYSTEME, user


def _fallback(question, certifs):
    if certifs:
        return (
            "L'assistant IA est momentanément indisponible, mais voici ce que le catalogue TEK-UP "
            "indique pour votre question :\n" + "\n".join(map(fiche, certifs))
        )
    return "L'assistant IA est momentanément indisponible. " + CONTACT


def repondre(etudiant, question, precedente="", historique=None):
    prepared = preparer(etudiant, question, historique, precedente)
    if isinstance(prepared, str):
        return prepared
    systeme, user = prepared
    cle = (normaliser(question), user)
    cache = _cache_get(cle)
    if cache is not None:
        return cache
    try:
        reponse = llm.chat_text(systeme, user, temperature=0.3, max_tokens=300, timeout=20) or CONTACT
    except (llm.LLMNotConfigured, llm.LLMError):
        return _fallback(question, certifications_citees(question))
    _cache_set(cle, reponse)
    return reponse


def repondre_stream(etudiant, question, historique=None, precedente=""):
    """Yield chunks progressively for a fluid, human-like typing effect."""
    prepared = preparer(etudiant, question, historique, precedente)
    if isinstance(prepared, str):
        yield prepared
        return
    systeme, user = prepared
    cle = (normaliser(question), user)
    cache = _cache_get(cle)
    if cache is not None:
        yield cache
        return
    morceaux = []
    try:
        for morceau in llm.chat_text_stream(systeme, user, temperature=0.3, max_tokens=300, timeout=20):
            morceaux.append(morceau)
            yield morceau
    except (llm.LLMNotConfigured, llm.LLMError):
        yield _fallback(question, certifications_citees(question))
        return
    if morceaux:
        _cache_set(cle, "".join(morceaux))
