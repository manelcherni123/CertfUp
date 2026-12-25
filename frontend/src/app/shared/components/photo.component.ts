import { ChangeDetectionStrategy, Component, input, signal } from '@angular/core';

import { SceneComponent, SceneName } from './scene.component';

/**
 * Photo d'ambiance avec repli automatique : si le fichier n'existe pas (ou ne se charge pas),
 * la scène illustrée correspondante est affichée à la place. Déposez vos photos libres de droits
 * dans `public/assets/img/photos/` (voir le README de ce dossier).
 */
@Component({
  selector: 'app-photo',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [SceneComponent],
  host: { 'aria-hidden': 'true' },
  template: `
    @if (src() && !failed()) {
      <img [src]="src()" alt="" loading="lazy" decoding="async" (error)="failed.set(true)" />
      <span class="tint"></span>
    } @else {
      <app-scene [name]="scene()" />
    }
  `,
  styles: `
    :host { display: block; position: relative; overflow: hidden; background: #0c1512; }
    img { width: 100%; height: 100%; object-fit: cover; display: block; animation: ph-zoom 24s ease-in-out infinite alternate; }
    .tint { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(12, 21, 18, .35), rgba(20, 43, 37, .72)); mix-blend-mode: multiply; }
    app-scene { width: 100%; height: 100%; }
    @keyframes ph-zoom { from { transform: scale(1); } to { transform: scale(1.06); } }
  `,
})
export class PhotoComponent {
  readonly src = input<string | null>(null);
  readonly scene = input<SceneName>('academy');
  readonly failed = signal(false);
}
