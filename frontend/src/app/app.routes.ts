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
  { path: '', redirectTo: 'catalog', pathMatch: 'full' },
  { path: '**', redirectTo: 'catalog' },
];