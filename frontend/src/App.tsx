/**
 * Routes of the four actors. Every screen belongs to a use case of the document (CUxx in the comments);
 * the Visiteur pages are public, the others are guarded by role.
 */
import {lazy, Suspense, type ReactNode} from 'react';
import {BrowserRouter, Navigate, Route, Routes} from 'react-router';
import {LinkProvider} from '@astryxdesign/core/Link';
import {AuthProvider, HOME, useAuth, type Role} from './auth/AuthContext';
import {NotificationsProvider} from './auth/NotificationsContext';
import {RequireRole} from './auth/RequireRole';
import {AppLayout, PublicLayout} from './components/AppLayout';
import {RouterLink} from './components/RouterLink';
import {Loading} from './components/States';

// Visiteur
const Offres = lazy(() => import('./pages/public/Offres')); // CU05 CU09 CU38
const OffrePublique = lazy(() => import('./pages/public/OffreDetail')); // CU05
const Organismes = lazy(() => import('./pages/public/Organismes')); // CU05
const OrganismePublic = lazy(() => import('./pages/public/OrganismeDetail')); // CU05
const Connexion = lazy(() => import('./pages/auth/Connexion')); // CU02
const Inscription = lazy(() => import('./pages/auth/Inscription')); // CU01
const VerifierEmail = lazy(() => import('./pages/auth/VerifierEmail')); // CU01
const MotDePasseOublie = lazy(() => import('./pages/auth/MotDePasseOublie')); // CU03
const Reinitialiser = lazy(() => import('./pages/auth/Reinitialiser')); // CU03
// tout utilisateur authentifié
const Notifications = lazy(() => import('./pages/commun/Notifications')); // CU27
const Signalements = lazy(() => import('./pages/commun/Signalements')); // CU28
const Compte = lazy(() => import('./pages/commun/Compte')); // CU04 CU27
// Étudiant
const Recommandations = lazy(() => import('./pages/etudiant/Recommandations')); // CU11 CU12
const OffresEtudiant = lazy(() => import('./pages/etudiant/Offres')); // CU09 CU38
const OffreEtudiant = lazy(() => import('./pages/etudiant/OffreDetail')); // CU37 CU13 CU33
const Favoris = lazy(() => import('./pages/etudiant/Favoris')); // CU10
const Candidatures = lazy(() => import('./pages/etudiant/Candidatures')); // CU14
const CandidatureEtudiant = lazy(() => import('./pages/etudiant/CandidatureDetail')); // CU14 CU15 CU40 CU26
const EntretiensEtudiant = lazy(() => import('./pages/etudiant/Entretiens')); // CU39 CU40
const Propositions = lazy(() => import('./pages/etudiant/Propositions')); // CU41 CU16
const MesCV = lazy(() => import('./pages/etudiant/MesCV')); // CU07
const Profil = lazy(() => import('./pages/etudiant/Profil')); // CU06
const Recherche = lazy(() => import('./pages/etudiant/Recherche')); // CU08
// Représentant d'organisme
const MesOffres = lazy(() => import('./pages/organisme/MesOffres')); // CU42 CU44 CU46 CU47
const OffreCandidatures = lazy(() => import('./pages/organisme/OffreCandidatures')); // CU23 CU48 CU49 CU50 CU52
const CandidatureOrganisme = lazy(() => import('./pages/organisme/CandidatureDetail')); // CU23 CU49 CU50 CU52 CU24 CU26
const CandidatsRecommandes = lazy(() => import('./pages/organisme/CandidatsRecommandes')); // CU22 CU36 CU51
const Profils = lazy(() => import('./pages/organisme/Profils')); // CU21
const EntretiensOrganisme = lazy(() => import('./pages/organisme/Entretiens')); // CU24 CU25
const Organisme = lazy(() => import('./pages/organisme/Organisme')); // CU17
const Membres = lazy(() => import('./pages/organisme/Membres')); // CU17 (members)
const IndicateursOrganisme = lazy(() => import('./pages/organisme/Indicateurs')); // CU32
// Administrateur
const AdminOrganismes = lazy(() => import('./pages/admin/Organismes')); // CU29
const AdminSignalements = lazy(() => import('./pages/admin/Signalements')); // CU30
const AdminUtilisateurs = lazy(() => import('./pages/admin/Utilisateurs')); // CU30
const Referentiels = lazy(() => import('./pages/admin/Referentiels')); // CU31
const Politique = lazy(() => import('./pages/admin/Politique')); // CU31
const IndicateursAdmin = lazy(() => import('./pages/admin/Indicateurs')); // CU32

function Home() {
  const {role, isReady} = useAuth();
  if (!isReady) return <Loading />;
  return <Navigate to={role ? HOME[role as Role] : '/offres'} replace />;
}

function Shell() {
  return (
    <RequireRole>
      <NotificationsProvider>
        <AppLayout />
      </NotificationsProvider>
    </RequireRole>
  );
}

const only = (role: Role) => (el: ReactNode) => <RequireRole roles={[role]}>{el}</RequireRole>;
const etudiant = only('etudiant');
const representant = only('representant');
const admin = only('administrateur');

export default function App() {
  return (
    <BrowserRouter>
      <LinkProvider component={RouterLink}>
        <AuthProvider>
          <Suspense fallback={<Loading />}>
            <Routes>
              <Route element={<PublicLayout />}>
                <Route path="/offres" element={<Offres />} />
                <Route path="/offres/:id" element={<OffrePublique />} />
                <Route path="/organismes" element={<Organismes />} />
                <Route path="/organismes/:id" element={<OrganismePublic />} />
                <Route path="/connexion" element={<Connexion />} />
                <Route path="/inscription" element={<Inscription />} />
                <Route path="/verifier-email" element={<VerifierEmail />} />
                <Route path="/mot-de-passe-oublie" element={<MotDePasseOublie />} />
                <Route path="/reinitialiser-mot-de-passe" element={<Reinitialiser />} />
              </Route>
              <Route element={<Shell />}>
                <Route path="/notifications" element={<Notifications />} />
                <Route path="/signalements" element={<Signalements />} />
                <Route path="/compte" element={<Compte />} />
                <Route path="/etudiant/recommandations" element={etudiant(<Recommandations />)} />
                <Route path="/etudiant/offres" element={etudiant(<OffresEtudiant />)} />
                <Route path="/etudiant/offres/:id" element={etudiant(<OffreEtudiant />)} />
                <Route path="/etudiant/favoris" element={etudiant(<Favoris />)} />
                <Route path="/etudiant/candidatures" element={etudiant(<Candidatures />)} />
                <Route path="/etudiant/candidatures/:id" element={etudiant(<CandidatureEtudiant />)} />
                <Route path="/etudiant/entretiens" element={etudiant(<EntretiensEtudiant />)} />
                <Route path="/etudiant/propositions" element={etudiant(<Propositions />)} />
                <Route path="/etudiant/cv" element={etudiant(<MesCV />)} />
                <Route path="/etudiant/profil" element={etudiant(<Profil />)} />
                <Route path="/etudiant/recherche" element={etudiant(<Recherche />)} />
                <Route path="/organisme/offres" element={representant(<MesOffres />)} />
                <Route path="/organisme/offres/:id/candidatures" element={representant(<OffreCandidatures />)} />
                <Route path="/organisme/offres/:id/recommandes" element={representant(<CandidatsRecommandes />)} />
                <Route path="/organisme/candidatures/:id" element={representant(<CandidatureOrganisme />)} />
                <Route path="/organisme/profils" element={representant(<Profils />)} />
                <Route path="/organisme/entretiens" element={representant(<EntretiensOrganisme />)} />
                <Route path="/organisme/profil" element={representant(<Organisme />)} />
                <Route path="/organisme/membres" element={representant(<Membres />)} />
                <Route path="/organisme/indicateurs" element={representant(<IndicateursOrganisme />)} />
                <Route path="/admin/organismes" element={admin(<AdminOrganismes />)} />
                <Route path="/admin/signalements" element={admin(<AdminSignalements />)} />
                <Route path="/admin/utilisateurs" element={admin(<AdminUtilisateurs />)} />
                <Route path="/admin/referentiels" element={admin(<Referentiels />)} />
                <Route path="/admin/politique" element={admin(<Politique />)} />
                <Route path="/admin/indicateurs" element={admin(<IndicateursAdmin />)} />
              </Route>
              <Route path="*" element={<Home />} />
            </Routes>
          </Suspense>
        </AuthProvider>
      </LinkProvider>
    </BrowserRouter>
  );
}
