import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatMenuModule } from '@angular/material/menu';
import { RouterLink } from '@angular/router';

import { Parcours } from '../core/models/models';
import { JourneyService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { JOURS_COURTS, apiError } from '../core/utils/format';
import { AvailabilityDialogComponent } from '../revision/availability-dialog.component';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { FrDatePipe, MinutesPipe } from '../shared/pipes/format.pipes';
import { StartCertificationDialogComponent } from './start-certification-dialog.component';

@Component({
  selector: 'app-learning-path',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, MatMenuModule, CertVisualComponent, EmptyStateComponent, FrDatePipe, MinutesPipe],
  template: `
    <div class="page">
      <header class="page-head">
        <div class="page-head__text">
          <h1>Mon parcours</h1>
          <p class="page-head__lead">Les certifications que vous avez commencées ou obtenues. Vos favoris restent dans une liste séparée.</p>
        </div>
        <div class="page-head__actions"><a mat-stroked-button routerLink="/recommandations">Trouver une certification</a></div>
      </header>

      @if (loading()) { @for (i of [1, 2]; track i) { <div class="skeleton" style="height: 120px; margin-bottom: 12px"></div> } }
      @else if (error()) {
        <app-empty-state illustration="error" title="Votre parcours n'a pas pu être chargé" [text]="error()"><button mat-flat-button type="button" (click)="load()">Réessayer</button></app-empty-state>
      } @else if (!items().length) {
        <app-empty-state illustration="path" title="Votre parcours commence par une première certification"
          text="Choisissez une certification dans vos recommandations ou le catalogue, puis indiquez vos disponibilités.">
          <a mat-flat-button routerLink="/recommandations">Voir mes recommandations</a><a mat-stroked-button routerLink="/certifications">Explorer le catalogue</a>
        </app-empty-state>
      } @else {
        <section class="section">
          <div class="section__head"><h2>En cours</h2><span class="badge teal">{{ enCours().length }}</span></div>
          @if (!enCours().length) { <p class="muted">Aucune certification en cours.</p> }
          <div class="list">
            @for (p of enCours(); track p.id) {
              <article class="item appear">
                <app-cert-visual size="mini" [domain]="p.certification.domaine" [provider]="p.certification.fournisseur" [code]="p.certification.code" />
                <div class="item__main">
                  <a class="item__title" [routerLink]="['/certifications', p.certification.id]">{{ p.certification.nom }}</a>
                  <span class="subtle">{{ p.certification.fournisseur }}, commencée le {{ p.date_debut | frDate }}</span>
                  <div class="days">@for (d of jours; track $index) {
                    <span class="day" [class.on]="dayMinutes(p, $index) !== null" [attr.title]="dayMinutes(p, $index) !== null ? jours[$index] + ' : ' + dayMinutes(p, $index) + ' min' : ''">{{ d }}</span> }</div>
                </div>
                <div class="item__progress">
                  @if (p.progression.pourcentage !== null) {
                    <span class="pct">{{ p.progression.pourcentage }} %</span>
                    <div class="progress-track"><div class="progress-fill" [style.width.%]="p.progression.pourcentage"></div></div>
                    <span class="subtle">{{ p.progression.minutes_terminees | minutes }} sur {{ p.progression.minutes_totales | minutes }}</span>
                  } @else { <span class="badge warning">Planning à générer</span> }
                </div>
                <div class="item__actions">
                  <a mat-flat-button [routerLink]="['/planning', p.id]">Mon planning</a>
                  <button mat-icon-button type="button" [matMenuTriggerFor]="menu" aria-label="Plus d'actions"><span class="material-symbols-rounded">more_vert</span></button>
                  <mat-menu #menu="matMenu">
                    <button mat-menu-item type="button" (click)="editAvailability(p)"><span class="material-symbols-rounded mi">event_available</span>Modifier mes disponibilités</button>
                    <a mat-menu-item routerLink="/examens"><span class="material-symbols-rounded mi">quiz</span>Examens blancs</a>
                    <a mat-menu-item routerLink="/demandes"><span class="material-symbols-rounded mi">outgoing_mail</span>Demander le passage</a>
                    <button mat-menu-item type="button" (click)="abandon(p)"><span class="material-symbols-rounded mi">do_not_disturb_on</span>Abandonner</button>
                  </mat-menu>
                </div>
              </article>
            }
          </div>
        </section>

        <section class="section">
          <div class="section__head"><h2>Obtenues</h2><span class="badge success">{{ obtenues().length }}</span></div>
          @if (!obtenues().length) { <p class="muted">Aucune certification obtenue pour le moment. Déclarez votre résultat d'examen depuis <a routerLink="/resultats">Mes résultats</a> pour le faire valider.</p> }
          <div class="obtained">
            @for (p of obtenues(); track p.id) {
              <article class="medal appear">
                <span class="material-symbols-rounded icon-fill">workspace_premium</span>
                <div><a [routerLink]="['/certifications', p.certification.id]">{{ p.certification.nom }}</a>
                  <span class="subtle">{{ p.certification.fournisseur }}@if (p.date_obtention) {, obtenue le {{ p.date_obtention | frDate }}}</span></div>
              </article>
            }
          </div>
        </section>

        @if (abandonnees().length) {
          <section class="section">
            <div class="section__head"><h2>Abandonnées</h2><span class="badge">{{ abandonnees().length }}</span></div>
            <div class="list">@for (p of abandonnees(); track p.id) {
              <article class="item muted-item"><app-cert-visual size="mini" [domain]="p.certification.domaine" [provider]="p.certification.fournisseur" [code]="p.certification.code" />
                <div class="item__main"><span class="item__title">{{ p.certification.nom }}</span><span class="subtle">{{ p.certification.fournisseur }}</span></div>
                <div class="item__actions"><button mat-stroked-button type="button" (click)="restart(p)">Reprendre</button></div></article>
            }</div>
          </section>
        }
      }
    </div>
  `,
  styles: `
    .section { margin-bottom: var(--sp-6); }
    .section__head { display: flex; align-items: center; gap: 10px; margin-bottom: var(--sp-3); }
    .list { display: grid; gap: 10px; }
    .item { display: grid; grid-template-columns: auto minmax(0, 1.4fr) minmax(160px, 1fr) auto; gap: var(--sp-4); align-items: center;
      padding: var(--sp-4); background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); transition: border-color var(--dur); }
    .item:hover { border-color: var(--border-strong); }
    .item__main { display: grid; gap: 4px; min-width: 0; }
    .item__title { font-weight: 650; color: var(--text-title); text-decoration: none; font-size: var(--fs-md); }
    a.item__title:hover { color: var(--c-royal); }
    .days { display: flex; gap: 4px; margin-top: 4px; flex-wrap: wrap; }
    .day { font-size: 11px; padding: 1px 6px; border-radius: var(--r-xs); background: var(--surface-3); color: var(--text-subtle); }
    .day.on { background: var(--c-teal-soft); color: var(--c-teal); font-weight: 700; }
    .item__progress { display: grid; gap: 4px; }
    .pct { font-family: var(--font-display); font-weight: 750; color: var(--text-title); }
    .item__actions { display: flex; gap: 4px; align-items: center; }
    .mi { margin-right: 10px; font-size: 20px; color: var(--text-muted); }
    .obtained { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 10px; }
    .medal { display: flex; gap: 12px; align-items: center; padding: var(--sp-4); border-radius: var(--r-md);
      background: linear-gradient(135deg, var(--c-success-soft), var(--surface)); border: 1px solid var(--border);
      > .material-symbols-rounded { font-size: 34px; color: #d9a400; } a { font-weight: 650; display: block; } }
    .muted-item { opacity: .75; }
    @media (max-width: 900px) { .item { grid-template-columns: auto 1fr; } .item__progress, .item__actions { grid-column: span 2; } }
  `,
})
export class LearningPathComponent {
  private journey = inject(JourneyService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  readonly jours = JOURS_COURTS;
  readonly items = signal<Parcours[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly enCours = computed(() => this.items().filter((p) => p.statut === 'en_cours'));
  readonly obtenues = computed(() => this.items().filter((p) => p.statut === 'obtenue'));
  readonly abandonnees = computed(() => this.items().filter((p) => p.statut === 'abandonnee'));

  constructor() { this.load(); }

  load(): void {
    this.loading.set(true);
    this.journey.list().subscribe({
      next: (l) => { this.items.set(l); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  dayMinutes(p: Parcours, day: number): number | null {
    return p.disponibilites.find((d) => d.jour_semaine === day)?.duree_disponible_minutes ?? null;
  }

  editAvailability(p: Parcours): void {
    this.dialog.open(AvailabilityDialogComponent, { parcoursId: p.id, certificationName: p.certification.nom }, { width: '640px' })
      .afterClosed().subscribe((ok) => { if (ok) this.load(); });
  }

  abandon(p: Parcours): void {
    this.dialog.confirm({
      title: 'Abandonner cette certification ?', message: `« ${p.certification.nom} » passera dans vos certifications abandonnées. L'historique de vos tâches est conservé.`,
      icon: 'do_not_disturb_on', tone: 'danger', confirmLabel: 'Abandonner',
      action: () => this.journey.setStatut(p.id, 'abandonnee'),
    }).subscribe((ok) => { if (ok) { this.toast.info('Certification abandonnée.'); this.load(); } });
  }

  restart(p: Parcours): void {
    this.dialog.open(StartCertificationDialogComponent, { certificationId: p.certification.id }, { width: '720px' })
      .afterClosed().subscribe(() => this.load());
  }
}
