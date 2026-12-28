import { ChangeDetectionStrategy, Component, DestroyRef, ElementRef, Injector, afterNextRender, computed, inject, input, signal, viewChild } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { MatButtonModule } from '@angular/material/button';
import { MatExpansionModule } from '@angular/material/expansion';
import { MatTabsModule } from '@angular/material/tabs';
import { MatTooltipModule } from '@angular/material/tooltip';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { combineLatest, distinctUntilChanged, map } from 'rxjs';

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
  private route = inject(ActivatedRoute);
  private injector = inject(Injector);
  readonly auth = inject(AuthService);
  readonly id = input.required<string>();

  readonly cert = signal<CertificationDetail | null>(null);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly tabIndex = signal(0);
  private readonly tabsPanel = viewChild<ElementRef<HTMLElement>>('tabsPanel');

  readonly totalPoints = computed(() => (this.cert()?.programme ?? []).reduce((s, m) => s + m.chapitres.length, 0));
  readonly prov = (field: string) => PROVENANCE[this.cert()?.provenance?.[field] ?? ''] ?? null;

  constructor() {
    const destroyRef = inject(DestroyRef);
    combineLatest([this.route.paramMap, this.route.queryParamMap])
      .pipe(
        map(([params, query]) => ({ id: Number(params.get('id')), discussion: query.get('tab') === 'discussion' })),
        distinctUntilChanged((a, b) => a.id === b.id && a.discussion === b.discussion),
        takeUntilDestroyed(destroyRef),
      )
      .subscribe(({ id, discussion }) => {
        this.tabIndex.set(discussion ? 6 : 0);
        this.load(id, discussion);
      });
  }

  load(id: number = Number(this.id()), scrollToDiscussion = false): void {
    this.loading.set(true);
    this.error.set('');
    this.catalog.detail(id).subscribe({
      next: (c) => {
        this.cert.set(c);
        this.loading.set(false);
        if (scrollToDiscussion) {
          afterNextRender(() => this.tabsPanel()?.nativeElement.scrollIntoView({ behavior: 'smooth', block: 'start' }),
            { injector: this.injector });
        }
      },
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