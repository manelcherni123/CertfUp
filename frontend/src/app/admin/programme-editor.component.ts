import { NgTemplateOutlet } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { MatButtonModule } from '@angular/material/button';
import { MatExpansionModule } from '@angular/material/expansion';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterLink } from '@angular/router';
import { Observable } from 'rxjs';

import { CertificationDetail, Chapitre, ModuleFormation, Ressource } from '../core/models/models';
import { CatalogService } from '../core/services/api.services';
import { DialogService } from '../core/services/dialog.service';
import { ToastService } from '../core/services/toast.service';
import { apiError } from '../core/utils/format';
import { CertVisualComponent } from '../shared/components/cert-visual.component';
import { EmptyStateComponent } from '../shared/components/empty-state.component';
import { MinutesPipe } from '../shared/pipes/format.pipes';
import { ProgrammeItemData, ProgrammeItemDialogComponent } from './programme-item-dialog.component';

/** US05 — modules, chapitres et ressources d'une certification. */
@Component({
  selector: 'app-programme-editor',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [NgTemplateOutlet, RouterLink, MatButtonModule, MatExpansionModule, MatTooltipModule, CertVisualComponent, EmptyStateComponent, MinutesPipe],
  template: `
    <div class="page">
      @if (loading()) { <div class="skeleton" style="height: 300px"></div> }
      @else if (error()) { <app-empty-state illustration="error" title="Chargement impossible" [text]="error()"><a mat-flat-button routerLink="/admin/certifications">Retour</a></app-empty-state> }
      @else if (cert(); as c) {
        <header class="head card">
          <app-cert-visual size="mini" [domain]="c.domaine" [provider]="c.fournisseur" [code]="c.code" />
          <div class="grow"><h1>Programme de formation</h1><p class="muted">{{ c.nom }}, {{ c.fournisseur }}</p></div>
          <div class="row">
            <a mat-stroked-button [routerLink]="['/certifications', c.id]">Voir la fiche</a>
            <button mat-stroked-button type="button" (click)="extract(false)" [disabled]="extracting()"
              matTooltip="Lit les domaines et leurs poids dans le guide officiel dont le lien est renseigné dans la fiche">
              <span class="material-symbols-rounded">auto_awesome</span>{{ extracting() ? 'Extraction…' : 'Extraire depuis le guide officiel' }}</button>
            <button mat-flat-button type="button" (click)="addModule()"><span class="material-symbols-rounded">add</span>Ajouter un module</button>
          </div>
        </header>
        <div class="callout info hint"><span class="material-symbols-rounded">info</span>
          Les modules marqués « officiel » proviennent de l'import TEK-UP/éditeur. Renseignez les durées uniquement si elles sont connues : sans durée, le planificateur utilise la pondération officielle et un volume total.</div>

        @if (!c.guide_officiel_url) {
          <div class="callout warning hint"><span class="material-symbols-rounded">link_off</span>
            Aucun lien de guide officiel : renseignez-le dans « Modifier » (onglet liens) pour extraire automatiquement les modules.</div>
        }
        @if (extractErrors().length) {
          <div class="callout error hint"><span class="material-symbols-rounded">error</span>
            <div><strong>Extraction impossible, le programme n'a pas été modifié.</strong>
              @for (e of extractErrors(); track e) { <div>{{ e }}</div> }
              <div class="muted">Vérifiez le lien (page HTML ou PDF de l'éditeur) ou saisissez les modules à la main.</div></div></div>
        }
        @if (!c.programme.length) {
          <app-empty-state illustration="catalog" title="Aucun module" text="Organisez le programme en modules puis en chapitres.">
            <button mat-flat-button type="button" (click)="addModule()">Ajouter le premier module</button></app-empty-state>
        }
        <mat-accordion multi>
          @for (m of c.programme; track m.id; let i = $index; let last = $last) {
            <mat-expansion-panel [expanded]="i === 0">
              <mat-expansion-panel-header>
                <mat-panel-title><span class="num">{{ m.ordre }}</span>{{ m.titre }}</mat-panel-title>
                <mat-panel-description>
                  <span class="badge" [class.success]="m.source === 'officiel'" [class.violet]="m.source !== 'officiel'">{{ m.source === 'officiel' ? 'Officiel' : m.source === 'extraction' ? 'Estimé' : 'Administration' }}</span>
                  @if (m.poids_examen) { <span class="badge teal">{{ m.poids_examen }}</span> }
                </mat-panel-description>
              </mat-expansion-panel-header>
              <div class="mod-actions">
                <button mat-icon-button type="button" (click)="moveModule(i, -1)" [disabled]="i === 0" matTooltip="Monter" aria-label="Monter le module"><span class="material-symbols-rounded">arrow_upward</span></button>
                <button mat-icon-button type="button" (click)="moveModule(i, 1)" [disabled]="last" matTooltip="Descendre" aria-label="Descendre le module"><span class="material-symbols-rounded">arrow_downward</span></button>
                <button mat-stroked-button type="button" (click)="editModule(m)">Modifier le module</button>
                <button mat-stroked-button type="button" (click)="addChapter(m)">Ajouter un chapitre</button>
                <button mat-stroked-button type="button" (click)="addResource(m, null)">Ajouter une ressource</button>
                <button mat-button type="button" class="btn-danger" (click)="remove('module', m.id, m.titre)">Supprimer</button>
              </div>
              @if (m.description) { <p class="muted small">{{ m.description }}</p> }
              <p class="subtle">Durée : {{ m.duree_totale_minutes ? (m.duree_totale_minutes | minutes) : 'Non renseigné' }}</p>
              <ol class="chapters">
                @for (ch of m.chapitres; track ch.id; let j = $index; let lastC = $last) {
                  <li>
                    <div class="row-between">
                      <strong>{{ j + 1 }}. {{ ch.titre }}</strong>
                      <span class="row">
                        <span class="subtle">{{ ch.duree_estimee_minutes ? (ch.duree_estimee_minutes | minutes) : 'Durée non renseignée' }}</span>
                        <button mat-icon-button type="button" (click)="moveChapter(m, j, -1)" [disabled]="j === 0" aria-label="Monter le chapitre"><span class="material-symbols-rounded">arrow_upward</span></button>
                        <button mat-icon-button type="button" (click)="moveChapter(m, j, 1)" [disabled]="lastC" aria-label="Descendre le chapitre"><span class="material-symbols-rounded">arrow_downward</span></button>
                        <button mat-icon-button type="button" (click)="editChapter(m, ch)" aria-label="Modifier le chapitre"><span class="material-symbols-rounded">edit</span></button>
                        <button mat-icon-button type="button" (click)="addResource(m, ch)" aria-label="Ajouter une ressource au chapitre"><span class="material-symbols-rounded">add_link</span></button>
                        <button mat-icon-button type="button" (click)="remove('chapitre', ch.id, ch.titre)" aria-label="Supprimer le chapitre"><span class="material-symbols-rounded">delete</span></button>
                      </span>
                    </div>
                    @if (ch.contenu_points.length) { <ul class="points">@for (p of ch.contenu_points; track p) {<li>{{ p }}</li>}</ul> }
                    @for (r of ch.ressources; track r.id) { <ng-container [ngTemplateOutlet]="res" [ngTemplateOutletContext]="{ $implicit: r, m: m }" /> }
                  </li>
                } @empty { <li class="muted">Aucun chapitre.</li> }
              </ol>
              @for (r of m.ressources; track r.id) { <ng-container [ngTemplateOutlet]="res" [ngTemplateOutletContext]="{ $implicit: r, m: m }" /> }
            </mat-expansion-panel>
          }
        </mat-accordion>

        <section class="card resources">
          <div class="row-between"><h2>Ressources de la certification</h2><button mat-stroked-button type="button" (click)="addResource(null, null)">Ajouter une ressource</button></div>
          @for (r of c.ressources; track r.id) { <ng-container [ngTemplateOutlet]="res" [ngTemplateOutletContext]="{ $implicit: r, m: null }" /> }
          @empty { <p class="muted">Aucune ressource.</p> }
        </section>
      }
    </div>
    <ng-template #res let-r let-m="m">
      <div class="res"><span class="material-symbols-rounded">link</span><a class="grow" [href]="r.url" target="_blank" rel="noopener">{{ r.titre }}</a>
        <span class="badge outline">{{ r.type_label }}</span>
        <button mat-icon-button type="button" (click)="editResource(r, m)" aria-label="Modifier la ressource"><span class="material-symbols-rounded">edit</span></button>
        <button mat-icon-button type="button" (click)="remove('ressource', r.id, r.titre)" aria-label="Supprimer la ressource"><span class="material-symbols-rounded">delete</span></button></div>
    </ng-template>
  `,
  styles: `
    .head { display: flex; gap: 14px; align-items: center; flex-wrap: wrap; margin-bottom: var(--sp-3); h1 { font-size: var(--fs-xl); } .material-symbols-rounded { font-size: 19px; margin-right: 4px; } }
    .hint { margin-bottom: var(--sp-4); }
    .num { width: 26px; height: 26px; border-radius: 8px; background: var(--c-royal-soft); color: var(--c-royal); display: inline-grid; place-items: center; font-size: 13px; font-weight: 700; margin-right: 10px; }
    ::ng-deep .mat-expansion-panel-header-description { justify-content: flex-end; gap: 6px; }
    .mod-actions { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 10px; }
    .chapters { list-style: none; padding: 0; margin: 10px 0; display: grid; gap: 8px; > li { padding: 10px 12px; border-radius: var(--r-sm); background: var(--surface-2); display: grid; gap: 4px; } }
    .chapters .row { gap: 0; } .chapters .row .subtle { margin-right: 6px; }
    .points { margin: 0; padding-left: 18px; font-size: var(--fs-sm); color: var(--text-muted); }
    .res { display: flex; align-items: center; gap: 8px; font-size: var(--fs-sm); > .material-symbols-rounded { color: var(--c-teal); font-size: 18px; } }
    .resources { margin-top: var(--sp-5); display: grid; gap: 8px; }
  `,
})
export class ProgrammeEditorComponent {
  private catalog = inject(CatalogService);
  private dialog = inject(DialogService);
  private toast = inject(ToastService);
  readonly id = input.required<string>();
  readonly cert = signal<CertificationDetail | null>(null);
  readonly loading = signal(true);
  readonly error = signal('');
  readonly extracting = signal(false);
  readonly extractErrors = signal<string[]>([]);

  ngOnInit(): void { this.load(); }

  load(): void {
    this.catalog.detail(Number(this.id())).subscribe({
      next: (c) => { this.cert.set(c); this.loading.set(false); },
      error: (e) => { this.error.set(apiError(e)); this.loading.set(false); },
    });
  }

  private open(data: ProgrammeItemData): void {
    this.dialog.open(ProgrammeItemDialogComponent, data, { width: '620px' }).afterClosed().subscribe((r) => { if (r) this.load(); });
  }
  addModule(): void { this.open({ kind: 'module', certification: this.cert()!.id }); }
  editModule(m: ModuleFormation): void { this.open({ kind: 'module', certification: this.cert()!.id, item: m }); }
  addChapter(m: ModuleFormation): void { this.open({ kind: 'chapitre', module: m }); }
  editChapter(m: ModuleFormation, ch: Chapitre): void { this.open({ kind: 'chapitre', module: m, item: ch }); }
  addResource(m: ModuleFormation | null, ch: Chapitre | null): void {
    this.open({ kind: 'ressource', certification: this.cert()!.id, module: m, chapitre: ch, modules: this.cert()!.programme });
  }
  editResource(r: Ressource, m: ModuleFormation | null): void {
    this.open({ kind: 'ressource', certification: this.cert()!.id, module: m, item: r, modules: this.cert()!.programme });
  }

  /** Extrait les modules depuis le guide officiel ; demande confirmation avant d'écraser un programme existant. */
  extract(remplacer: boolean): void {
    this.extracting.set(true);
    this.extractErrors.set([]);
    this.catalog.extractProgramme(this.cert()!.id, remplacer).subscribe({
      next: (r) => {
        this.extracting.set(false);
        const how = r.methode === 'llm' ? 'par IA' : 'par lecture directe de la page';
        this.toast.success(`${r.nb_modules} modules extraits du guide officiel (${how}).`);
        this.load();
      },
      error: (e: HttpErrorResponse) => {
        this.extracting.set(false);
        if (e.status === 409) {
          this.dialog.confirm({
            title: 'Remplacer le programme existant ?',
            message: `Ce programme contient déjà ${e.error?.nb_modules ?? ''} module(s) saisis ou importés.`,
            details: ['Ils seront remplacés par les modules du guide officiel.', 'Les tâches déjà planifiées des étudiants restent dans leur historique.'],
            icon: 'auto_awesome', tone: 'warning', confirmLabel: 'Remplacer',
          }).subscribe((ok) => { if (ok) this.extract(true); });
        } else if (e.status === 422) {
          this.extractErrors.set(e.error?.errors ?? [apiError(e)]);
        } else {
          this.toast.error(apiError(e));
        }
      },
    });
  }

  remove(kind: 'module' | 'chapitre' | 'ressource', id: number, titre: string): void {
    const actions: Record<string, () => Observable<void>> = {
      module: () => this.catalog.deleteModule(id), chapitre: () => this.catalog.deleteChapter(id), ressource: () => this.catalog.deleteResource(id),
    };
    this.dialog.confirm({
      title: `Supprimer ${kind === 'module' ? 'ce module' : kind === 'chapitre' ? 'ce chapitre' : 'cette ressource'} ?`,
      message: `« ${titre} » sera supprimé${kind === 'ressource' ? 'e' : ''} définitivement.`,
      details: kind === 'module' ? ['Ses chapitres seront également supprimés.', 'Les tâches déjà planifiées des étudiants restent dans leur historique.'] : undefined,
      icon: 'delete', tone: 'danger', confirmLabel: 'Supprimer', action: actions[kind],
    }).subscribe((ok) => { if (ok) { this.toast.success('Supprimé.'); this.load(); } });
  }

  moveModule(index: number, delta: number): void {
    const list = [...this.cert()!.programme];
    [list[index], list[index + delta]] = [list[index + delta], list[index]];
    this.catalog.reorderModules(this.cert()!.id, list.map((m) => m.id)).subscribe({
      next: () => { this.toast.info('Ordre des modules mis à jour.'); this.load(); }, error: (e) => this.toast.error(apiError(e)),
    });
  }

  moveChapter(m: ModuleFormation, index: number, delta: number): void {
    const list = [...m.chapitres];
    [list[index], list[index + delta]] = [list[index + delta], list[index]];
    this.catalog.reorderChapters(m.id, list.map((c) => c.id)).subscribe({
      next: () => { this.toast.info('Ordre des chapitres mis à jour.'); this.load(); }, error: (e) => this.toast.error(apiError(e)),
    });
  }
}
