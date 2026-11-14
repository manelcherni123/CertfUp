import { Component, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { ExamRequestService } from '../../services/exam-request.service';
import { ExamRequestItem, StatutDemande, firstErrorMessage } from '../../interfaces';

@Component({
  selector: 'app-exam-requests',
  imports: [RouterLink],
  styleUrl: './exam-requests.component.scss',
  templateUrl: './exam-requests.component.html',
})
export class ExamRequestsComponent implements OnInit {
  readonly requests = signal<ExamRequestItem[]>([]);
  readonly selected = signal<ExamRequestItem | null>(null);
  readonly loading = signal(true);
  readonly error = signal('');

  constructor(private readonly examRequests: ExamRequestService) {}

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.examRequests
      .list()
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (requests) => this.requests.set(requests),
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, 'Impossible de charger vos demandes.')),
      });
  }

  statusBadge(statut: StatutDemande): string {
    if (statut === 'acceptee') return 'badge-success';
    if (statut === 'refusee') return 'badge-danger';
    return 'badge-warning';
  }

  toggleDetails(request: ExamRequestItem): void {
    this.selected.set(this.selected()?.id === request.id ? null : request);
  }

  formatDate(value: string): string {
    return new Date(value).toLocaleDateString('fr-FR', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    });
  }
}
