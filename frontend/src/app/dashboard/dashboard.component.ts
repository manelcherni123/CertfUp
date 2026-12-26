import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';

import { Dashboard } from '../core/models/models';
import { DashboardService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';
import { AdminDashboardComponent } from './admin-dashboard.component';

@Component({
  selector: 'app-dashboard',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, MatTooltipModule, EmptyStateComponent, FrDatePipe, AdminDashboardComponent],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.scss',
})
export class DashboardComponent {
  private service = inject(DashboardService);
  private toast = inject(ToastService);
  readonly auth = inject(AuthService);
  readonly user = this.auth.currentUser;

  readonly data = signal<Dashboard | null>(null);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly regenerating = signal(false);
  readonly today = new Date().toLocaleDateString('fr-FR', {
    weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
  });

  constructor() { this.load(); }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.service.get().subscribe({
      next: (d) => { this.data.set(d); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  regenerate(): void {
    this.regenerating.set(true);
    this.service.regenerateEncouragement().subscribe({
      next: (enc) => {
        this.data.update((d) => d ? { ...d, encouragement: enc } : d);
        this.regenerating.set(false);
        this.toast.success('Nouveau message d\'encouragement généré.');
      },
      error: (e) => {
        this.regenerating.set(false);
        this.toast.error(apiError(e, 'Impossible de régénérer le message pour le moment.'));
      },
    });
  }

  welcomeLead(): string {
    const c = this.data()?.certifications;
    if (!c) return 'Suivez votre progression et vos résultats en un coup d’œil.';
    if (c.total === 0) return 'Votre parcours commence maintenant : explorez le catalogue pour choisir votre première certification.';
    if (c.obtenues === c.total) return 'Toutes les certifications de votre parcours sont obtenues : bravo pour cette réussite !';
    if (c.obtenues > 0) return `Vous avez déjà validé ${c.obtenues} certification(s) sur ${c.total}. Continuez sur cette dynamique !`;
    return `${c.en_cours} certification(s) en cours : chaque séance vous rapproche de votre objectif.`;
  }

  tone(statut: string): string {
    return ({ obtenue: 'success', en_cours: 'royal', abandonnee: 'violet' } as Record<string, string>)[statut] ?? '';
  }
}
