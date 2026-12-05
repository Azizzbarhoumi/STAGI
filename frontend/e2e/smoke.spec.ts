/**
 * One smoke test per use case (CU01–CU36): the screen opens for the right role, shows its title and the
 * control the use case needs. Runs after the golden path (project dependency), on the data it leaves: Atlas
 * verified, the offer published, Sami's CV, his application and interview. AI module in replay, no keys.
 * The included use cases (CU33, CU34, CU35) are checked through the screens that trigger them.
 */
import {expect, test, type Page} from '@playwright/test';
import {signIn} from './helpers';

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
}

const button = (name: string) => async (page: Page) => {
  await expect(page.getByRole('button', {name}).first()).toBeVisible();
};
const link = (name: string | RegExp) => async (page: Page) => {
  await expect(page.getByRole('link', {name}).first()).toBeVisible();
};
const text = (s: string | RegExp) => async (page: Page) => {
  await expect(page.getByText(s).first()).toBeVisible();
};

const CASES: Case[] = [
  {cu: 'CU01', title: 'Créer un compte et vérifier son email', role: 'visiteur', url: '/inscription', heading: 'Créer un compte', check: button('Créer mon compte')},
  {cu: 'CU01', title: 'Vérification de l’email', role: 'visiteur', url: '/verifier-email?token=invalide', heading: 'Vérification de l’email'},
  {cu: 'CU02', title: 'S’authentifier', role: 'visiteur', url: '/connexion', heading: 'Connexion étudiant', check: button('Se connecter')},
  {cu: 'CU03', title: 'Réinitialiser son mot de passe', role: 'visiteur', url: '/mot-de-passe-oublie', heading: 'Mot de passe oublié'},
  {cu: 'CU04', title: 'Gérer son compte et sa confidentialité', role: 'etudiant', url: '/compte', heading: 'Compte et confidentialité', check: button('Exporter mes données')},
  {cu: 'CU05', title: 'Consulter les offres publiques', role: 'visiteur', url: '/offres', heading: 'Offres de stage et de PFE'},
  {cu: 'CU05', title: 'Consulter les organismes publics', role: 'visiteur', url: ['/organismes', 'a[href^="/organismes/"]'], heading: /.+/},
  {cu: 'CU06', title: 'Gérer son profil étudiant', role: 'etudiant', url: '/etudiant/profil', heading: 'Mon profil'},
  {cu: 'CU07', title: 'Gérer ses CV versionnés', role: 'etudiant', url: '/etudiant/cv', heading: 'Mes CV', check: button('Importer un nouveau CV')},
  {cu: 'CU08', title: 'Définir sa recherche et ses disponibilités', role: 'etudiant', url: '/etudiant/recherche', heading: 'Ma recherche et mes disponibilités'},
  {cu: 'CU09', title: 'Rechercher et filtrer les offres', role: 'etudiant', url: '/etudiant/offres', heading: 'Rechercher des offres'},
  {cu: 'CU10', title: 'Gérer ses offres favorites', role: 'etudiant', url: '/etudiant/favoris', heading: 'Offres favorites'},
  {cu: 'CU11', title: 'Consulter les offres recommandées (CU34)', role: 'etudiant', url: '/etudiant/recommandations', heading: 'Offres recommandées', check: link('Voir l’offre')},
  {
    cu: 'CU12',
    title: 'Consulter l’explication d’un matching',
    role: 'etudiant',
    url: ['/etudiant/recommandations', 'a[href^="/etudiant/offres/"]'],
    heading: /.+/,
    check: async page => {
      await page.getByRole('button', {name: 'Pourquoi ?'}).first().click();
      await expect(page.getByRole('button', {name: 'Masquer'}).first()).toBeVisible();
    },
  },
  {cu: 'CU13', title: 'Déposer une candidature (CU33)', role: 'etudiant', url: ['/etudiant/offres', 'a[href^="/etudiant/offres/"]:not([href="/etudiant/offres/1"])'], heading: /.+/, check: text('Lettre de motivation')},
  {cu: 'CU14', title: 'Suivre ses candidatures et leur historique', role: 'etudiant', url: '/etudiant/candidatures', heading: 'Mes candidatures'},
  {cu: 'CU15', title: 'Retirer une candidature', role: 'etudiant', url: ['/etudiant/candidatures', 'a[href^="/etudiant/candidatures/"]'], heading: /^Candidature/},
  {cu: 'CU16', title: 'Répondre à une proposition de PFE', role: 'etudiant', url: '/etudiant/propositions', heading: 'Propositions de PFE'},
  {cu: 'CU17', title: 'Créer et mettre à jour un organisme', role: 'representant', url: '/organisme/profil', heading: 'Mon organisme'},
  {cu: 'CU18', title: 'Gérer les membres d’un organisme', role: 'representant', url: '/organisme/membres', heading: 'Membres de l’organisme', check: button('Ajouter un représentant')},
  {cu: 'CU19', title: 'Rédiger et modifier une offre PFE', role: 'representant', url: '/organisme/offres', heading: 'Mes offres', check: button('Rédiger une offre')},
  {cu: 'CU20', title: 'Publier, suspendre ou clôturer une offre', role: 'representant', url: '/organisme/offres', heading: 'Mes offres', check: button('Suspendre')},
  {cu: 'CU21', title: 'Rechercher des profils étudiants visibles', role: 'representant', url: '/organisme/profils', heading: 'Rechercher des profils'},
  {cu: 'CU22', title: 'Consulter les candidats recommandés (CU34)', role: 'representant', url: ['/organisme/offres', 'a[href$="/recommandes"]'], heading: /Candidats recommandés/},
  {
    cu: 'CU36',
    title: 'Consulter l’explication d’un candidat recommandé',
    role: 'representant',
    url: ['/organisme/offres', 'a[href$="/recommandes"]'],
    heading: /Candidats recommandés/,
    check: async page => {
      await page.getByRole('button', {name: 'Pourquoi ?'}).first().click();
      await expect(page.getByRole('button', {name: 'Masquer'}).first()).toBeVisible();
    },
  },
  {cu: 'CU23', title: 'Examiner et décider sur une candidature', role: 'representant', url: ['/organisme/offres', 'a[href$="/candidatures"]'], heading: /^Candidatures reçues/, check: link('Examiner')},
  {cu: 'CU24', title: 'Planifier et gérer un entretien (représentant)', role: 'representant', url: '/organisme/entretiens', heading: 'Entretiens'},
  {cu: 'CU24', title: 'Confirmer un entretien (étudiant)', role: 'etudiant', url: '/etudiant/entretiens', heading: 'Entretiens'},
  {cu: 'CU25', title: 'Envoyer une proposition de PFE', role: 'representant', url: ['/organisme/offres', 'a[href$="/candidatures"]', 'a[href^="/organisme/candidatures/"]'], heading: /^Candidature de/},
  {cu: 'CU26', title: 'Échanger des messages sur une candidature', role: 'representant', url: ['/organisme/offres', 'a[href$="/candidatures"]', 'a[href^="/organisme/candidatures/"]'], heading: /^Candidature de/, check: text('Messages')},
  {cu: 'CU27', title: 'Consulter ses notifications et préférences (CU35)', role: 'etudiant', url: '/notifications', heading: 'Notifications'},
  {cu: 'CU28', title: 'Signaler un contenu ou un compte', role: 'etudiant', url: '/signalements', heading: 'Mes signalements'},
  {cu: 'CU29', title: 'Vérifier les organismes', role: 'administrateur', url: '/admin/organismes', heading: 'Vérifier les organismes', check: button('Vérifier')},
  {cu: 'CU30', title: 'Modérer les signalements', role: 'administrateur', url: '/admin/signalements', heading: 'Modérer les signalements'},
  {cu: 'CU30', title: 'Modérer les comptes', role: 'administrateur', url: '/admin/utilisateurs', heading: 'Modérer les comptes'},
  {cu: 'CU31', title: 'Gérer les référentiels', role: 'administrateur', url: '/admin/referentiels', heading: 'Gérer les référentiels'},
  {cu: 'CU31', title: 'Gérer la politique de matching', role: 'administrateur', url: '/admin/politique', heading: 'Politique de matching'},
  {cu: 'CU32', title: 'Consulter les indicateurs (administrateur)', role: 'administrateur', url: '/admin/indicateurs', heading: 'Indicateurs de suivi'},
  {cu: 'CU32', title: 'Consulter les indicateurs (organisme)', role: 'representant', url: '/organisme/indicateurs', heading: /^Indicateurs/},
];

for (const c of CASES) {
  test(`${c.cu} ${c.title}`, async ({page}) => {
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
