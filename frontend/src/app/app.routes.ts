import { Routes } from '@angular/router';

import { authGuard, adminGuard } from './guards/auth.guard';

export const routes: Routes = [
  {
    path: 'login',
    loadComponent: () => import('./pages/login/login.component').then((m) => m.LoginComponent),
  },
  {
    path: 'register',
    loadComponent: () =>
      import('./pages/register/register.component').then((m) => m.RegisterComponent),
  },
  {
    path: 'catalog',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/catalog/catalog.component').then((m) => m.CatalogComponent),
  },
  {
    path: 'certifications/:id',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/certification-detail/certification-detail.component').then(
        (m) => m.CertificationDetailComponent
      ),
  },
  {
    path: 'parcours',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/parcours/parcours.component').then((m) => m.ParcoursComponent),
  },
  {
    path: 'profile',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/profile/profile.component').then((m) => m.ProfileComponent),
  },
  {
    path: 'taches-revision',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/revision-tasks/revision-tasks.component').then(
        (m) => m.RevisionTasksComponent
      ),
  },
  {
    path: 'examens-blancs/:id/resultat/:attemptId',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/mock-exam-result/mock-exam-result.component').then(
        (m) => m.MockExamResultComponent
      ),
  },
  {
    path: 'examens-blancs/:id',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/mock-exam-take/mock-exam-take.component').then(
        (m) => m.MockExamTakeComponent
      ),
  },
  {
    path: 'examens-blancs',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/mock-exams/mock-exams.component').then((m) => m.MockExamsComponent),
  },
  {
    path: 'demandes-examen/nouvelle',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/exam-request-form/exam-request-form.component').then(
        (m) => m.ExamRequestFormComponent
      ),
  },
  {
    path: 'demandes-examen',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./pages/exam-requests/exam-requests.component').then(
        (m) => m.ExamRequestsComponent
      ),
  },
  {
    path: 'admin/certifications',
    canActivate: [adminGuard],
    loadComponent: () =>
      import('./pages/admin/certifications-admin/certifications-admin.component').then(
        (m) => m.CertificationsAdminComponent
      ),
  },
  {
    path: 'admin/examens-blancs',
    canActivate: [adminGuard],
    loadComponent: () =>
      import('./pages/admin/exams-admin/exams-admin.component').then((m) => m.ExamsAdminComponent),
  },
  {
    path: 'admin/demandes-examen',
    canActivate: [adminGuard],
    loadComponent: () =>
      import('./pages/admin/exam-requests-admin/exam-requests-admin.component').then(
        (m) => m.ExamRequestsAdminComponent
      ),
  },
  { path: '', redirectTo: 'catalog', pathMatch: 'full' },
  { path: '**', redirectTo: 'catalog' },
];