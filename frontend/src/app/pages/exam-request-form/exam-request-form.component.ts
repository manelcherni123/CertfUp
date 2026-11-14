import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { CatalogService } from '../../services/catalog.service';
import { ExamRequestService } from '../../services/exam-request.service';
import {
  CertificationSummary,
  firstErrorMessage,
  formatPrice,
} from '../../interfaces';

@Component({
  selector: 'app-exam-request-form',
  imports: [FormsModule, RouterLink],
  styleUrl: './exam-request-form.component.scss',
  templateUrl: './exam-request-form.component.html',
})
export class ExamRequestFormComponent implements OnInit {
  readonly certifications = signal<CertificationSummary[]>([]);
  readonly certificationId = signal<number | null>(null);
  readonly message = signal('');

  readonly loading = signal(true);
  readonly submitting = signal(false);
  readonly error = signal('');
  readonly success = signal('');

  readonly selected = computed(
    () => this.certifications().find((c) => c.id === this.certificationId()) ?? null
  );

  readonly formatPrice = formatPrice;

  constructor(
    private readonly catalog: CatalogService,
    private readonly examRequests: ExamRequestService,
    private readonly router: Router
  ) {}

  ngOnInit(): void {
    this.catalog
      .listAllActive()
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (page) => this.certifications.set(page.results),
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, 'Impossible de charger les certifications.')),
      });
  }

  submit(): void {
    if (this.submitting()) return;
    const certificationId = this.certificationId();
    if (!certificationId) {
      this.error.set('Veuillez sélectionner une certification.');
      return;
    }

    this.submitting.set(true);
    this.error.set('');
    this.success.set('');
    this.examRequests
      .create({
        certification_id: certificationId,
        message: this.message().trim() || undefined,
      })
      .pipe(finalize(() => this.submitting.set(false)))
      .subscribe({
        next: () => {
          this.success.set('Votre demande a bien été enregistrée.');
          setTimeout(() => this.router.navigate(['/demandes-examen']), 900);
        },
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, "L'envoi de la demande a échoué.")),
      });
  }
}
