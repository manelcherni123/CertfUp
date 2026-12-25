import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { RouterLink } from '@angular/router';

import { Accueil } from '../core/models/models';
import { JourneyService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { DOMAIN_MAP, FILIERES, NIVEAUX_ETUDE, PROFILE_FIELD_LABELS, apiError, labelOf } from '../core/utils/format';
import { IllustrationComponent } from '../shared/components/illustration.component';
import { PhotoComponent } from '../shared/components/photo.component';
import { FrDatePipe, MinutesPipe } from '../shared/pipes/format.pipes';

@Component({
  selector: 'app-home',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, MatButtonModule, IllustrationComponent, PhotoComponent, MinutesPipe, FrDatePipe],
  template: `
    <div class="page">
      <section class="hero">
        <div class="hero__text">
          <p class="hero__date">{{ today }}</p>
          <h1>Bonjour {{ user()?.first_name }}.</h1>
          <p class="hero__lead">
            @if (data()?.prochaine_seance) { Votre prochaine séance de révision est prête. Un pas de plus vers votre certification. }
            @else if ((data()?.certifications_en_cours ?? 0) > 0) { Vos certifications en cours vous attendent dans votre planning. }
            @else { Explorez le catalogue TEK-UP ou laissez nos recommandations vous orienter. }
          </p>
          <div class="hero__profile">
            @if (niveau()) { <span class="badge outline">{{ niveau() }}</span> }
            @if (filiere()) { <span class="badge outline">{{ filiere() }}</span> }
            @for (c of interests(); track c) { <span class="badge violet">{{ c }}</span> }
          </div>
          @if (missing().length) {
            <div class="callout info hero__missing">
              <span class="material-symbols-rounded">tips_and_updates</span>
              <div>Complétez votre profil ({{ missing().join(', ') }}) pour des recommandations plus précises.
                <a routerLink="/profil">Compléter mon profil</a></div>
            </div>
          }
        </div>
        <app-photo class="hero__ill" src="assets/img/photos/hero-home.jpg" scene="board" />
      </section>

      @if (error()) { <div class="callout error"><span class="material-symbols-rounded">error</span>{{ error() }}</div> }

      <section class="stats" aria-label="Mes chiffres">
        @for (s of stats(); track s.label) {
          <a class="stat appear" [routerLink]="s.link">
            <span class="stat__icon material-symbols-rounded" [class]="s.tone">{{ s.icon }}</span>
            @if (loading()) { <span class="skeleton stat__sk"></span> } @else { <strong class="stat__value">{{ s.value }}</strong> }
            <span class="stat__label">{{ s.label }}</span>
          </a>
        }
      </section>

      <div class="cols">
        <section class="card next">
          <div class="row-between"><h2>Prochaine séance</h2>
            @if (data()?.prochaine_seance) { <a mat-button [routerLink]="['/planning', data()!.prochaine_seance!.parcours_id]">Ouvrir le planning</a> }
          </div>
          @if (loading()) { <div class="skeleton" style="height:120px;margin-top:16px"></div> }
          @else if (data()?.prochaine_seance; as s) {
            <div class="next__when">
              <span class="next__day">{{ s.date | frDate: 'day' }}</span>
              <span class="subtle">{{ s.certification.nom }}, {{ s.duree_estimee | minutes }} prévues</span>
            </div>
            <ol class="next__tasks">
              @for (t of s.taches; track t.id) {
                <li [class.done]="t.statut === 'terminee'">
                  <span class="material-symbols-rounded">{{ t.statut === 'terminee' ? 'check_circle' : t.type_tache === 'examen_blanc' ? 'quiz' : t.type_tache === 'revision' ? 'replay' : 'menu_book' }}</span>
                  <span class="grow">{{ t.titre }}</span><span class="subtle">{{ t.duree_estimee | minutes }}</span>
                </li>
              }
            </ol>
            @if ((data()?.taches_en_retard ?? 0) > 0) {
              <p class="late"><span class="material-symbols-rounded">schedule</span>{{ data()!.taches_en_retard }} tâche(s) en retard : pensez à adapter votre planning.</p>
            }
          } @else {
            <div class="next__empty">
              <app-illustration name="planning" />
              <div><p>Aucune séance planifiée pour le moment.</p>
                <p class="subtle">Commencez une certification et indiquez vos disponibilités : votre planning est généré automatiquement.</p>
                <a mat-flat-button routerLink="/recommandations">Voir mes recommandations</a></div>
            </div>
          }
        </section>

        <section class="shortcuts" aria-label="Raccourcis">
          @for (s of shortcuts; track s.link) {
            <a class="shortcut appear" [routerLink]="s.link">
              <span class="material-symbols-rounded shortcut__icon" [class]="s.tone">{{ s.icon }}</span>
              <span class="grow"><strong>{{ s.title }}</strong><span>{{ s.text }}</span></span>
              <span class="material-symbols-rounded shortcut__go" aria-hidden="true">chevron_right</span>
            </a>
          }
        </section>
      </div>
    </div>
  `,
  styles: `
    .hero__ill { height: 230px; border-radius: var(--r-lg); border: 1px solid color-mix(in srgb, var(--c-gold) 55%, var(--border)); box-shadow: var(--shadow-2); }
    .hero { display: grid; grid-template-columns: 1fr 360px; gap: var(--sp-5); align-items: center; margin-bottom: var(--sp-5); }
    .hero__text { display: grid; gap: var(--sp-2); }
    .hero__date { color: var(--text-muted); font-size: var(--fs-sm); }
    .hero__date::first-letter { text-transform: uppercase; }
    .hero h1 { font-size: clamp(2rem, 4vw, 2.8rem); }
    .hero__lead { color: var(--text-muted); font-size: var(--fs-lg); max-width: 52ch; }
    .hero__profile { display: flex; flex-wrap: wrap; gap: 6px; margin-top: var(--sp-2); }
    .hero__missing { margin-top: var(--sp-2); max-width: 640px; }
    .stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: var(--sp-3); margin-bottom: var(--sp-5); }
    .stat { display: grid; grid-template-columns: auto 1fr; grid-template-rows: auto auto; column-gap: 12px; align-items: center;
      padding: var(--sp-4); background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md);
      text-decoration: none; color: inherit; transition: border-color var(--dur), transform var(--dur) var(--ease); }
    .stat:hover { border-color: var(--border-strong); transform: translateY(-2px); }
    .stat__icon { grid-row: span 2; width: 44px; height: 44px; border-radius: var(--r-md); display: grid; place-items: center; font-size: 24px; }
    .stat__icon.royal { background: var(--c-royal-soft); color: var(--c-royal); }
    .stat__icon.teal { background: var(--c-teal-soft); color: var(--c-teal); }
    .stat__icon.violet { background: var(--c-violet-soft); color: var(--c-violet); }
    .stat__icon.rose { background: color-mix(in srgb, #e0475b 14%, transparent); color: #e0475b; }
    .stat__value { font-family: var(--font-display); font-size: var(--fs-2xl); font-weight: 750; color: var(--text-title); line-height: 1; }
    .stat__sk { height: 26px; width: 40px; }
    .stat__label { font-size: var(--fs-sm); color: var(--text-muted); }
    .cols { display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); gap: var(--sp-4); align-items: start; }
    .next__when { display: grid; margin: var(--sp-3) 0; }
    .next__day { font-family: var(--font-display); font-size: var(--fs-xl); font-weight: 700; color: var(--text-title); }
    .next__day::first-letter { text-transform: uppercase; }
    .next__tasks { list-style: none; padding: 0; margin: 0; display: grid; gap: 6px; }
    .next__tasks li { display: flex; gap: 10px; align-items: center; padding: 10px 12px; border-radius: var(--r-sm); background: var(--surface-2); font-size: var(--fs-sm); }
    .next__tasks li .material-symbols-rounded { color: var(--c-royal); font-size: 20px; }
    .next__tasks li.done { opacity: .6; text-decoration: line-through; }
    .next__tasks li.done .material-symbols-rounded { color: var(--c-success); }
    .late { display: flex; gap: 6px; align-items: center; color: var(--c-warning); font-size: var(--fs-sm); margin-top: var(--sp-3); }
    .next__empty { display: grid; grid-template-columns: 150px 1fr; gap: var(--sp-4); align-items: center; margin-top: var(--sp-3); }
    .next__empty div { display: grid; gap: 8px; justify-items: start; }
    .shortcuts { display: grid; gap: var(--sp-2); }
    .shortcut { display: flex; align-items: center; gap: 14px; padding: 14px 16px; border-radius: var(--r-md); background: var(--surface);
      border: 1px solid var(--border); text-decoration: none; color: inherit; transition: border-color var(--dur), background var(--dur); }
    .shortcut:hover { border-color: var(--c-royal); }
    .shortcut:hover .shortcut__go { transform: translateX(3px); color: var(--c-royal); }
    .shortcut strong { display: block; color: var(--text-title); font-size: var(--fs-md); }
    .shortcut span span, .shortcut .grow > span { display: block; color: var(--text-muted); font-size: var(--fs-sm); }
    .shortcut__icon { width: 40px; height: 40px; border-radius: var(--r-sm); display: grid; place-items: center; }
    .shortcut__icon.royal { background: var(--c-royal-soft); color: var(--c-royal); }
    .shortcut__icon.teal { background: var(--c-teal-soft); color: var(--c-teal); }
    .shortcut__icon.violet { background: var(--c-violet-soft); color: var(--c-violet); }
    .shortcut__go { color: var(--text-subtle); transition: transform var(--dur), color var(--dur); }
    @media (max-width: 1100px) { .stats { grid-template-columns: repeat(2, 1fr); } .cols { grid-template-columns: 1fr; } }
    @media (max-width: 720px) { .hero { grid-template-columns: 1fr; } .hero__ill { display: none; } .next__empty { grid-template-columns: 1fr; } }
    @media (max-width: 420px) { .stats { grid-template-columns: 1fr; } }
  `,
})
export class HomeComponent {
  private journey = inject(JourneyService);
  private auth = inject(AuthService);
  readonly user = this.auth.currentUser;
  readonly data = signal<Accueil | null>(null);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly today = new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });

  readonly niveau = computed(() => labelOf(NIVEAUX_ETUDE, this.user()?.niveau_etude));
  readonly filiere = computed(() => labelOf(FILIERES, this.user()?.filiere));
  readonly interests = computed(() => (this.user()?.centres_interet ?? []).map((c) => DOMAIN_MAP[c]?.label ?? c));
  readonly missing = computed(() => (this.user()?.profil_manquants ?? []).map((m) => PROFILE_FIELD_LABELS[m]?.toLowerCase() ?? m));

  readonly stats = computed(() => {
    const d = this.data();
    return [
      { label: 'Favoris', value: d?.favoris ?? 0, icon: 'favorite', tone: 'rose', link: '/favoris' },
      { label: 'Certifications en cours', value: d?.certifications_en_cours ?? 0, icon: 'route', tone: 'royal', link: '/parcours' },
      { label: 'Tâches terminées', value: d?.taches_terminees ?? 0, icon: 'task_alt', tone: 'teal', link: '/planning' },
      { label: 'Examens blancs passés', value: d?.tentatives_examen ?? 0, icon: 'quiz', tone: 'violet', link: '/examens' },
    ];
  });

  readonly shortcuts = [
    { title: 'Catalogue des certifications', text: 'Les certifications officielles TEK-UP', icon: 'library_books', tone: 'royal', link: '/certifications' },
    { title: 'Mes recommandations', text: 'Calculées à partir de votre profil', icon: 'auto_awesome', tone: 'violet', link: '/recommandations' },
    { title: 'Mes examens blancs', text: "S'entraîner en conditions réelles", icon: 'quiz', tone: 'teal', link: '/examens' },
    { title: "Mes demandes d'examen", text: 'Suivre le statut de vos demandes', icon: 'outgoing_mail', tone: 'royal', link: '/demandes' },
  ];

  constructor() {
    this.journey.accueil().subscribe({
      next: (d) => { this.data.set(d); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }
}
