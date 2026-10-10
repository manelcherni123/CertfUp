import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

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

  readonly certifications = signal<CertificationSummary[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly message = signal('');
  readonly search = signal('');

  readonly editorOpen = signal(false);
  readonly saving = signal(false);
  readonly formError = signal('');
  readonly draft = signal<Draft>(emptyDraft());

  protected readonly nextUrl = signal<string | null>(null);

  constructor(private readonly catalog: CatalogService) {}

  ngOnInit(): void {
    this.load(true);
  }

  load(reset: boolean): void {
    this.loading.set(reset);
    this.error.set('');
    this.catalog
      .list({ search: this.search() || undefined }, reset ? undefined : this.nextUrl() ?? undefined)
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (page) => {
          this.certifications.set(
            reset ? page.results : [...this.certifications(), ...page.results]
          );
          this.nextUrl.set(page.next);
        },
        error: (err: HttpErrorResponse) => {
          this.error.set(firstErrorMessage(err, 'Impossible de charger les certifications.'));
        },
      });
  }

  loadMore(): void {
    if (!this.nextUrl()) return;
    this.load(false);
  }

  openCreate(): void {
    this.draft.set(emptyDraft());
    this.editorOpen.set(true);
    this.formError.set('');
  }

  openEdit(cert: CertificationSummary): void {
    this.draft.set({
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
    });
    this.editorOpen.set(true);
    this.formError.set('');
    this.catalog
      .detail(cert.id)
      .pipe(finalize(() => {}))
      .subscribe({
        next: (detail) => {
          this.draft.update((d) => ({
            ...d,
            description: detail.description || '',
            competences: (detail.competences ?? []).join('\n'),
            prerequis: (detail.prerequis ?? []).join('\n'),
            debouches: (detail.debouches ?? []).join('\n'),
          }));
        },
        error: (err: HttpErrorResponse) => {
          this.formError.set(firstErrorMessage(err, 'Impossible de charger le détail.'));
        },
      });
  }

  closeEditor(): void {
    this.editorOpen.set(false);
  }

  submit(): void {
    const d = this.draft();
    if (!d.description.trim()) {
      this.formError.set('La description est obligatoire.');
      return;
    }
    const lines = (value: string): string[] =>
      value
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean);
    const competences = lines(d.competences);
    if (!competences.length) {
      this.formError.set('Ajoutez au moins une compétence.');
      return;
    }
    if (!Number.isFinite(Number(d.prix)) || Number(d.prix) < 0) {
      this.formError.set('Le prix doit être un nombre positif.');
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

    this.saving.set(true);
    this.formError.set('');
    const request = d.id
      ? this.catalog.update(d.id, payload)
      : this.catalog.create(payload);
    request
      .pipe(finalize(() => this.saving.set(false)))
      .subscribe({
        next: () => {
          this.editorOpen.set(false);
          this.message.set(
            d.id
              ? 'Certification mise à jour avec succès.'
              : 'Certification créée avec succès.'
          );
          this.load(true);
        },
        error: (err: HttpErrorResponse) => {
          this.formError.set(firstErrorMessage(err, 'Enregistrement impossible.'));
        },
      });
  }

  toggleActivation(cert: CertificationSummary): void {
    const request = cert.est_active
      ? this.catalog.desactiver(cert.id)
      : this.catalog.activer(cert.id);
    request
      .pipe(finalize(() => {}))
      .subscribe({
        next: (updated) => {
          this.certifications.update((list) =>
            list.map((c) => (c.id === cert.id ? { ...c, est_active: updated.est_active } : c))
          );
          this.message.set(
            updated.est_active
              ? `« ${cert.nom} » est de nouveau active.`
              : `« ${cert.nom} » a été désactivée.`
          );
        },
        error: (err: HttpErrorResponse) => {
          this.message.set(firstErrorMessage(err, 'Action impossible.'));
        },
      });
  }
}