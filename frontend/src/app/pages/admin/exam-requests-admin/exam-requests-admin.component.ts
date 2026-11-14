import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { ExamRequestService } from '../../../services/exam-request.service';
import { AdminExamRequest, StatutDemande, firstErrorMessage } from '../../../interfaces';

const FILTERS: { code: '' | StatutDemande; label: string }[] = [
  { code: '', label: 'Toutes' },
  { code: 'en_attente', label: 'En attente' },
  { code: 'acceptee', label: 'Acceptées' },
  { code: 'refusee', label: 'Refusées' },
];

@Component({
  selector: 'app-exam-requests-admin',
  imports: [FormsModule],
  styleUrl: './exam-requests-admin.component.scss',
  templateUrl: './exam-requests-admin.component.html',
})
export class ExamRequestsAdminComponent implements OnInit {
  readonly filters = FILTERS;
  readonly requests = signal<AdminExamRequest[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly message = signal('');
  readonly statutFilter = signal<'' | StatutDemande>('');
  readonly motifs = signal<Record<number, string>>({});
  readonly savingIds = signal<number[]>([]);

  constructor(private readonly examRequests: ExamRequestService) {}

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.examRequests
      .adminList(this.statutFilter() || undefined)
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (requests) => this.requests.set(requests),
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, 'Impossible de charger les demandes.')),
      });
  }

  onFilterChange(value: '' | StatutDemande): void {
    this.statutFilter.set(value);
    this.load();
  }

  motifFor(id: number): string {
    return this.motifs()[id] ?? '';
  }

  setMotif(id: number, value: string): void {
    this.motifs.update((map) => ({ ...map, [id]: value }));
  }

  isSaving(id: number): boolean {
    return this.savingIds().includes(id);
  }

  decide(request: AdminExamRequest, statut: StatutDemande): void {
    if (this.isSaving(request.id)) return;
    this.savingIds.update((ids) => [...ids, request.id]);
    this.message.set('');
    this.examRequests
      .adminUpdate(request.id, { statut, motif_decision: this.motifFor(request.id) })
      .pipe(finalize(() => this.savingIds.update((ids) => ids.filter((i) => i !== request.id))))
      .subscribe({
        next: (updated) => {
          this.requests.update((list) =>
            list.map((r) => (r.id === updated.id ? updated : r))
          );
          this.message.set(
            statut === 'acceptee' ? 'Demande acceptée.' : 'Demande refusée.'
          );
        },
        error: (err: HttpErrorResponse) =>
          this.message.set(firstErrorMessage(err, 'Mise à jour impossible.')),
      });
  }

  statusBadge(statut: StatutDemande): string {
    if (statut === 'acceptee') return 'badge-success';
    if (statut === 'refusee') return 'badge-danger';
    return 'badge-warning';
  }

  formatDate(value: string): string {
    return new Date(value).toLocaleDateString('fr-FR', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    });
  }
}
