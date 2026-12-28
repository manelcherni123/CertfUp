import { ChangeDetectionStrategy, Component, computed, inject, input, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatExpansionModule } from '@angular/material/expansion';
import { MatTabsModule } from '@angular/material/tabs';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';

import { CertificationDetail } from '../core/models/models';
import { CatalogService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { DialogService } from '../core/services/dialog.service';
import { apiError } from '../core/utils/format';
import { DiscussionComponent } from '../discussions/discussion.component';
import { StartCertificationDialogComponent } from '../learning-path/start-certification-dialog.component';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FavoriteButtonComponent } from '../shared/components/favorite-button.component';
import { AmountPipe, FrDatePipe, MinutesPipe, NrPipe, YesNoPipe } from '../shared/pipes/format.pipes';

const PROVENANCE: Record<string, { label: string; tone: string }> = {
  officiel: { label: 'Source officielle', tone: 'success' },
  admin: { label: "Ajouté par l'administration", tone: 'violet' },
  estimation: { label: 'Estimation', tone: 'warning' },
};

@Component({
  selector: 'app-certification-detail',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, MatTabsModule, MatExpansionModule, MatTooltipModule, CertVisualComponent, FavoriteButtonComponent,
    EmptyStateComponent, DiscussionComponent, NrPipe, MinutesPipe, AmountPipe, YesNoPipe, FrDatePipe],
  templateUrl: './certification-detail.component.html',
  styleUrl: './certification-detail.component.scss',
})
export class CertificationDetailComponent {
  private catalog = inject(CatalogService);
  private dialog = inject(DialogService);
  readonly auth = inject(AuthService);
  readonly id = input.required<string>();

  readonly cert = signal<CertificationDetail | null>(null);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly tabIndex = signal(0);

  readonly totalPoints = computed(() => (this.cert()?.programme ?? []).reduce((s, m) => s + m.chapitres.length, 0));
  readonly prov = (field: string) => PROVENANCE[this.cert()?.provenance?.[field] ?? ''] ?? null;

  ngOnInit(): void { this.load(); }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.catalog.detail(Number(this.id())).subscribe({
      next: (c) => { this.cert.set(c); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  start(): void {
    const c = this.cert();
    if (!c) return;
    this.dialog.open(StartCertificationDialogComponent, { certificationId: c.id }, { width: '720px' })
      .afterClosed().subscribe(() => this.load());
  }

  /** « Discussion » est le dernier onglet : le bouton évite de faire défiler la barre. */
  openDiscussion(panel: HTMLElement): void {
    this.tabIndex.set(6);
    panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  host(url: string | null): string {
    if (!url) return '';
    try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return url; }
  }
}