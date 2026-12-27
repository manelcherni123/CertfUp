import { Routes } from '@angular/router';

import { adminGuard, authGuard, guestGuard, homeRedirectGuard, studentGuard } from './core/guards/auth.guards';
import { ShellComponent } from './layout/shell.component';

const catalogue = { label: 'Catalogue', link: '/certifications' };
const adminCerts = { label: 'Certifications', link: '/admin/certifications' };
const adminExams = { label: 'Examens blancs', link: '/admin/examens-blancs' };
const exams = { label: 'Mes examens blancs', link: '/examens' };

export const routes: Routes = [
  { path: 'connexion', canActivate: [guestGuard], title: 'Connexion — Certi-Up',
    loadComponent: () => import('./authentication/login.component').then((m) => m.LoginComponent) },
  { path: 'inscription', canActivate: [guestGuard], title: 'Inscription — Certi-Up',
    loadComponent: () => import('./authentication/register.component').then((m) => m.RegisterComponent) },
  {
    path: '',
    component: ShellComponent,
    canActivate: [authGuard],
    children: [
      { path: 'tableau-de-bord', canActivate: [studentGuard], title: 'Tableau de bord — Certi-Up', data: { title: 'Tableau de bord' },
        loadComponent: () => import('./dashboard/dashboard.component').then((m) => m.DashboardComponent) },
      { path: 'notifications', title: 'Notifications — Certi-Up', data: { title: 'Notifications' },
        loadComponent: () => import('./notifications/notifications.component').then((m) => m.NotificationsComponent) },
      { path: 'accueil', canActivate: [studentGuard], title: 'Accueil — Certi-Up', data: { title: 'Accueil' },
        loadComponent: () => import('./student/home.component').then((m) => m.HomeComponent) },
      { path: 'profil', title: 'Mon profil — Certi-Up', data: { title: 'Mon profil' },
        loadComponent: () => import('./profile/profile.component').then((m) => m.ProfileComponent) },
      { path: 'certifications', title: 'Catalogue — Certi-Up', data: { title: 'Catalogue' },
        loadComponent: () => import('./certifications/catalog.component').then((m) => m.CatalogComponent) },
      { path: 'certifications/:id', title: 'Fiche certification — Certi-Up', data: { parent: catalogue, title: 'Fiche certification' },
        loadComponent: () => import('./certifications/certification-detail.component').then((m) => m.CertificationDetailComponent) },
      { path: 'favoris', canActivate: [studentGuard], title: 'Mes favoris — Certi-Up', data: { title: 'Mes favoris' },
        loadComponent: () => import('./favorites/favorites.component').then((m) => m.FavoritesComponent) },
      { path: 'recommandations', canActivate: [studentGuard], title: 'Mes recommandations — Certi-Up', data: { title: 'Mes recommandations' },
        loadComponent: () => import('./recommendations/recommendations.component').then((m) => m.RecommendationsComponent) },
      { path: 'parcours', canActivate: [studentGuard], title: 'Mon parcours — Certi-Up', data: { title: 'Mon parcours' },
        loadComponent: () => import('./learning-path/learning-path.component').then((m) => m.LearningPathComponent) },
      { path: 'planning', canActivate: [studentGuard], title: 'Mon planning — Certi-Up', data: { title: 'Mon planning' },
        loadComponent: () => import('./revision/planning.component').then((m) => m.PlanningComponent) },
      { path: 'planning/:parcoursId', canActivate: [studentGuard], title: 'Mon planning — Certi-Up', data: { title: 'Mon planning' },
        loadComponent: () => import('./revision/planning.component').then((m) => m.PlanningComponent) },
      { path: 'examens', canActivate: [studentGuard], title: 'Mes examens blancs — Certi-Up', data: { title: 'Mes examens blancs' },
        loadComponent: () => import('./mock-exams/exams.component').then((m) => m.ExamsComponent) },
      { path: 'examens/tentatives/:id', canActivate: [studentGuard], title: 'Examen blanc — Certi-Up', data: { parent: exams, title: 'Examen blanc' },
        loadComponent: () => import('./mock-exams/exam-attempt.component').then((m) => m.ExamAttemptComponent) },
      { path: 'demandes', canActivate: [studentGuard], title: "Mes demandes d'examen — Certi-Up", data: { title: "Mes demandes d'examen" },
        loadComponent: () => import('./exam-requests/requests.component').then((m) => m.RequestsComponent) },
      { path: 'resultats', canActivate: [studentGuard], title: 'Mes résultats d’examen — Certi-Up', data: { title: 'Mes résultats' },
        loadComponent: () => import('./results/results.component').then((m) => m.ResultsComponent) },
      { path: 'admin', canActivate: [adminGuard], title: 'Administration — Certi-Up', data: { title: 'Accueil administration' },
        loadComponent: () => import('./admin/admin-home.component').then((m) => m.AdminHomeComponent) },
      { path: 'admin/certifications', canActivate: [adminGuard], title: 'Gestion des certifications — Certi-Up', data: { title: 'Certifications' },
        loadComponent: () => import('./admin/certifications-admin.component').then((m) => m.CertificationsAdminComponent) },
      { path: 'admin/certifications/:id/programme', canActivate: [adminGuard], title: 'Programme — Certi-Up', data: { parent: adminCerts, title: 'Programme de formation' },
        loadComponent: () => import('./admin/programme-editor.component').then((m) => m.ProgrammeEditorComponent) },
      { path: 'admin/examens-blancs', canActivate: [adminGuard], title: 'Gestion des examens blancs — Certi-Up', data: { title: 'Examens blancs' },
        loadComponent: () => import('./admin/exams-admin.component').then((m) => m.ExamsAdminComponent) },
      { path: 'admin/demandes', canActivate: [adminGuard], title: "Demandes d'examen — Certi-Up", data: { title: "Demandes d'examen" },
        loadComponent: () => import('./admin/requests-admin.component').then((m) => m.RequestsAdminComponent) },
      { path: 'admin/resultats', canActivate: [adminGuard], title: 'Résultats déclarés — Certi-Up', data: { title: 'Résultats déclarés' },
        loadComponent: () => import('./admin/results-admin.component').then((m) => m.ResultsAdminComponent) },
      { path: 'admin/examens-blancs/nouveau', canActivate: [adminGuard], title: 'Nouvel examen blanc — Certi-Up', data: { parent: adminExams, title: 'Nouvel examen blanc' },
        loadComponent: () => import('./admin/exam-editor.component').then((m) => m.ExamEditorComponent) },
      { path: 'admin/examens-blancs/:id', canActivate: [adminGuard], title: 'Modifier un examen blanc — Certi-Up', data: { parent: adminExams, title: "Modifier l'examen blanc" },
        loadComponent: () => import('./admin/exam-editor.component').then((m) => m.ExamEditorComponent) },
      { path: '', pathMatch: 'full', canActivate: [homeRedirectGuard], children: [] },
    ],
  },
  { path: '**', canActivate: [homeRedirectGuard], children: [] },
];
