/** Demo accounts of the seed (backend/app/seed.py), for the quick login and the role switcher (demo builds only). */
import type {Role} from '../auth/AuthContext';

export interface DemoAccount {
  role: Role;
  name: string;
  detail: string;
  email: string;
  password: string;
}

export const DEMO_ACCOUNTS: DemoAccount[] = [
  {role: 'administrateur', name: 'Administrateur', detail: 'Plateforme', email: 'admin@pfe-connect.example.com', password: 'Admin123!'},
  {role: 'representant', name: 'Leila Haddad', detail: 'Atlas AI Labs', email: 'rh@atlas-ai.example.com', password: 'Organisme123!'},
  {role: 'representant', name: 'Mehdi Gharbi', detail: 'Carthage Data', email: 'rh@carthage-data.example.com', password: 'Organisme123!'},
  {role: 'representant', name: 'Amira Ben Ali', detail: 'Medina Tech', email: 'rh@medina-tech.example.com', password: 'Organisme123!'},
  {role: 'etudiant', name: 'Sami Ben Salah', detail: 'ENSIT', email: 'sami.bensalah@example.com', password: 'Etudiant123!'},
  {role: 'etudiant', name: 'Yasmine Trabelsi', detail: 'ENIS', email: 'yasmine.trabelsi@example.com', password: 'Etudiant123!'},
  {role: 'etudiant', name: 'Karim Mansour', detail: 'ISET Radès', email: 'karim.mansour@example.com', password: 'Etudiant123!'},
];
