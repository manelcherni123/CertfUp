import { Component, OnInit, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { finalize } from 'rxjs';

import { CatalogService } from '../../services/catalog.service';
import { JourneyService } from '../../services/journey.service';
import { AuthService } from '../../services/auth.service';
import {
  CertificationDetail,
  firstErrorMessage,
  formatHeures,
  formatPrice,
} from '../../interfaces';

@Component({
  selector: 'app-certification-detail',
  imports: [RouterLink],
  styleUrl: './certification-detail.component.scss',
  templateUrl: './certification-detail.component.html',
})
export class CertificationDetailComponent implements OnInit {
  cert = signal<CertificationDetail | null>(null);
  loading = signal(true);
  error = signal('');
  message = signal('');
  adding = signal(false);

  readonly formatPrice = formatPrice;
  readonly formatHeures = formatHeures;

  constructor(
    private readonly route: ActivatedRoute,
    private readonly catalog: CatalogService,
    private readonly journey: JourneyService,
    protected readonly auth: AuthService
  ) {}

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.catalog
      .detail(id)
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (data) => this.cert.set(data),
        error: (err: HttpErrorResponse) =>
          this.error.set(firstErrorMessage(err, 'Certification introuvable.')),
      });
  }

  addToParcours(): void {
    const current = this.cert();
    if (!current || this.adding()) return;
    this.adding.set(true);
    this.message.set('');
    this.journey
      .add(current.id)
      .pipe(finalize(() => this.adding.set(false)))
      .subscribe({
        next: () => {
          this.cert.set({ ...current, dans_mon_parcours: true });
          this.message.set('La certification a été ajoutée à votre parcours.');
        },
        error: (err: HttpErrorResponse) =>
          this.message.set(firstErrorMessage(err, "Impossible d'ajouter la certification.")),
      });
  }
}