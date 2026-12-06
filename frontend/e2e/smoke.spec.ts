/**
 * One smoke test per use case of the final diagram (CU01–CU52, without CU18–CU20 which no longer exist): the screen
 * opens for the right role, shows its title and the control the use case needs. Runs after the golden path
 * (project dependency), on the data its English run leaves: Atlas verified, offer 1 published, Sami's CV, his
 * shortlisted application and confirmed interview, Karim accepted after his finished interview. French UI, AI
 * module in replay, no keys. The included use cases (CU33, CU34, CU35) are checked through the screens that
 * trigger them. The numbers are those of backend/app/cas_utilisation.py.
 */
import {expect, test, type APIRequestContext, type Page} from '@playwright/test';
import {API, bearer, signIn} from './helpers';

type Role = 'visiteur' | 'etudiant' | 'representant' | 'administrateur';
const ACCOUNT = {etudiant: 'Sami Ben Salah', representant: 'Leila Haddad', administrateur: 'Administrateur'} as const;

interface Case {
  cu: string;
  title: string;
  role: Role;
  /** A route, or [list route, CSS selectors of the links to follow from there, in order]. */
  url: string | string[];
  heading: string | RegExp;
  check?: (page: Page) => Promise<void>;
  /** data the screen needs, made through the API before it opens */
  setup?: (request: APIRequestContext) => Promise<void>;
}

const button = (name: string) => async (page: Page) => {
  await expect(page.getByRole('button', {name}).first()).toBeVisible();
};
const link = (name: string | RegExp) => async (page: Page) => {
  await expect(page.getByRole('link', {name}).first()).toBeVisible();
};
const text = (s: string | RegExp) => async (page: Page) => {
  await expect(page.getByText(s).filter({visible: true}).first()).toBeVisible();
};
const field = (label: string) => async (page: Page) => {
  await expect(page.getByLabel(label).first()).toBeVisible();
};

/** CU45 and CU46 act on a draft: Leila gets one (offer 1 was published by the golden path). */
const DRAFT = 'Brouillon du test (CU45, CU46)';
async function draft(request: APIRequestContext) {
  const h = await bearer(request, 'rh@atlas-ai.example.com', 'Organisme123!');
  const mine = await (await request.get(`${API}/organisme/offres`, {headers: h})).json();
  if (!mine.some((o: {titre: string}) => o.titre === DRAFT)) {
    expect((await request.post(`${API}/organisme/offres`, {headers: h, data: {titre: DRAFT}})).ok()).toBeTruthy();
  }
}
const onDraft = (name: string) => async (page: Page) => {
  await expect(page.getByRole('row').filter({hasText: DRAFT}).getByRole('button', {name})).toBeVisible();
};

const APPLICATION = ['/organisme/offres', 'a[href$="/candidatures"]', 'a[href^="/organisme/candidatures/"]'];

const CASES: Case[] = [
  // Visiteur and account
  {cu: 'CU01', title: 'Créer un compte et vérifier son email', role: 'visiteur', url: '/inscription', heading: 'Créer un compte', check: button('Créer mon compte')},
  {cu: 'CU01', title: 'Vérification de l’email', role: 'visiteur', url: '/verifier-email?token=invalide', heading: 'Vérification de l’email'},
  {cu: 'CU02', title: 'S’authentifier et terminer sa session', role: 'visiteur', url: '/connexion', heading: 'Connexion étudiant', check: button('Se connecter')},
  {cu: 'CU03', title: 'Réinitialiser son mot de passe', role: 'visiteur', url: '/mot-de-passe-oublie', heading: 'Mot de passe oublié'},
  {cu: 'CU04', title: 'Gérer son compte et sa confidentialité', role: 'etudiant', url: '/compte', heading: 'Compte et confidentialité', check: button('Exporter mes données')},
  {cu: 'CU05', title: 'Consulter les offres publiques', role: 'visiteur', url: '/offres', heading: 'Offres de stage et de PFE'},
  {cu: 'CU05', title: 'Consulter les organismes publics', role: 'visiteur', url: ['/organismes', 'a[href^="/organismes/"]'], heading: /.+/},
  // Étudiant
  {cu: 'CU06', title: 'Gérer son profil', role: 'etudiant', url: '/etudiant/profil', heading: 'Mon profil'},
  {cu: 'CU07', title: 'Déposer un CV', role: 'etudiant', url: '/etudiant/cv', heading: 'Mes CV', check: button('Importer un nouveau CV')},
  {cu: 'CU08', title: 'Définir sa recherche', role: 'etudiant', url: '/etudiant/recherche', heading: 'Ma recherche et mes disponibilités'},
  {cu: 'CU09', title: 'Consulter les offres', role: 'etudiant', url: '/etudiant/offres', heading: 'Rechercher des offres', check: link('Voir l’offre')},
  {cu: 'CU38', title: 'Rechercher et filtrer les offres', role: 'etudiant', url: '/etudiant/offres', heading: 'Rechercher des offres', check: field('Mot-clé')},
  {cu: 'CU37', title: 'Consulter une offre', role: 'etudiant', url: ['/etudiant/offres', 'a[href^="/etudiant/offres/"]'], heading: /.+/, check: text('Compétences demandées')},
  {cu: 'CU10', title: 'Consulter ses offres favorites', role: 'etudiant', url: '/etudiant/favoris', heading: 'Offres favorites'},
  {cu: 'CU11', title: 'Consulter les offres recommandées (CU34)', role: 'etudiant', url: '/etudiant/recommandations', heading: 'Offres recommandées', check: link('Voir l’offre')},
  {
    cu: 'CU12',
    title: 'Consulter le rapport de compatibilité',
    role: 'etudiant',
    url: '/etudiant/recommandations',
    heading: 'Offres recommandées',
    check: async page => {
      await page.getByRole('button', {name: 'Pourquoi ?'}).first().click();
      await expect(page.getByRole('button', {name: 'Masquer'}).first()).toBeVisible();
    },
  },
  {cu: 'CU13', title: 'Déposer une candidature (CU33)', role: 'etudiant', url: ['/etudiant/offres', 'a[href^="/etudiant/offres/"]:not([href="/etudiant/offres/1"])'], heading: /.+/, check: text('Lettre de motivation')},
  {cu: 'CU14', title: 'Gérer ses candidatures', role: 'etudiant', url: '/etudiant/candidatures', heading: 'Mes candidatures'},
  {cu: 'CU15', title: 'Retirer une candidature', role: 'etudiant', url: ['/etudiant/candidatures', 'a[href^="/etudiant/candidatures/"]'], heading: /^Candidature/, check: button('Retirer')},
  {cu: 'CU39', title: 'Consulter une demande d’entretien', role: 'etudiant', url: '/etudiant/entretiens', heading: 'Entretiens', check: link('Commercial AI agent (RAG)')},
  {cu: 'CU40', title: 'Choisir un créneau d’entretien', role: 'etudiant', url: '/etudiant/entretiens', heading: 'Entretiens', check: text('Confirmé')},
  {cu: 'CU41', title: 'Consulter une proposition (invitations)', role: 'etudiant', url: '/etudiant/propositions', heading: 'Propositions', check: text('Invitations à postuler')},
  {cu: 'CU41', title: 'Consulter une proposition (PFE)', role: 'etudiant', url: '/etudiant/propositions?onglet=pfe', heading: 'Propositions', check: text('Les sujets de PFE proposés après une candidature acceptée.')},
  {cu: 'CU16', title: 'Répondre à une proposition', role: 'etudiant', url: '/etudiant/propositions', heading: 'Propositions', check: text('Propositions de PFE')},
  // Organisme
  {cu: 'CU17', title: 'Créer et mettre à jour un organisme', role: 'representant', url: '/organisme/profil', heading: 'Mon organisme'},
  {cu: 'CU17', title: 'Créer et mettre à jour un organisme (membres)', role: 'representant', url: '/organisme/membres', heading: 'Membres de l’organisme', check: button('Ajouter un représentant')},
  {cu: 'CU42', title: 'Consulter ses offres', role: 'representant', url: '/organisme/offres', heading: 'Mes offres', check: link('Candidats recommandés')},
  {
    cu: 'CU43',
    title: 'Ajouter une offre',
    role: 'representant',
    url: '/organisme/offres',
    heading: 'Mes offres',
    check: async page => {
      await page.getByRole('button', {name: 'Rédiger une offre'}).click();
      await expect(page.getByRole('dialog').getByRole('heading', {name: 'Rédiger une offre'})).toBeVisible();
    },
  },
  {cu: 'CU44', title: 'Publier ou suspendre une offre', role: 'representant', url: '/organisme/offres', heading: 'Mes offres', check: button('Suspendre'), setup: draft},
  {cu: 'CU44', title: 'Publier un brouillon', role: 'representant', url: '/organisme/offres', heading: 'Mes offres', check: onDraft('Publier'), setup: draft},
  {cu: 'CU45', title: 'Modifier une offre', role: 'representant', url: '/organisme/offres', heading: 'Mes offres', check: onDraft('Modifier'), setup: draft},
  {cu: 'CU46', title: 'Supprimer une offre', role: 'representant', url: '/organisme/offres', heading: 'Mes offres', check: onDraft('Supprimer'), setup: draft},
  {cu: 'CU47', title: 'Clôturer une offre', role: 'representant', url: '/organisme/offres', heading: 'Mes offres', check: button('Clôturer')},
  {cu: 'CU21', title: 'Rechercher des profils', role: 'representant', url: '/organisme/profils', heading: 'Rechercher des profils'},
  {cu: 'CU22', title: 'Consulter les candidats recommandés (CU34)', role: 'representant', url: ['/organisme/offres', 'a[href$="/recommandes"]'], heading: /Candidats recommandés/},
  {
    cu: 'CU36',
    title: 'Consulter l’explication d’un candidat',
    role: 'representant',
    url: ['/organisme/offres', 'a[href$="/recommandes"]'],
    heading: /Candidats recommandés/,
    check: async page => {
      await page.getByRole('button', {name: 'Pourquoi ?'}).first().click();
      await expect(page.getByRole('button', {name: 'Masquer'}).first()).toBeVisible();
    },
  },
  {cu: 'CU51', title: 'Inviter à postuler à une offre', role: 'representant', url: ['/organisme/offres', 'a[href$="/recommandes"]'], heading: /Candidats recommandés/, check: button('Inviter à postuler')},
  {cu: 'CU23', title: 'Consulter les candidatures', role: 'representant', url: ['/organisme/offres', 'a[href$="/candidatures"]'], heading: /^Candidatures reçues/, check: link('Examiner')},
  {cu: 'CU48', title: 'Rechercher et filtrer les candidatures', role: 'representant', url: ['/organisme/offres', 'a[href$="/candidatures"]'], heading: /^Candidatures reçues/, check: field('Rechercher un candidat')},
  {cu: 'CU49', title: 'Présélectionner pour un entretien', role: 'representant', url: '/organisme/offres/1/candidatures', heading: /^Candidatures reçues/, check: text('Présélectionnée')},
  {cu: 'CU50', title: 'Refuser une candidature', role: 'representant', url: APPLICATION, heading: /^Candidature de/, check: button('Refuser')},
  {cu: 'CU52', title: 'Accepter le candidat (après un entretien terminé)', role: 'representant', url: APPLICATION, heading: /^Candidature de/, check: button('Accepter')},
  {cu: 'CU24', title: 'Demander et planifier un entretien', role: 'representant', url: APPLICATION, heading: /^Candidature de/, check: text('Créneaux proposés (heure de Tunis)')},
  {cu: 'CU24', title: 'Les entretiens de l’organisme', role: 'representant', url: '/organisme/entretiens', heading: 'Entretiens', check: link('Sami Ben Salah')},
  {cu: 'CU25', title: 'Consulter les candidats ayant passé un entretien', role: 'representant', url: '/organisme/entretiens?onglet=entretenus', heading: 'Entretiens', check: link('Karim Mansour')},
  {cu: 'CU26', title: 'Échanger des messages dans une candidature', role: 'representant', url: APPLICATION, heading: /^Candidature de/, check: text('Messages')},
  // Every account
  {cu: 'CU27', title: 'Consulter ses notifications et préférences (CU35)', role: 'etudiant', url: '/notifications', heading: 'Notifications'},
  {cu: 'CU28', title: 'Signaler un contenu ou un compte', role: 'etudiant', url: '/signalements', heading: 'Mes signalements'},
  // Administrateur
  {cu: 'CU29', title: 'Vérifier les organismes', role: 'administrateur', url: '/admin/organismes', heading: 'Vérifier les organismes', check: text('En attente de vérification')},
  {cu: 'CU30', title: 'Modérer les signalements', role: 'administrateur', url: '/admin/signalements', heading: 'Modérer les signalements'},
  {cu: 'CU30', title: 'Modérer les comptes', role: 'administrateur', url: '/admin/utilisateurs', heading: 'Modérer les comptes'},
  {cu: 'CU31', title: 'Gérer les référentiels', role: 'administrateur', url: '/admin/referentiels', heading: 'Gérer les référentiels'},
  {cu: 'CU31', title: 'Gérer le matching', role: 'administrateur', url: '/admin/politique', heading: 'Politique de matching'},
  {cu: 'CU32', title: 'Consulter les indicateurs (administrateur)', role: 'administrateur', url: '/admin/indicateurs', heading: 'Indicateurs de suivi'},
  {cu: 'CU32', title: 'Consulter les indicateurs (organisme)', role: 'representant', url: '/organisme/indicateurs', heading: /^Indicateurs/},
];

for (const c of CASES) {
  test(`${c.cu} ${c.title}`, async ({page, request}) => {
    await c.setup?.(request);
    if (c.role === 'visiteur') {
      await page.goto('/connexion');
      await page.evaluate(() => {
        localStorage.removeItem('stagi.token');
        localStorage.setItem('stagi.lang', 'fr');
      });
    } else {
      await signIn(page, c.role, ACCOUNT[c.role]);
    }
    const [start, ...links] = Array.isArray(c.url) ? c.url : [c.url];
    let url = start;
    for (const selector of links) {
      await page.goto(url);
      const first = page.locator(selector).first();
      await expect(first).toBeAttached();
      url = (await first.getAttribute('href'))!;
    }
    await page.goto(url);
    await expect(page.getByRole('heading', {level: 1, name: c.heading})).toBeVisible();
    await c.check?.(page);
  });
}
