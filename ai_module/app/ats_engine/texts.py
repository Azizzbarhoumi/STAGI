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

# Checklist items: id -> (label, fix). The fix is shown only when points were lost.
ITEMS = {
    "fr": {
        "single_column": ("Mise en page sur une seule colonne",
                          "Passez à une seule colonne : un ATS lit souvent deux colonnes dans le désordre."),
        "no_tables": ("Aucun contenu dans des tableaux",
                      "Sortez compétences, expériences et formation des tableaux : écrivez-les en lignes ou en puces."),
        "email_in_body": ("Email dans le corps de la page",
                          "Écrivez votre email sous votre nom, pas dans l'en-tête ou le pied de page."),
        "phone_in_body": ("Téléphone dans le corps de la page",
                          "Écrivez votre numéro sous votre nom, pas dans l'en-tête ou le pied de page."),
        "profile_link": ("Lien LinkedIn ou GitHub", "Ajoutez l'URL de votre LinkedIn ou de votre GitHub sous vos coordonnées."),
        "standard_headings": ("Titres de section standard",
                              "Utilisez les titres standard manquants : {missing}."),
        "dates": ("Dates lisibles sur les entrées",
                  "Datez chaque formation et expérience au mois près (« 09/2024 – 06/2025 » ou « Sept. 2024 »)."),
        "length": ("Deux pages au maximum", "Ramenez le CV à une page, deux au maximum."),
        "clean_bullets": ("Puces simples", "Remplacez les symboles décoratifs ({chars}) par des puces simples (•, -)."),
        "action_verbs": ("Puces commençant par un verbe d'action",
                         "Commencez chaque puce par un verbe d'action (Développé, Conçu, Réduit…) : {bad} sur {n} ne le font pas."),
        "quantified": ("Résultats chiffrés",
                       "Ajoutez un résultat chiffré (%, durée, volume, nombre d'utilisateurs) : {bad} puce(s) sur {n} n'en ont pas."),
        "named_tech": ("Technologies nommées dans les puces",
                       "Nommez l'outil ou le langage utilisé dans chaque puce : {bad} sur {n} n'en citent aucun."),
        "project_completeness": ("Projets complets (objectif, technologies, résultat ou rôle)",
                                 "Pour chaque projet, écrivez l'objectif, les technologies et le résultat obtenu ou votre rôle. {detail}"),
        "bullet_length": ("Puces de 8 à 30 mots",
                          "Gardez chaque puce entre 8 et 30 mots : {bad} sur {n} sont hors de cette plage."),
        "specific_profile": ("Profil qui nomme un domaine ou un poste visé",
                             "Dans les 3 premières lignes du profil, nommez le poste ou le domaine visé (ex. « stage en IA générative »)."),
        "spelling": ("Orthographe et grammaire", "Corrigez : {errors}."),
        "required_literal": ("Compétences requises écrites telles quelles",
                             "Si vous avez utilisé {missing}, écrivez le terme exact avec le projet où vous l'avez utilisé."),
        "in_context": ("Compétences démontrées dans les puces",
                       "Montrez {skills} dans une puce de projet ou d'expérience, pas seulement dans la liste de compétences."),
        "title_relevance": ("Intitulé du poste repris dans le profil ou un titre de projet",
                            "Reprenez les mots de l'intitulé « {title} » dans votre profil s'ils décrivent ce que vous visez."),
        "education_languages": ("Niveau d'études et langues demandés", "Indiquez clairement : {items}."),
        "structured_section": ("Section compétences structurée",
                               "Regroupez les compétences par catégorie (« Langages : … », « Outils : … »)."),
        "breadth": ("Au moins {min} compétences techniques reconnues",
                    "Seulement {n} compétences reconnues : nommez précisément les outils et langages que vous avez utilisés."),
        "two_entries": ("Au moins 2 projets ou expériences datés",
                        "Ajoutez des projets ou expériences datés ({n} trouvé(s))."),
        "education_complete": ("Formation complète (établissement, diplôme, dates)",
                               "Écrivez pour chaque formation l'établissement, le diplôme et les dates."),
        "extras": ("Certifications, prix ou activités",
                   "Si vous en avez, ajoutez une section Certifications ou Activités (hackathon, club, prix)."),
        "work_experience": ("Stage ou expérience professionnelle datée",
                            "Si vous avez fait un stage ou un emploi, ajoutez-le avec ses dates dans une section Expérience."),
        "stuffing": ("Pénalité de bourrage de mots-clés",
                     "Supprimez les répétitions ({skills}) : un ATS pénalise le bourrage."),
    },
    "en": {
        "single_column": ("Single-column layout", "Use a single column: an ATS often reads two columns out of order."),
        "no_tables": ("No content inside tables",
                      "Move skills, experience and education out of tables: write them as lines or bullets."),
        "email_in_body": ("Email in the page body", "Put your email under your name, not in the page header or footer."),
        "phone_in_body": ("Phone in the page body", "Put your phone number under your name, not in the page header or footer."),
        "profile_link": ("LinkedIn or GitHub link", "Add your LinkedIn or GitHub URL to your contact details."),
        "standard_headings": ("Standard section headings", "Use the missing standard headings: {missing}."),
        "dates": ("Parseable dates on entries",
                  "Date every education and experience entry to the month ('09/2024 - 06/2025' or 'Sep 2024')."),
        "length": ("Two pages at most", "Cut the CV to one page, two at most."),
        "clean_bullets": ("Plain bullets", "Replace the decorative symbols ({chars}) with plain bullets (•, -)."),
        "action_verbs": ("Bullets start with an action verb",
                         "Start each bullet with an action verb (Built, Designed, Reduced...): {bad} of {n} do not."),
        "quantified": ("Quantified results",
                       "Add a measurable result (%, time, volume, number of users): {bad} of {n} bullets have none."),
        "named_tech": ("Technologies named in bullets", "Name the tool or language used in each bullet: {bad} of {n} name none."),
        "project_completeness": ("Complete projects (goal, technologies, result or role)",
                                 "For each project, state the goal, the technologies and the result or your role. {detail}"),
        "bullet_length": ("Bullets of 8 to 30 words", "Keep each bullet between 8 and 30 words: {bad} of {n} are outside."),
        "specific_profile": ("Summary names a target domain or role",
                             "In the first 3 lines of your summary, name the role or field you target (e.g. 'generative AI internship')."),
        "spelling": ("Spelling and grammar", "Fix: {errors}."),
        "required_literal": ("Required skills written as such",
                             "If you have used {missing}, write the exact term with the project where you used it."),
        "in_context": ("Skills shown in bullets", "Show {skills} in a project or experience bullet, not only in the skills list."),
        "title_relevance": ("Job title words in the summary or a project title",
                            "Reuse the words of the job title '{title}' in your summary if they describe what you target."),
        "education_languages": ("Required education level and languages", "State clearly: {items}."),
        "structured_section": ("Structured skills section", "Group skills by category ('Languages: ...', 'Tools: ...')."),
        "breadth": ("At least {min} recognised technical skills",
                    "Only {n} skills recognised: name the exact tools and languages you used."),
        "two_entries": ("At least 2 dated projects or experiences", "Add dated projects or experiences ({n} found)."),
        "education_complete": ("Complete education entry (institution, degree, dates)",
                               "Write the institution, the degree and the dates for each education entry."),
        "extras": ("Certifications, awards or activities",
                   "If you have any, add a Certifications or Activities section (hackathon, club, award)."),
        "work_experience": ("Dated internship or work experience",
                            "If you did an internship or a job, add it with its dates under Experience."),
        "stuffing": ("Keyword stuffing penalty", "Remove the repetitions ({skills}): ATS penalise keyword stuffing."),
    },
}

LABELS = {
    "fr": {"poor": "faible", "needs_work": "à améliorer", "good": "bon", "strong": "solide"},
    "en": {"poor": "poor", "needs_work": "needs work", "good": "good", "strong": "strong"},
}

CHECKLIST_NOTES = {
    "fr": {"checklist_cache_miss": "Vérifications par lecture (projets, profil, orthographe) absentes du cache "
                                   "(AI_MODE=replay) : ces points valent 0.",
           "checklist_llm_error": "Vérifications par lecture indisponibles (erreur LLM) : ces points valent 0."},
    "en": {"checklist_cache_miss": "Reading checks (projects, summary, spelling) not in the cache (AI_MODE=replay): "
                                   "these items score 0.",
           "checklist_llm_error": "Reading checks unavailable (LLM error): these items score 0."},
}
