import { StatutParcours } from './interfaces';

export interface Choice {
  code: string;
  label: string;
}

export const DOMAINES: Choice[] = [
  { code: 'cloud', label: 'Cloud' },
  { code: 'ia_data', label: 'IA et Data' },
  { code: 'securite', label: 'Cybersécurité' },
  { code: 'reseaux', label: 'Réseaux et télécoms' },
  { code: 'developpement', label: 'Développement logiciel' },
  { code: 'devops', label: 'DevOps et automatisation' },
  { code: 'bases_de_donnees', label: 'Bases de données' },
  { code: 'gestion_projet', label: 'Gestion de projet' },
  { code: 'administration_systeme', label: 'Administration système' },
];

export const NIVEAUX: Choice[] = [
  { code: 'debutant', label: 'Débutant' },
  { code: 'intermediaire', label: 'Intermédiaire' },
  { code: 'avance', label: 'Avancé' },
];

export const NIVEAUX_ETUDE: Choice[] = [
  { code: 'cp1', label: 'Cycle préparatoire 1' },
  { code: 'cp2', label: 'Cycle préparatoire 2' },
  { code: 'ing1', label: 'Ingénieur 1' },
  { code: 'ing2', label: 'Ingénieur 2' },
  { code: 'ing3', label: 'Ingénieur 3' },
  { code: 'autre', label: 'Autre' },
];

export const FILIERES: Choice[] = [
  { code: 'cycle_prepa', label: 'Cycle préparatoire' },
  { code: 'genie_logiciel', label: "Génie logiciel et systèmes d'information" },
  { code: 'data_science', label: 'Data Science et ingénierie' },
  {
    code: 'mobile_embarque',
    label: 'Développement mobile et systèmes embarqués',
  },
  { code: 'telecom', label: 'Télécommunications (Radio et réseaux cœur)' },
  { code: 'autre', label: 'Autre' },
];

export const STATUTS_PARCOURS: { code: StatutParcours; label: string }[] = [
  { code: 'en_cours', label: 'En cours' },
  { code: 'obtenue', label: 'Obtenue' },
  { code: 'abandonnee', label: 'Abandonnée' },
];