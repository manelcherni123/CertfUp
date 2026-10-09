import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';

import { CatalogService } from '../../../services/catalog.service';
import { DOMAINES, NIVEAUX } from '../../../constants';
import {
  CertificationPayload,
  CertificationSummary,
  firstErrorMessage,
  formatHeures,
  formatPrice,
} from '../../../interfaces';

interface Draft {
  id: number | null;
  code: string;
  nom: string;
  fournisseur: string;
  domaine: string;
  niveau: string;
  description: string;
  competences: string;
  prerequis: string;
  debouches: string;
  duree_preparation_heures: number;
  duree_examen_minutes: number | null;
  prix: string;
  devise: string;
  incluse_bourse: boolean;
  est_active: boolean;
}

function emptyDraft(): Draft {
  return {
    id: null,
    code: '',
    nom: '',
    fournisseur: '',
    domaine: '',
    niveau: '',
    description: '',
    competences: '',
    prerequis: '',
    debouches: '',
    duree_preparation_heures: 40,
    duree_examen_minutes: 90,
    prix: '0',
    devise: 'TND',
    incluse_bourse: false,
    est_active: true,
  };
}

@Component({
  selector: 'app-certifications-admin',
  imports: [FormsModule],
  styleUrl: './certifications-admin.component.scss',
  templateUrl: './certifications-admin.component.html',
})
export class CertificationsAdminComponent implements OnInit {
  readonly domaines = DOMAINES;
  readonly niveaux = NIVEAUX;
  readonly formatPrice = formatPrice;
  readonly formatHeures = formatHeures;

  certifications: CertificationSummary[] = [];
  loading = true;
  error = '';
  message = '';
  search = '';

  editorOpen = false;
  saving = false;
  formError = '';
  draft: Draft = emptyDraft();

  protected nextUrl: string | null = null;

  constructor(private readonly catalog: CatalogService) {}

  ngOnInit(): void {
    this.load(true);
  }

  load(reset: boolean): void {
    this.loading = reset;
    this.catalog
      .list({ search: this.search || undefined }, reset ? undefined : this.nextUrl ?? undefined)
      .subscribe({
        next: (page) => {
          this.certifications = reset ? page.results : [...this.certifications, ...page.results];
          this.nextUrl = page.next;
          this.loading = false;
        },
        error: (err: HttpErrorResponse) => {
          this.loading = false;
          this.error = firstErrorMessage(err, 'Impossible de charger les certifications.');
        },
      });
  }

  loadMore(): void {
    if (!this.nextUrl) return;
    this.load(false);
  }

  openCreate(): void {
    this.draft = emptyDraft();
    this.editorOpen = true;
    this.formError = '';
  }

  openEdit(cert: CertificationSummary): void {
    this.draft = {
      id: cert.id,
      code: cert.code,
      nom: cert.nom,
      fournisseur: cert.fournisseur,
      domaine: cert.domaine,
      niveau: cert.niveau,
      description: '',
      competences: '',
      prerequis: '',
      debouches: '',
      duree_preparation_heures: cert.duree_preparation_heures,
      duree_examen_minutes: cert.duree_examen_minutes,
      prix: cert.prix,
      devise: 'TND',
      incluse_bourse: cert.incluse_bourse,
      est_active: cert.est_active,
    };
    this.editorOpen = true;
    this.formError = '';
    this.catalog.detail(cert.id).subscribe({
      next: (detail) => {
        this.draft.description = detail.description || '';
        this.draft.competences = (detail.competences ?? []).join('\n');
        this.draft.prerequis = (detail.prerequis ?? []).join('\n');
        this.draft.debouches = (detail.debouches ?? []).join('\n');
      },
    });
  }

  closeEditor(): void {
    this.editorOpen = false;
  }

  submit(): void {
    const d = this.draft;
    if (!d.description.trim()) {
      this.formError = 'La description est obligatoire.';
      return;
    }
    const lines = (value: string): string[] =>
      value
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean);
    const competences = lines(d.competences);
    if (!competences.length) {
      this.formError = 'Ajoutez au moins une compétence.';
      return;
    }
    if (!Number.isFinite(Number(d.prix)) || Number(d.prix) < 0) {
      this.formError = 'Le prix doit être un nombre positif.';
      return;
    }

    const payload: CertificationPayload = {
      code: d.code.trim(),
      nom: d.nom.trim(),
      fournisseur: d.fournisseur.trim(),
      domaine: d.domaine,
      niveau: d.niveau,
      description: d.description.trim(),
      competences,
      prerequis: lines(d.prerequis),
      debouches: lines(d.debouches),
      duree_preparation_heures: d.duree_preparation_heures,
      duree_examen_minutes: d.duree_examen_minutes,
      prix: Number(d.prix).toFixed(2),
      devise: d.devise,
      incluse_bourse: d.incluse_bourse,
      est_active: d.est_active,
    };

    this.saving = true;
    this.formError = '';
    const request = d.id
      ? this.catalog.update(d.id, payload)
      : this.catalog.create(payload);
    request.subscribe({
      next: () => {
        this.saving = false;
        this.editorOpen = false;
        this.message = d.id
          ? 'Certification mise à jour avec succès.'
          : 'Certification créée avec succès.';
        this.load(true);
      },
      error: (err: HttpErrorResponse) => {
        this.saving = false;
        this.formError = firstErrorMessage(err, 'Enregistrement impossible.');
      },
    });
  }

  toggleActivation(cert: CertificationSummary): void {
    const request = cert.est_active
      ? this.catalog.desactiver(cert.id)
      : this.catalog.activer(cert.id);
    request.subscribe({
      next: (updated) => {
        cert.est_active = updated.est_active;
        this.message = updated.est_active
          ? `« ${cert.nom} » est de nouveau active.`
          : `« ${cert.nom} » a été désactivée.`;
      },
      error: (err: HttpErrorResponse) => {
        this.message = firstErrorMessage(err, 'Action impossible.');
      },
    });
  }
}