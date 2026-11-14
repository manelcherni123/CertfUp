import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';

import { Recommandation, RecommandationsResponse } from '../core/models/models';
import { RecommendationsService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { DOMAIN_MAP, apiError } from '../core/utils/format';
import { StartCertificationDialogComponent } from '../learning-path/start-certification-dialog.component';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FavoriteButtonComponent } from '../shared/components/favorite-button.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';

const COMPONENT_LABELS: Record<string, string> = {
  similarite_profil: 'Similarité avec le profil',
  centres_interet: "Centres d'intérêt",
  objectifs_carriere: 'Objectifs de carrière',
  compatibilite_niveau: 'Compatibilité de niveau',
  filiere: 'Filière',
  favoris: 'Favoris',
  historique: 'Historique du parcours',
};

@Component({
  selector: 'app-recommendations',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, MatTooltipModule, CertVisualComponent, EmptyStateComponent, FavoriteButtonComponent, FrDatePipe],
  templateUrl: './recommendations.component.html',
  styleUrl: './recommendations.component.scss',
})
export class RecommendationsComponent {
  private service = inject(RecommendationsService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  readonly user = inject(AuthService).currentUser;

  readonly data = signal<RecommandationsResponse | null>(null);
  readonly loading = signal(true);
  readonly computing = signal(false);
  readonly error = signal('');
  readonly domainFilter = signal('');
  readonly expanded = signal<number | null>(null);
  readonly labels = COMPONENT_LABELS;

  readonly domains = computed(() => {
    const seen = new Map<string, number>();
    for (const r of this.data()?.results ?? []) seen.set(r.certification.domaine, (seen.get(r.certification.domaine) ?? 0) + 1);
    return [...seen.entries()].map(([code, count]) => ({ code, count, label: DOMAIN_MAP[code]?.label ?? code }));
  });
  readonly results = computed(() => (this.data()?.results ?? []).filter((r) => !this.domainFilter() || r.certification.domaine === this.domainFilter()));

  constructor() { this.load(); }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.service.get().subscribe({
      next: (d) => { this.data.set(d); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  recompute(): void {
    this.computing.set(true);
    this.service.recompute().subscribe({
      next: (d) => { this.data.set(d); this.computing.set(false); this.toast.success('Recommandations recalculées à partir de votre profil actuel.'); },
      error: (e) => { this.computing.set(false); this.toast.error(apiError(e, 'Le calcul des recommandations a échoué. Réessayez.')); },
    });
  }

  start(r: Recommandation): void {
    this.dialog.open(StartCertificationDialogComponent, { certificationId: r.certification.id }, { width: '720px' })
      .afterClosed().subscribe((res) => { if (res) this.load(); });
  }

  components(r: Recommandation): { key: string; label: string; value: number; weight: number }[] {
    return Object.entries(r.details.composantes)
      .map(([key, value]) => ({ key, label: COMPONENT_LABELS[key] ?? key, value, weight: r.details.poids[key] ?? 0 }))
      .sort((a, b) => b.weight * b.value - a.weight * a.value);
  }

  pct(v: number): number { return Math.round(v * 100); }

  missingText(d: RecommandationsResponse): string {
    return d.profil_manquants.map((m) => m.label.toLowerCase()).join(', ');
  }
}
