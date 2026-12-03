"""French and English wording of issues, suggestions, strengths and notes (deterministic)."""
from __future__ import annotations

SECTION_NAMES = {
    "fr": {"profile": "Profil", "education": "Formation", "experience": "Expérience", "projects": "Projets",
           "skills": "Compétences", "languages": "Langues", "experience_or_projects": "Expérience ou Projets",
           "certifications": "Certifications", "interests": "Centres d'intérêt", "contact": "Contact"},
    "en": {"profile": "Summary", "education": "Education", "experience": "Experience", "projects": "Projects",
           "skills": "Skills", "languages": "Languages", "experience_or_projects": "Experience or Projects",
           "certifications": "Certifications", "interests": "Interests", "contact": "Contact"},
}

# key -> (message, fix), formatted with the issue params
ISSUES = {
    "fr": {
        "no_text_layer": ("Aucun texte extractible ({chars} caractères) : le PDF est une image ou un scan. "
                          "Un ATS verrait un CV vide.",
                          "Exportez le CV en PDF depuis Word, Google Docs ou LaTeX au lieu de le scanner."),
        "multi_column": ("Mise en page sur plusieurs colonnes : l'ordre de lecture risque d'être mélangé.",
                         "Passez à une seule colonne ; mettez contact et compétences dans le flux principal."),
        "table": ("Contenu placé dans {n} tableau(x) : beaucoup de parseurs lisent mal les cellules.",
                  "Remplacez les tableaux par des listes à puces ou des lignes de texte simples."),
        "graphics": ("{n} barres ou formes graphiques (niveaux de compétence) : un ATS ne les lit pas.",
                     "Écrivez le niveau en texte (ex. « Python : avancé ») au lieu de barres graphiques."),
        "icons": ("{n} petites images ou icônes : leur contenu est ignoré par un ATS.",
                  "Remplacez les icônes par du texte (ex. « Téléphone : … »)."),
        "contact_in_header_footer": ("Email ou téléphone uniquement dans l'en-tête ou le pied de page : "
                                     "beaucoup d'ATS ignorent ces zones.",
                                     "Placez vos coordonnées dans le corps de la page, sous votre nom."),
        "missing_email": ("Aucune adresse email trouvée.", "Ajoutez une adresse email sous votre nom."),
        "missing_phone": ("Aucun numéro de téléphone trouvé.", "Ajoutez un numéro de téléphone sous votre nom."),
        "nonstandard_heading": ("Titre de section non standard : « {heading} ».",
                                "Remplacez-le par « {hint_name} »."),
        "missing_core_section": ("Section « {section_name} » non reconnue.",
                                 "Ajoutez une section intitulée « {section_name} »."),
        "undated_entries": ("{n} entrée(s) sur {total} en formation/expérience sans date lisible "
                            "(ex. « {example} »).",
                            "Datez chaque entrée au format « MM/AAAA – MM/AAAA » ou « Mois AAAA »."),
        "unusual_symbols": ("Symboles décoratifs ({chars}) qui peuvent perturber le parsing.",
                            "Utilisez des puces simples (•, -)."),
        "too_long": ("CV de {pages} pages : trop long pour un stage.", "Ramenez le CV à une page, deux au maximum."),
    },
    "en": {
        "no_text_layer": ("No extractable text ({chars} characters): the PDF is an image or a scan. "
                          "An ATS would see an empty CV.",
                          "Export the CV to PDF from Word, Google Docs or LaTeX instead of scanning it."),
        "multi_column": ("Multi-column layout: the reading order is likely to be scrambled.",
                         "Use a single column; put contact details and skills in the main flow."),
        "table": ("Content placed in {n} table(s): many parsers read table cells badly.",
                  "Replace tables with bullet points or plain text lines."),
        "graphics": ("{n} bars or shapes (skill levels): an ATS cannot read them.",
                     "Write the level as text (e.g. 'Python: advanced') instead of graphic bars."),
        "icons": ("{n} small images or icons: their content is ignored by an ATS.",
                  "Replace icons with text (e.g. 'Phone: ...')."),
        "contact_in_header_footer": ("Email or phone only in the page header or footer: many ATS skip these areas.",
                                     "Put your contact details in the page body, under your name."),
        "missing_email": ("No email address found.", "Add an email address under your name."),
        "missing_phone": ("No phone number found.", "Add a phone number under your name."),
        "nonstandard_heading": ("Non-standard section heading: '{heading}'.", "Rename it '{hint_name}'."),
        "missing_core_section": ("Section '{section_name}' not recognised.", "Add a section titled '{section_name}'."),
        "undated_entries": ("{n} of {total} education/experience entries have no readable date (e.g. '{example}').",
                            "Date every entry as 'MM/YYYY - MM/YYYY' or 'Month YYYY'."),
        "unusual_symbols": ("Decorative symbols ({chars}) that can confuse parsers.", "Use plain bullets (•, -)."),
        "too_long": ("{pages}-page CV: too long for an internship.", "Cut the CV to one page, two at most."),
    },
}

SUGGESTIONS = {
    "fr": {
        "near_miss": "Votre CV décrit « {skill} » avec d'autres mots : écrivez le terme exact « {skill} », "
                     "un ATS ne fait pas le rapprochement.",
        "missing_skill": "Compétence requise absente : « {skill} ». Si vous la maîtrisez, citez-la telle quelle "
                         "dans un projet ; sinon, c'est la prochaine à apprendre.",
        "evidence": "Montrez {skills} dans un projet ou une expérience, pas seulement dans la liste de compétences.",
        "title": "Reprenez les mots de l'intitulé « {title} » dans votre profil ou un titre de projet.",
        "edu_lang": "Indiquez clairement : {items}.",
        "stuffing": "Supprimez les répétitions de mots-clés ({skills}) : un ATS pénalise le bourrage.",
        "quantify": "Ajoutez un résultat chiffré (%, temps gagné, volume) à {n} puce(s) sur {total}.",
        "action": "Commencez chaque puce par un verbe d'action (Développé, Conçu, Optimisé…) : "
                  "{n} puce(s) sur {total} ne le font pas.",
        "skills_count": "Listez davantage de compétences techniques précises ({n} reconnues).",
        "length": "Le CV est court ({words} mots) : détaillez projets et expériences (objectif 350+ mots).",
        "issue": "{fix}",
    },
    "en": {
        "near_miss": "Your CV describes '{skill}' in other words: write the exact term '{skill}', "
                     "an ATS will not make the connection.",
        "missing_skill": "Required skill missing: '{skill}'. If you have it, name it exactly in a project; "
                         "otherwise it is the next one to learn.",
        "evidence": "Show {skills} in a project or an experience, not only in the skills list.",
        "title": "Reuse the words of the job title '{title}' in your summary or a project title.",
        "edu_lang": "State clearly: {items}.",
        "stuffing": "Remove repeated keywords ({skills}): ATS penalise keyword stuffing.",
        "quantify": "Add a measurable result (%, time saved, volume) to {n} of {total} bullets.",
        "action": "Start each bullet with an action verb (Built, Designed, Optimised...): "
                  "{n} of {total} bullets do not.",
        "skills_count": "List more precise technical skills ({n} recognised).",
        "length": "The CV is short ({words} words): detail projects and experience (aim for 350+ words).",
        "issue": "{fix}",
    },
}

STRENGTHS = {
    "fr": {
        "clean_parse": "Mise en page lisible par un ATS : aucune alerte bloquante.",
        "all_sections": "Toutes les sections standard sont reconnues ({sections}).",
        "keywords": "{k} compétence(s) requise(s) sur {n} trouvée(s) telles quelles : {skills}.",
        "evidence": "{k} compétence(s) démontrée(s) dans un projet ou une expérience.",
        "quantified": "{q} puce(s) sur {n} contiennent un résultat chiffré.",
        "contact": "Coordonnées complètes et lisibles (email et téléphone).",
    },
    "en": {
        "clean_parse": "ATS-readable layout: no blocking parsing alert.",
        "all_sections": "All standard sections are recognised ({sections}).",
        "keywords": "{k} of {n} required skills found as written: {skills}.",
        "evidence": "{k} skill(s) demonstrated in a project or an experience.",
        "quantified": "{q} of {n} bullets contain a measurable result.",
        "contact": "Complete, readable contact details (email and phone).",
    },
}

NOTES = {
    "fr": {
        "near_misses_cache_miss": "Recherche de compétences formulées autrement non disponible "
                                  "(AI_MODE=replay, absente du cache).",
        "near_misses_llm_error": "Recherche de compétences formulées autrement indisponible (erreur LLM).",
        "judgment_cache_miss": "Jugement LLM du contenu absent du cache (AI_MODE=replay) : "
                               "score de contenu calculé par heuristiques seulement.",
        "judgment_llm_error": "Jugement LLM du contenu indisponible : score de contenu par heuristiques seulement.",
        "scanned_cap": "Score plafonné à {cap} : sans couche de texte, un ATS ne lit rien.",
    },
    "en": {
        "near_misses_cache_miss": "Near-miss search unavailable (AI_MODE=replay, not in the cache).",
        "near_misses_llm_error": "Near-miss search unavailable (LLM error).",
        "judgment_cache_miss": "LLM content judgment not in the cache (AI_MODE=replay): "
                               "content score from heuristics only.",
        "judgment_llm_error": "LLM content judgment unavailable: content score from heuristics only.",
        "scanned_cap": "Score capped at {cap}: without a text layer an ATS reads nothing.",
    },
}
