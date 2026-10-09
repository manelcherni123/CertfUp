import { Component, OnDestroy, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink, Router } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { Subject, debounceTime } from 'rxjs';

import { CatalogService } from '../../services/catalog.service';
import { JourneyService } from '../../services/journey.service';
import { AuthService } from '../../services/auth.service';
import { DOMAINES, NIVEAUX } from '../../constants';
import { CertificationSummary, firstErrorMessage, formatHeures, formatPrice } from '../../interfaces';

@Component({
  selector: 'app-catalog',
  imports: [FormsModule, RouterLink],
  styleUrl: './catalog.component.scss',
  templateUrl: './catalog.component.html',
})
export class CatalogComponent implements OnInit, OnDestroy {
  readonly domaines = DOMAINES;
  readonly niveaux = NIVEAUX;
  readonly formatPrice = formatPrice;
  readonly formatHeures = formatHeures;

  certifications: CertificationSummary[] = [];
  loading = true;
  loadingMore = false;
  error = '';
  message = '';

  search = '';
  domaine = '';
  niveau = '';

  protected nextUrl: string | null = null;
  private search$ = new Subject<string>();

  constructor(
    protected readonly catalog: CatalogService,
    private readonly journey: JourneyService,
    protected readonly auth: AuthService,
    private readonly router: Router
  ) {}

  ngOnInit(): void {
    this.search$.pipe(debounceTime(350)).subscribe(() => {
      this.load(true);
    });
    this.load(true);
  }

  ngOnDestroy(): void {
    this.search$.complete();
  }

  onSearchChange(value: string): void {
    this.search$.next(value);
  }

  onFilterChange(): void {
    this.load(true);
  }

  load(reset: boolean): void {
    this.loading = reset;
    this.loadingMore = !reset;
    this.error = '';
    this.catalog
      .list({
        search: this.search || undefined,
        domaine: this.domaine || undefined,
        niveau: this.niveau || undefined,
      })
      .subscribe({
        next: (page) => {
          if (reset) this.certifications = page.results;
          this.nextUrl = page.next;
          this.loading = false;
          this.loadingMore = false;
        },
        error: (err: HttpErrorResponse) => {
          this.loading = false;
          this.loadingMore = false;
          this.error = firstErrorMessage(err, 'Impossible de charger le catalogue.');
        },
      });
  }

  loadMore(): void {
    if (!this.nextUrl || this.loadingMore) return;
    this.loadingMore = true;
    this.catalog.list({}, this.nextUrl).subscribe({
      next: (page) => {
        this.certifications = [...this.certifications, ...page.results];
        this.nextUrl = page.next;
        this.loadingMore = false;
      },
      error: () => {
        this.loadingMore = false;
      },
    });
  }

  addToParcours(cert: CertificationSummary): void {
    if (!this.auth.isAuthenticated()) {
      this.router.navigate(['/login']);
      return;
    }
    this.message = '';
    this.journey.add(cert.id).subscribe({
      next: () => {
        cert.dans_mon_parcours = true;
        this.message = `« ${cert.nom} » a été ajoutée à votre parcours.`;
      },
      error: (err: HttpErrorResponse) => {
        this.message = firstErrorMessage(err, "Impossible d'ajouter cette certification.");
      },
    });
  }
}