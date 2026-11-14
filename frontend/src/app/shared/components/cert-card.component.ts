import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

import { CertificationSummary } from '../../core/models/models';
import { NR } from '../../core/utils/format';
import { CertVisualComponent } from './cert-visual.component';
import { FavoriteButtonComponent } from './favorite-button.component';

@Component({
  selector: 'app-cert-card',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CertVisualComponent, FavoriteButtonComponent, RouterLink],
  template: `
    <article class="cc">
      <a [routerLink]="['/certifications', c().id]" class="cc__visual" tabindex="-1" aria-hidden="true">
        <app-cert-visual [domain]="c().domaine" [provider]="c().fournisseur" [code]="c().code_examen || c().code" />
      </a>
      @if (showFavorite()) {
        <div class="cc__fav"><app-favorite-button [certificationId]="c().id" [certificationName]="c().nom" [active]="c().est_favori" /></div>
      }
      <div class="cc__body">
        <div class="cc__meta">
          <span class="cc__provider">{{ c().fournisseur }}</span>
          @if (c().statut_parcours === 'en_cours') { <span class="badge teal">En cours</span> }
          @if (c().statut_parcours === 'obtenue') { <span class="badge success">Obtenue</span> }
        </div>
        <h3 class="cc__title"><a [routerLink]="['/certifications', c().id]">{{ c().nom }}</a></h3>
        <p class="cc__sub">{{ c().domaine_label }}@if (c().sous_domaine) {<span class="cc__sep">/</span>{{ c().sous_domaine }}}</p>
        <dl class="cc__facts">
          <div><dt>Code</dt><dd [class.nr]="!c().code_examen">{{ c().code_examen || nr }}</dd></div>
          <div><dt>Niveau</dt><dd [class.nr]="!c().niveau_label">{{ c().niveau_label || nr }}</dd></div>
          <div><dt>Préparation</dt><dd [class.nr]="!c().duree_preparation_heures">{{ c().duree_preparation_heures ? c().duree_preparation_heures + ' h' : nr }}</dd></div>
        </dl>
        <div class="cc__foot">
          <span class="badge" [class.success]="c().statut_verification === 'verifie'" [class.violet]="c().statut_verification === 'admin'"
            [class.outline]="c().statut_verification === 'partiel'">
            <span class="material-symbols-rounded">{{ c().statut_verification === 'verifie' ? 'verified' : c().statut_verification === 'admin' ? 'edit_note' : 'pending' }}</span>
            {{ c().statut_verification === 'verifie' ? 'Fiche vérifiée' : c().statut_verification === 'admin' ? 'Complétée' : 'Fiche à compléter' }}
          </span>
          @if (c().statut_editeur === 'retiree') { <span class="badge warning">Retirée par l'éditeur</span> }
          @if (c().nb_examens_blancs) { <span class="badge royal"><span class="material-symbols-rounded">quiz</span>Examen blanc</span> }
          <a class="cc__link" [routerLink]="['/certifications', c().id]">Voir les détails</a>
        </div>
      </div>
    </article>
  `,
  styles: `
    :host { display: block; }
    .cc { position: relative; height: 100%; display: flex; flex-direction: column; background: var(--surface);
      border: 1px solid var(--border); border-radius: var(--r-md); overflow: hidden; box-shadow: var(--shadow-1);
      transition: transform var(--dur) var(--ease), box-shadow var(--dur) var(--ease), border-color var(--dur); }
    .cc:hover { transform: translateY(-3px); box-shadow: var(--shadow-2); border-color: var(--border-strong); }
    .cc:focus-within { border-color: var(--c-royal); }
    .cc__visual { display: block; border-radius: 0; }
    .cc__fav { position: absolute; top: 10px; right: 10px; }
    .cc__fav app-favorite-button { --x: 0; }
    .cc__body { padding: var(--sp-4); display: flex; flex-direction: column; gap: 6px; flex: 1; }
    .cc__meta { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
    .cc__provider { font-size: var(--fs-xs); font-weight: 600; color: var(--text-muted); }
    .cc__title { font-size: 1.05rem; line-height: 1.3; }
    .cc__title a { color: var(--text-title); text-decoration: none; }
    .cc__title a::after { content: ''; position: absolute; inset: 0; z-index: 0; }
    .cc__title a:focus-visible { outline: none; }
    .cc__title a:focus-visible::after { outline: 2px solid var(--focus); outline-offset: -2px; border-radius: var(--r-md); }
    .cc__sub { font-size: var(--fs-sm); color: var(--text-muted); }
    .cc__sep { margin: 0 6px; color: var(--text-subtle); }
    .cc__facts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; margin: 6px 0 2px; padding: 8px 0;
      border-top: 1px solid var(--border); border-bottom: 1px solid var(--border); }
    .cc__facts dt { font-size: 11px; color: var(--text-subtle); }
    .cc__facts dd { margin: 0; font-size: var(--fs-sm); font-weight: 600; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .cc__facts dd.nr { font-weight: 400; font-size: 12px; }
    .cc__foot { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: auto; padding-top: 6px; }
    .cc__link { margin-left: auto; font-size: var(--fs-sm); font-weight: 600; position: relative; z-index: 1; text-decoration: none; }
    .cc__fav, .cc__link { z-index: 2; }
  `,
})
export class CertCardComponent {
  readonly c = input.required<CertificationSummary>({ alias: 'certification' });
  readonly showFavorite = input(true);
  readonly nr = NR;
}
