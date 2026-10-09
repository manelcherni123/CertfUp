import { Component, OnInit } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';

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
  cert: CertificationDetail | null = null;
  loading = true;
  error = '';
  message = '';
  adding = false;

  readonly formatPrice = formatPrice;
  readonly formatHeures = formatHeures;

  constructor(
    private readonly route: ActivatedRoute,
    private readonly router: Router,
    private readonly catalog: CatalogService,
    private readonly journey: JourneyService,
    protected readonly auth: AuthService
  ) {}

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.catalog.detail(id).subscribe({
      next: (data) => {
        this.cert = data;
        this.loading = false;
      },
      error: (err: HttpErrorResponse) => {
        this.loading = false;
        this.error = firstErrorMessage(err, 'Certification introuvable.');
      },
    });
  }

  addToParcours(): void {
    if (!this.cert || this.adding) return;
    this.adding = true;
    this.message = '';
    this.journey.add(this.cert.id).subscribe({
      next: () => {
        this.adding = false;
        if (this.cert) this.cert.dans_mon_parcours = true;
        this.message = 'La certification a été ajoutée à votre parcours.';
      },
      error: (err: HttpErrorResponse) => {
        this.adding = false;
        this.message = firstErrorMessage(err, "Impossible d'ajouter la certification.");
      },
    });
  }
}