import { HttpClient } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, effect, ElementRef, inject, signal, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { environment } from '../../environments/environment';
import { AuthService } from '../core/services/auth.service';

interface Message { moi: boolean; texte: string }
interface Tour { question: string; reponse: string }

@Component({
  selector: 'app-chatbot',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule],
  template: `
    @if (ouvert()) {
      <section class="panel" aria-label="Assistant Certi-Up">
        <header>
          <span class="title"><span class="material-symbols-rounded">smart_toy</span>Assistant Certi-Up</span>
          <button type="button" (click)="ouvert.set(false)" aria-label="Fermer">
            <span class="material-symbols-rounded">close</span>
          </button>
        </header>
        <div class="messages" #liste aria-live="polite">
          @for (m of messages(); track $index) {
            <p [class.moi]="m.moi" [class.vide]="!m.moi && !m.texte && attente()">
              @if (!m.moi && !m.texte && attente()) {
                <span class="points"><i></i><i></i><i></i></span>
              } @else { {{ m.texte }} }
            </p>
          }
        </div>
        @if (messages().length === 1) {
          <div class="suggestions">
            @for (s of suggestions; track s) {
              <button type="button" (click)="questionRapide(s)" [disabled]="attente()">{{ s }}</button>
            }
          </div>
        }
        <form (ngSubmit)="envoyer()">
          <input name="q" [(ngModel)]="saisie" maxlength="500" placeholder="Votre question…"
            aria-label="Votre question" autocomplete="off" spellcheck="false" />
          <button type="submit" [disabled]="attente() || !saisie.trim()" aria-label="Envoyer">
            <span class="material-symbols-rounded">send</span>
          </button>
        </form>
      </section>
    } @else {
      <button type="button" class="bulle" (click)="ouvert.set(true)">
        <span class="material-symbols-rounded">chat</span>Une question ?
      </button>
    }
  `,
  styles: `
    :host { position: fixed; right: var(--sp-4); bottom: var(--sp-4); z-index: 900; }
    button { cursor: pointer; font: inherit; }
    .bulle, form button { display: inline-flex; align-items: center; gap: var(--sp-2);
      background: var(--c-royal); color: var(--on-royal); border: 0; border-radius: var(--r-pill);
      padding: .6rem 1rem; box-shadow: var(--shadow-2); font-size: var(--fs-sm); font-weight: 600; }
    .bulle:hover, form button:not(:disabled):hover { background: var(--c-royal-hover); }
    form button:disabled, .suggestions button:disabled { opacity: .55; cursor: not-allowed; }
    .material-symbols-rounded { font-size: 20px; }
    .panel { display: flex; flex-direction: column; width: min(380px, calc(100vw - 2rem)); height: min(520px, 78vh);
      background: var(--surface); color: var(--text); border: 1px solid var(--border-strong);
      border-radius: var(--r-md); box-shadow: var(--shadow-2); overflow: hidden; }
    header { display: flex; align-items: center; justify-content: space-between; gap: var(--sp-2);
      padding: var(--sp-3) var(--sp-4); border-bottom: 1px solid var(--border); background: var(--c-royal);
      color: var(--on-royal); }
    .title { display: inline-flex; align-items: center; gap: var(--sp-2);
      font-family: var(--font-display); font-size: var(--fs-md); font-weight: 600; }
    header button { display: grid; place-items: center; background: none; border: 0; color: inherit; padding: 2px; }
    .messages { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: var(--sp-2);
      padding: var(--sp-4); scroll-behavior: smooth; }
    p { margin: 0; padding: var(--sp-2) var(--sp-3); border-radius: var(--r-md) var(--r-md) var(--r-md) var(--r-xs);
      background: var(--surface-2); border: 1px solid var(--border); white-space: pre-line;
      align-self: flex-start; max-width: 90%; font-size: var(--fs-sm); line-height: 1.45;
      animation: apparition var(--dur) var(--ease); }
    p.moi { align-self: flex-end; background: var(--c-royal); color: var(--on-royal); border-color: transparent;
      border-radius: var(--r-md) var(--r-md) var(--r-xs) var(--r-md); }
    .points { display: inline-flex; align-items: center; gap: 4px; padding: 2px 0; }
    .points i { width: 6px; height: 6px; border-radius: 50%; background: var(--text-muted);
      animation: rebond 1s infinite ease-in-out; }
    .points i:nth-child(2) { animation-delay: .15s; }
    .points i:nth-child(3) { animation-delay: .3s; }
    .suggestions { display: flex; flex-wrap: wrap; gap: 6px; padding: 0 var(--sp-4) var(--sp-2); }
    .suggestions button { padding: 5px 10px; font-size: var(--fs-xs); color: var(--c-royal);
      background: var(--c-royal-soft); border: 1px solid var(--border); border-radius: var(--r-pill); }
    .suggestions button:not(:disabled):hover { border-color: var(--c-royal); }
    form { display: flex; gap: var(--sp-2); padding: var(--sp-3); border-top: 1px solid var(--border);
      background: var(--surface); }
    input { flex: 1; min-width: 0; font: inherit; font-size: var(--fs-sm); padding: var(--sp-2) var(--sp-3);
      border: 1px solid var(--border-strong); border-radius: var(--r-sm);
      background: var(--surface-2); color: var(--text); }
    input:focus { outline: 2px solid var(--focus); outline-offset: -1px; }
    form button { padding: var(--sp-2) var(--sp-3); border-radius: var(--r-sm); }
    @keyframes apparition { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
    @keyframes rebond { 0%, 60%, 100% { transform: translateY(0); opacity: .45; } 30% { transform: translateY(-4px); opacity: 1; } }
  `,
})
export class ChatbotComponent {
  private http = inject(HttpClient);
  private auth = inject(AuthService);
  private readonly liste = viewChild<ElementRef<HTMLElement>>('liste');

  readonly ouvert = signal(false);
  readonly attente = signal(false);
  readonly messages = signal<Message[]>([
    { moi: false, texte: 'Bonjour ! Posez-moi vos questions sur TEK-UP, les certifications, la bourse ou vos demandes.' },
  ]);
  readonly suggestions = ['Bourse TEK-UP ?', 'Mes demandes', 'AZ-900 disponible ?'];
  saisie = '';

  constructor() {
    effect(() => {
      this.messages();
      this.attente();
      setTimeout(() => {
        const el = this.liste()?.nativeElement;
        if (el) el.scrollTop = el.scrollHeight;
      }, 0);
    });
  }

  questionRapide(question: string): void {
    this.saisie = question;
    this.envoyer();
  }

  async envoyer(): Promise<void> {
    const question = this.saisie.trim();
    if (!question || this.attente()) return;
    const historique = this.historique();
    this.saisie = '';
    this.ajouter(true, question);
    const index = this.messages().length;
    this.ajouter(false, '');
    this.attente.set(true);

    try {
      await this.diffuser(question, historique, index);
    } catch {
      try {
        const reponse = await new Promise<string>((resolve, reject) => {
          this.http.post<{ reponse: string }>(`${environment.apiUrl}/me/chatbot/`, { question, historique })
            .subscribe({ next: (r) => resolve(r.reponse), error: reject });
        });
        this.remplacer(index, reponse);
      } catch (e: any) {
        this.remplacer(index, e?.status === 429
          ? 'Trop de questions, patientez une minute.'
          : 'Erreur, réessayez plus tard.');
      }
    } finally {
      this.attente.set(false);
    }
  }

  private async diffuser(question: string, historique: Tour[], index: number): Promise<void> {
    const token = this.auth.accessToken();
    const reponse = await fetch(`${environment.apiUrl}/me/chatbot/stream/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ question, historique }),
    });
    if (reponse.status === 429) {
      this.remplacer(index, 'Trop de questions, patientez une minute.');
      return;
    }
    if (!reponse.ok || !reponse.body) throw new Error('Stream indisponible');
    const lecteur = reponse.body.getReader();
    const decodeur = new TextDecoder();
    while (true) {
      const { done, value } = await lecteur.read();
      if (done) break;
      const morceau = decodeur.decode(value, { stream: true });
      if (morceau) this.ajouterAu(index, morceau);
    }
    const fin = decodeur.decode();
    if (fin) this.ajouterAu(index, fin);
    if (!this.messages()[index]?.texte) throw new Error('Réponse vide');
  }

  private historique(): Tour[] {
    const liste = this.messages().slice(1);
    const tours: Tour[] = [];
    for (let i = 0; i + 1 < liste.length; i += 2) {
      if (liste[i].moi && !liste[i + 1].moi && liste[i + 1].texte) {
        tours.push({ question: liste[i].texte, reponse: liste[i + 1].texte });
      }
    }
    return tours.slice(-6);
  }

  private ajouter(moi: boolean, texte: string): void {
    this.messages.update((liste) => [...liste, { moi, texte }]);
  }

  private remplacer(index: number, texte: string): void {
    this.messages.update((liste) => liste.map((m, i) => i === index ? { ...m, texte } : m));
  }

  private ajouterAu(index: number, morceau: string): void {
    this.messages.update((liste) => liste.map((m, i) => i === index ? { ...m, texte: m.texte + morceau } : m));
  }
}
