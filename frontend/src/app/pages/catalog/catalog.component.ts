import { Component, OnDestroy, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink, Router } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { Subject, debounceTime, finalize } from 'rxjs';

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

  readonly certifications = signal<CertificationSummary[]>([]);
  readonly loading = signal(true);
  readonly loadingMore = signal(false);
  readonly error = signal('');
  readonly message = signal('');
  readonly adding = signal(false);

  readonly search = signal('');
  readonly domaine = signal('');
  readonly niveau = signal('');

  protected readonly nextUrl = signal<string | null>(null);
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
    this.search.set(value);
    this.search$.next(value);
  }

  onFilterChange(): void {
    this.load(true);
  }

  setDomaine(code: string): void {
    this.domaine.set(code);
    this.load(true);
  }

  setNiveau(code: string): void {
    this.niveau.set(code);
    this.load(true);
  }

  /** Labels courts pour les pills (ex. « Réseaux et télécoms » → « Réseaux ») */
  shortDomainLabel(label: string): string {
    const map: Record<string, string> = {
      Cloud: 'Cloud',
      'IA et Data': 'IA et Data',
      Cybersécurité: 'Cybersécurité',
      'Réseaux et télécoms': 'Réseaux',
      'Développement logiciel': 'Développement',
      'DevOps et automatisation': 'DevOps',
      'Bases de données': 'Bases de données',
      'Gestion de projet': 'Gestion projet',
      'Administration système': 'Admin système',
    };
    return map[label] ?? label;
  }

  load(reset: boolean): void {
    this.loading.set(reset);
    this.loadingMore.set(!reset);
    this.error.set('');
    this.catalog
      .list({
        search: this.search() || undefined,
        domaine: this.domaine() || undefined,
        niveau: this.niveau() || undefined,
      })
      .pipe(
        finalize(() => {
          this.loading.set(false);
          this.loadingMore.set(false);
        })
      )
      .subscribe({
        next: (page) => {
          if (reset) this.certifications.set(page.results);
          this.nextUrl.set(page.next);
        },
        error: (err: HttpErrorResponse) => {
          this.error.set(firstErrorMessage(err, 'Impossible de charger le catalogue.'));
        },
      });
  }

  loadMore(): void {
    if (!this.nextUrl() || this.loadingMore()) return;
    this.loadingMore.set(true);
    this.catalog
      .list({}, this.nextUrl() as string)
      .pipe(finalize(() => this.loadingMore.set(false)))
      .subscribe({
        next: (page) => {
          this.certifications.set([...this.certifications(), ...page.results]);
          this.nextUrl.set(page.next);
        },
        error: (err: HttpErrorResponse) => {
          this.error.set(firstErrorMessage(err, 'Impossible de charger plus de certifications.'));
        },
      });
  }

  addToParcours(cert: CertificationSummary): void {
    if (!this.auth.isAuthenticated()) {
      this.router.navigate(['/login']);
      return;
    }
    this.message.set('');
    this.adding.set(true);
    this.journey
      .add(cert.id)
      .pipe(finalize(() => this.adding.set(false)))
      .subscribe({
        next: () => {
          this.certifications.update((list) =>
            list.map((c) => (c.id === cert.id ? { ...c, dans_mon_parcours: true } : c))
          );
          this.message.set(`« ${cert.nom} » a été ajoutée à votre parcours.`);
        },
        error: (err: HttpErrorResponse) => {
          this.message.set(firstErrorMessage(err, "Impossible d'ajouter cette certification."));
        },
      });
  }
}