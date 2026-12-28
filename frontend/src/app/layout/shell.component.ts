import { ChangeDetectionStrategy, Component, DestroyRef, HostListener, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatMenuModule, MatMenuTrigger } from '@angular/material/menu';
import { MatTooltipModule } from '@angular/material/tooltip';
import { ActivatedRoute, NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';

import { ChatbotComponent } from '../chatbot/chatbot.component';
import { CanalDiscussion, Notification } from '../core/models/models';
import { DiscussionService, FavoritesService, NotificationsService } from '../core/services/api.services';
import { AuthService } from '../core/services/auth.service';
import { DialogService } from '../core/services/dialog.service';
import { ThemeService } from '../core/services/theme.service';
import { apiError } from '../core/utils/format';
import { AvatarComponent } from '../shared/components/avatar.component';
import { LogoComponent } from '../shared/components/logo.component';
import { FrDatePipe } from '../shared/pipes/format.pipes';
import {
  NOTIFICATION_ICONS,
  NOTIFICATION_TONES,
  NotificationDetailComponent,
} from '../notifications/notification-detail.component';

interface NavItem { label: string; icon: string; link: string; exact?: boolean; badge?: () => number | null; badgeLabel?: string }
interface Crumb { label: string; link?: string }

@Component({
  selector: 'app-shell',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, MatMenuModule, MatTooltipModule, MatButtonModule,
            FormsModule, LogoComponent, AvatarComponent, FrDatePipe, ChatbotComponent],
  templateUrl: './shell.component.html',
  styleUrl: './shell.component.scss',
})
export class ShellComponent {
  readonly auth = inject(AuthService);
  readonly theme = inject(ThemeService);
  private favorites = inject(FavoritesService);
  readonly notifications = inject(NotificationsService);
  private discussions = inject(DiscussionService);
  private dialog = inject(DialogService);
  private router = inject(Router);
  private route = inject(ActivatedRoute);

  readonly collapsed = signal(this.readCollapsed());
  readonly drawerOpen = signal(false);
  readonly crumbs = signal<Crumb[]>([]);
  readonly title = signal('');
  readonly preview = signal<Notification[]>([]);
  readonly previewLoading = signal(false);
  readonly previewError = signal('');
  readonly previewNotifications = computed(() => this.preview().slice(0, 6));
  readonly channels = signal<CanalDiscussion[]>([]);
  readonly channelsLoading = signal(false);
  readonly channelsError = signal('');
  readonly previewChannels = computed(() => this.channels().slice(0, 6));
  readonly icons = NOTIFICATION_ICONS;
  readonly tones = NOTIFICATION_TONES;
  search = '';

  private readonly studentNav: NavItem[] = [
    { label: 'Tableau de bord', icon: 'dashboard', link: '/tableau-de-bord', exact: true },
    { label: 'Accueil', icon: 'home', link: '/accueil', exact: true },
    { label: 'Mon profil', icon: 'person', link: '/profil' },
    { label: 'Catalogue', icon: 'library_books', link: '/certifications' },
    { label: 'Mes favoris', icon: 'favorite', link: '/favoris', badge: () => this.favorites.count() },
    { label: 'Mes recommandations', icon: 'auto_awesome', link: '/recommandations' },
    { label: 'Mon parcours', icon: 'route', link: '/parcours' },
    { label: 'Mon planning', icon: 'calendar_month', link: '/planning' },
    { label: 'Mes examens blancs', icon: 'quiz', link: '/examens' },
    { label: "Mes demandes d'examen", icon: 'outgoing_mail', link: '/demandes' },
    { label: 'Mes résultats', icon: 'verified', link: '/resultats' },
    { label: 'Notifications', icon: 'notifications', link: '/notifications',
      badge: () => this.notifications.unreadCount(), badgeLabel: 'notifications non lues' },
  ];
  private readonly adminNav: NavItem[] = [
    { label: 'Accueil', icon: 'space_dashboard', link: '/admin', exact: true },
    { label: 'Certifications', icon: 'workspace_premium', link: '/admin/certifications' },
    { label: 'Examens blancs', icon: 'quiz', link: '/admin/examens-blancs' },
    { label: "Demandes d'examen", icon: 'fact_check', link: '/admin/demandes' },
    { label: 'Résultats déclarés', icon: 'verified_user', link: '/admin/resultats' },
    { label: 'Notifications', icon: 'notifications', link: '/notifications',
      badge: () => this.notifications.unreadCount(), badgeLabel: 'notifications non lues' },
    { label: 'Mon profil', icon: 'person', link: '/profil' },
  ];
  readonly nav = computed(() => (this.auth.isAdmin() ? this.adminNav : this.studentNav));

  constructor() {
    const destroyRef = inject(DestroyRef);
    this.router.events.pipe(filter((e) => e instanceof NavigationEnd), takeUntilDestroyed(destroyRef)).subscribe(() => {
      this.drawerOpen.set(false);
      this.updateCrumbs();
      this.refreshNotifications();
      document.getElementById('main')?.focus({ preventScroll: true });
    });
    this.updateCrumbs();
    if (this.auth.isStudent()) this.favorites.list().subscribe({ error: () => undefined });
    this.refreshNotifications();
  }

  private refreshNotifications(): void {
    this.notifications.count().subscribe({ error: () => undefined });
  }

  loadNotificationPreview(): void {
    this.previewLoading.set(true);
    this.previewError.set('');
    this.notifications.list().subscribe({
      next: (r) => {
        this.preview.set(r.results);
        this.previewLoading.set(false);
      },
      error: (e) => {
        this.previewError.set(apiError(e, 'Chargement des notifications impossible.'));
        this.previewLoading.set(false);
      },
    });
  }

  openNotification(n: Notification, trigger: MatMenuTrigger): void {
    trigger.closeMenu();
    if (!n.lue) {
      this.notifications.adjustUnreadCount(-1);
      this.preview.update((list) => list.map((item) => item.id === n.id ? { ...item, lue: true } : item));
      this.notifications.markRead(n.id).subscribe({ error: () => undefined });
    }
    this.dialog.open(NotificationDetailComponent, n, { width: '520px' });
  }

  loadChannelsPreview(): void {
    this.channelsLoading.set(true);
    this.channelsError.set('');
    this.discussions.channels().subscribe({
      next: (r) => { this.channels.set(r.results); this.channelsLoading.set(false); },
      error: (e) => { this.channelsError.set(apiError(e, 'Chargement des discussions impossible.')); this.channelsLoading.set(false); },
    });
  }

  openChannel(c: CanalDiscussion, trigger: MatMenuTrigger): void {
    trigger.closeMenu();
    this.router.navigate(['/certifications', c.certification.id], { queryParams: { tab: 'discussion' } });
  }

  channelPreview(c: CanalDiscussion): string {
    const m = c.last_message;
    if (!m) return 'Aucun message pour le moment.';
    const who = m.est_moi ? 'Vous' : m.auteur_nom;
    return `${who} : ${m.contenu}`;
  }

  private readCollapsed(): boolean {
    try { return localStorage.getItem('certiup_sidebar') === 'collapsed'; } catch { return false; }
  }

  toggleCollapse(): void {
    this.collapsed.update((v) => !v);
    try { localStorage.setItem('certiup_sidebar', this.collapsed() ? 'collapsed' : 'open'); } catch { /* ignore */ }
  }

  private updateCrumbs(): void {
    let snap = this.route.snapshot;
    const crumbs: Crumb[] = [];
    while (snap.firstChild) {
      snap = snap.firstChild;
      const parent = snap.data['parent'] as Crumb | undefined;
      if (parent && !crumbs.some((c) => c.label === parent.label)) crumbs.push(parent);
      const t = snap.data['title'] as string | undefined;
      if (t && !crumbs.some((c) => c.label === t)) crumbs.push({ label: t });
    }
    this.crumbs.set(crumbs);
    this.title.set(crumbs.at(-1)?.label ?? '');
  }

  submitSearch(): void {
    const q = this.search.trim();
    const base = this.auth.isAdmin() ? '/admin/certifications' : '/certifications';
    this.router.navigate([base], { queryParams: q ? { q } : {} });
    this.search = '';
  }

  logout(): void {
    this.dialog.confirm({
      title: 'Se déconnecter ?',
      message: 'Vous devrez saisir à nouveau votre email et votre mot de passe. Votre thème est conservé.',
      icon: 'logout', tone: 'warning', confirmLabel: 'Se déconnecter',
    }).subscribe((ok) => {
      if (ok) {
        this.notifications.setUnreadCount(0);
        this.auth.logout();
      }
    });
  }

  @HostListener('document:keydown.escape')
  closeDrawer(): void { this.drawerOpen.set(false); }
}
