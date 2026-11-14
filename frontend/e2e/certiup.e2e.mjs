// Certi-Up — test de bout en bout (Sprint 1 + Sprint 2) piloté par Playwright.
//
// Prérequis : backend (http://127.0.0.1:8000, base seedée) et frontend
// (http://127.0.0.1:4200) démarrés. Lancement :  node e2e/certiup.e2e.mjs
// Variables : E2E_BASE, E2E_ADMIN_PASSWORD, E2E_STUDENT_PASSWORD, E2E_SHOTS (dossier).
import fs from 'node:fs';
import { createRequire } from 'node:module';

// require() honours NODE_PATH (globally installed Playwright) or a local install.
const { chromium } = createRequire(import.meta.url)('playwright');

const BASE = process.env.E2E_BASE ?? 'http://127.0.0.1:4200';
const ADMIN = { email: 'admin@certiup.tn', password: process.env.E2E_ADMIN_PASSWORD ?? 'Admin12345!' };
const SHOTS = process.env.E2E_SHOTS ?? 'e2e/screenshots';
fs.mkdirSync(SHOTS, { recursive: true });

const results = [];
let lastPage = null; // screenshot target when a step fails
const consoleErrors = [];
async function step(us, name, fn) {
  const started = Date.now();
  try {
    await fn();
    results.push({ us, name, ok: true, ms: Date.now() - started });
    console.log(`  ✔ [${us}] ${name}`);
  } catch (e) {
    results.push({ us, name, ok: false, error: String(e).split('\n')[0] });
    if (lastPage) await lastPage.screenshot({ path: `${SHOTS}/ECHEC-${results.length}.png` }).catch(() => undefined);
    console.log(`  ✘ [${us}] ${name}\n      ${String(e).split('\n')[0]}`);
  }
}
const expect = (cond, msg) => { if (!cond) throw new Error(msg); };

async function newPage(browser, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, ...opts });
  const page = await ctx.newPage();
  lastPage = page;
  page.on('pageerror', (e) => consoleErrors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) consoleErrors.push(m.text()); });
  return { ctx, page };
}
async function login(page, email, password) {
  await page.goto(BASE + '/connexion');
  await page.fill('input[type=email]', email);
  await page.fill('input[formcontrolname=password]', password);
  await page.click('button[type=submit]');
  await page.waitForURL((u) => !u.pathname.startsWith('/connexion'), { timeout: 15000 });
}
/** Waits for a toast containing `text` (toasts replace each other with an animation). */
async function toastText(page, text = '') {
  const t = text ? page.locator('app-toast', { hasText: text }).last() : page.locator('app-toast').last();
  await t.waitFor({ timeout: 10000 });
  return (await t.innerText()).trim();
}
const dialog = (page) => page.locator('mat-dialog-container').last();
const shot = (page, name) => page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: false });

const browser = await chromium.launch();
const stamp = Date.now();
const student = { email: `e2e.${stamp}@certiup.tn`, password: 'MotDePasse#2026' };

console.log('Certi-Up E2E —', BASE);

// --------------------------------------------------------------- thème
{
  const { ctx, page } = await newPage(browser, { colorScheme: 'dark' });
  await step('UI', 'Thème système appliqué au premier lancement', async () => {
    await page.goto(BASE + '/connexion');
    expect((await page.getAttribute('html', 'data-theme')) === 'dark', 'thème sombre attendu');
  });
  await step('UI', 'Bascule clair/sombre et persistance après actualisation', async () => {
    await page.click('.theme-mini');
    expect((await page.getAttribute('html', 'data-theme')) === 'light', 'thème clair attendu');
    await page.reload();
    expect((await page.getAttribute('html', 'data-theme')) === 'light', 'le choix doit persister');
  });
  await ctx.close();
}

// ------------------------------------------------- US02 / US01 / US03
const { ctx: sctx, page } = await newPage(browser);
await step('US02', 'Inscription : validation en temps réel puis création du compte', async () => {
  await page.goto(BASE + '/inscription');
  await page.click('button[type=submit]');
  expect(await page.locator('mat-error').count() >= 3, 'erreurs de validation attendues');
  await page.fill('input[formcontrolname=first_name]', 'Lina');
  await page.fill('input[formcontrolname=last_name]', 'Testeuse');
  await page.fill('input[formcontrolname=email]', student.email);
  await page.fill('input[formcontrolname=password]', student.password);
  expect((await page.locator('.strength__label').innerText()).includes('excellente'), 'robustesse excellente attendue');
  await page.fill('input[formcontrolname=password_confirm]', student.password);
  await page.click('button[type=submit]');
  await dialog(page).waitFor();
  expect((await dialog(page).innerText()).includes('Bienvenue'), 'pop-up de bienvenue attendue');
  await shot(page, 'inscription-bienvenue');
  await dialog(page).locator('button', { hasText: 'Compléter mon profil' }).click();
  await page.waitForURL('**/profil');
});
await step('US02', 'Email unique (refus côté serveur)', async () => {
  const { ctx, page: p2 } = await newPage(browser);
  await p2.goto(BASE + '/inscription');
  await p2.fill('input[formcontrolname=first_name]', 'X');
  await p2.fill('input[formcontrolname=last_name]', 'Y');
  await p2.fill('input[formcontrolname=email]', student.email);
  await p2.fill('input[formcontrolname=password]', student.password);
  await p2.fill('input[formcontrolname=password_confirm]', student.password);
  await p2.click('button[type=submit]');
  await p2.locator('.dlg-error').waitFor();
  expect((await p2.locator('.dlg-error').innerText()).includes('existe déjà'), 'message email existant attendu');
  await ctx.close();
});
await step('US03', 'Profil : modification, validation et enregistrement', async () => {
  await page.click('button:has-text("Modifier le profil")');
  await page.click('mat-select[formcontrolname=niveau_etude]');
  await page.click('mat-option:has-text("Ingénieur 2")');
  await page.click('mat-select[formcontrolname=filiere]');
  await page.click('mat-option:has-text("Génie logiciel")');
  await page.click('.chip-toggle:has-text("Cloud")');
  await page.click('.chip-toggle:has-text("DevOps")');
  await page.fill('textarea[formcontrolname=objectifs_carriere]', 'Devenir ingénieur cloud et automatiser les infrastructures.');
  const skill = page.locator('input[placeholder*="Python"]');
  await skill.fill('Linux'); await skill.press('Enter');
  await page.click('button:has-text("Enregistrer")');
  expect((await toastText(page, 'Profil enregistré')).includes('Profil enregistré'), 'toast de succès attendu');
  expect((await page.locator('.badge.violet').count()) >= 2, 'centres d’intérêt affichés');
});
await step('US01', 'Déconnexion confirmée puis reconnexion (rôle étudiant)', async () => {
  await page.click('.sidebar .logout');
  await dialog(page).waitFor();
  await dialog(page).locator('button', { hasText: 'Se déconnecter' }).click();
  await page.waitForURL('**/connexion');
  await page.goto(BASE + '/planning');
  await page.waitForURL('**/connexion**');
  await login(page, student.email, student.password);
  expect(page.url().includes('/accueil'), 'redirection vers l’espace étudiant');
});
await step('US01', 'Route admin protégée pour un étudiant', async () => {
  await page.goto(BASE + '/admin/certifications');
  await page.waitForURL('**/accueil');
});

// ---------------------------------------------------------- US04 / US06
let detailUrl = '';
await step('US04', 'Catalogue : recherche, filtre de domaine et fiche détaillée', async () => {
  await page.goto(BASE + '/certifications');
  await page.waitForSelector('app-cert-card');
  const total = await page.locator('.results-bar strong').innerText();
  expect(Number(total) >= 100, `catalogue complet attendu (${total})`);
  await page.click('.domains .chip-toggle:has-text("Télécommunications")');
  await page.waitForFunction(() => document.querySelector('.results-bar strong')?.textContent === '9');
  await page.click('.domains .chip-toggle:has-text("Tous les domaines")');
  await page.fill('#q', 'AZ-900');
  await page.waitForFunction(() => document.querySelector('.results-bar strong')?.textContent === '1');
  await page.click('app-cert-card .cc__title a');
  await page.waitForSelector('.banner h1');
  detailUrl = page.url();
  expect((await page.locator('.banner h1').innerText()).includes('Azure Fundamentals'), 'fiche AZ-900');
});
await step('US04', 'Fiche : onglets, programme en accordéons, sources', async () => {
  await page.click('div[role=tab]:has-text("Programme")');
  await page.waitForSelector('mat-expansion-panel');
  expect(await page.locator('mat-expansion-panel').count() === 3, '3 modules officiels');
  await page.click('div[role=tab]:has-text("Examen")');
  expect((await page.locator('.exam').innerText()).includes('700 / 1000'), 'note de réussite officielle');
  expect((await page.locator('.sources').innerText()).includes('Catalogue TEK-UP'), 'source TEK-UP');
  await shot(page, 'fiche-az900');
});
await step('US06', 'Favoris : ajout animé, synchronisation et retrait', async () => {
  await page.click('.banner app-favorite-button button');
  expect((await toastText(page, 'ajoutée à vos favoris')).includes('ajoutée à vos favoris'), 'toast ajout');
  await page.goto(BASE + '/favoris');
  await page.waitForSelector('app-cert-card');
  expect(await page.locator('app-cert-card').count() === 1, '1 favori');
  expect((await page.locator('.nav-link__badge').innerText()).trim() === '1', 'compteur sidebar');
  await page.click('app-cert-card app-favorite-button button');
  await page.waitForSelector('app-empty-state');
  expect((await page.locator('app-empty-state').innerText()).includes('Explorer le catalogue'), 'état vide illustré');
  await page.goto(detailUrl);
  await page.click('.banner app-favorite-button button');
  await toastText(page);
});

// ------------------------------------------------- US08 / US09 / US10 / US12
await step('US08', 'Recommandations calculées pour le profil', async () => {
  await page.goto(BASE + '/recommandations');
  await page.waitForSelector('.reco');
  const first = await page.locator('.reco').first().innerText();
  expect(/\d+%/.test(first.replace(/\s/g, '')), 'score affiché');
  await page.locator('.reco').first().locator('button:has-text("Comprendre le score")').click();
  await page.waitForSelector('.breakdown .bd');
  expect(await page.locator('.bd').count() === 7, '7 composantes expliquées');
  await shot(page, 'recommandations');
});
await step('US09/US10/US12', 'Commencer AZ-900 : disponibilités, parcours et planning généré', async () => {
  await page.goto(detailUrl);
  await page.click('button:has-text("Commencer cette certification")');
  const d = dialog(page);
  await d.waitFor();
  await d.locator('button:has-text("Commencer et générer")').waitFor();
  await d.locator('button:has-text("Commencer et générer")').click();
  expect((await d.innerText()).includes('au moins un jour'), 'validation des jours');
  for (const day of ['Lundi', 'Mercredi', 'Samedi']) await d.locator('.day__toggle', { hasText: day }).click();
  await d.locator('input[type=number]').fill('18');
  await shot(page, 'pop-up-commencer');
  await d.locator('button:has-text("Commencer et générer")').click();
  await d.locator('text=planning de révision personnalisé est prêt').waitFor({ timeout: 15000 });
  await d.locator('button:has-text("Afficher mon planning")').click();
  await page.waitForSelector('.wday');
  expect(await page.locator('.task').count() > 0, 'tâches planifiées');
});
await step('US11/US13', 'Planning : cocher une tâche met à jour la progression', async () => {
  const before = await page.locator('.st.ok strong').innerText();
  await page.locator('.task:not(.done) .check').first().click();
  expect((await toastText(page, 'Tâche terminée')).includes('Tâche terminée'), 'feedback visuel');
  await page.waitForFunction((b) => document.querySelector('.st.ok strong')?.textContent !== b, before);
  await page.click('mat-button-toggle:has-text("Chronologie")');
  await page.waitForSelector('.timeline');
  await shot(page, 'planning-chronologie');
});
await step('US11', 'Planning : détail d’une tâche dans une pop-up', async () => {
  await page.locator('.task__body').nth(1).click();
  await dialog(page).waitFor();
  expect((await dialog(page).innerText()).includes('Durée estimée'), 'détail de tâche');
  await dialog(page).locator('button:has-text("Marquer en cours")').click();
  await toastText(page);
});
await step('US12', 'Adaptation confirmée : nouvelle version, historique conservé', async () => {
  await page.click('button:has-text("Adapter")');
  await dialog(page).waitFor();
  await dialog(page).locator('button:has-text("Adapter le planning")').click();
  expect((await toastText(page, 'Planning adapté')).includes('Planning adapté'), 'toast adaptation');
  await page.waitForSelector('text=Version 2');
  expect(await page.locator('mat-expansion-panel.history').count() === 1, 'historique des versions');
});
await step('US10', 'Modifier ses disponibilités depuis Mon parcours', async () => {
  await page.goto(BASE + '/parcours');
  await page.waitForSelector('.item');
  await page.click('.item button[aria-label="Plus d\'actions"]');
  await page.click('button:has-text("Modifier mes disponibilités")');
  const d = dialog(page);
  await d.locator('.day__toggle', { hasText: 'Dimanche' }).click();
  await d.locator('button:has-text("Enregistrer")').click();
  expect((await toastText(page, 'Disponibilités enregistrées')).includes('Disponibilités enregistrées'), 'toast disponibilités');
});

// --------------------------------------------------------------------- US14
await step('US14', 'Examen blanc : consignes, chronomètre, navigation, soumission et correction', async () => {
  await page.goto(BASE + '/examens');
  await page.waitForSelector('.exam');
  await page.locator('.exam', { hasText: 'AZ-900' }).locator('button:has-text("Commencer")').click();
  const d = dialog(page);
  await d.locator('mat-checkbox').click();
  await d.locator('button:has-text("Démarrer")').click();
  await page.waitForSelector('.clock');
  const clock1 = await page.locator('.clock').innerText();
  await page.waitForTimeout(1300);
  expect(clock1 !== (await page.locator('.clock').innerText()), 'le chronomètre décompte');
  expect(!(await page.content()).includes('est_correcte'), 'aucune bonne réponse exposée');
  await page.locator('.option').first().click();
  await page.click('button:has-text("Question suivante")');
  await page.locator('.option').nth(1).click();
  await page.click('button:has-text("Question précédente")');
  expect(await page.locator('.option.on').count() === 1, 'réponse conservée en naviguant');
  await shot(page, 'examen-passage');
  await page.locator('.qnav button:has-text("Terminer")').click();
  await dialog(page).locator('button:has-text("Soumettre")').click();
  await page.waitForSelector('.result');
  expect((await page.locator('.result').innerText()).includes('/ 10'), 'score sur 10 calculé par le serveur');
  expect(await page.locator('.corr').count() === 10, 'correction détaillée');
  await shot(page, 'examen-correction');
});

// ---------------------------------------------------------------- US16/US15
await step('US16/US15', 'Demande de passage : formulaire, confirmation, référence et suivi', async () => {
  await page.goto(BASE + '/demandes');
  await page.click('button:has-text("Nouvelle demande")');
  const d = dialog(page);
  await d.locator('.choice').first().waitFor();
  await d.locator('.choice').first().click();
  await d.locator('textarea').fill('Session du matin si possible.');
  await d.locator('button:has-text("Continuer")').click();
  await d.locator('button:has-text("Confirmer et envoyer")').click();
  await d.locator('.ref').waitFor();
  const ref = await d.locator('.ref').innerText();
  expect(/^DEM-\d{4}-\d{5}$/.test(ref.trim()), `référence attendue (${ref})`);
  await d.locator('button:has-text("Fermer")').click();
  await page.waitForSelector(`.req:has-text("${ref.trim()}")`);
  expect((await page.locator('.req').first().innerText()).includes('Soumise'), 'statut réel « Soumise »');
});

// ------------------------------------------------------------------- mobile
await step('UI', 'Mobile : drawer de navigation et fermeture après navigation', async () => {
  const { ctx, page: m } = await newPage(browser, { viewport: { width: 390, height: 844 } });
  await login(m, student.email, student.password);
  await m.click('button[aria-label="Ouvrir le menu"]');
  await m.waitForSelector('.shell.drawer-open');
  await m.click('.sidebar .nav-link:has-text("Mon planning")');
  await m.waitForURL('**/planning/**');
  await m.waitForFunction(() => !document.querySelector('.shell.drawer-open'));
  const overflow = await m.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  expect(!overflow, 'pas de débordement horizontal');
  await shot(m, 'mobile-planning');
  await ctx.close();
});
await sctx.close();

// --------------------------------------------------------------- admin US05/US07
{
  const { ctx, page: a } = await newPage(browser);
  await step('US05', 'Admin : création d’une certification (pop-up)', async () => {
    await login(a, ADMIN.email, ADMIN.password);
    expect(a.url().includes('/admin'), 'redirection espace admin');
    await a.goto(BASE + '/admin/certifications');
    await a.click('button:has-text("Ajouter une certification")');
    const d = dialog(a);
    await d.locator('input[formcontrolname=code]').fill(`E2E-${stamp}`);
    await d.locator('input[formcontrolname=nom]').fill('Certification de test E2E');
    await d.locator('input[formcontrolname=fournisseur]').fill('Fournisseur E2E');
    await d.locator('div[role=tab]:has-text("Présentation")').click();
    await d.locator('textarea[formcontrolname=description]').fill('Fiche créée par le test de bout en bout.');
    await d.locator('button:has-text("Ajouter la certification")').click();
    expect((await toastText(a, 'Certification ajoutée')).includes('Certification ajoutée'), 'toast création');
  });
  await step('US05', 'Admin : module et chapitre ajoutés au programme', async () => {
    await a.fill('#as', `E2E-${stamp}`);
    await a.waitForSelector(`tr:has-text("E2E-${stamp}")`);
    await a.locator('tr', { hasText: `E2E-${stamp}` }).locator('a[aria-label="Programme"]').click();
    await a.click('button:has-text("Ajouter un module")');
    await dialog(a).locator('input[formcontrolname=titre]').fill('Module E2E');
    await dialog(a).locator('button:has-text("Enregistrer")').click();
    await toastText(a);
    await a.click('button:has-text("Ajouter un chapitre")');
    await dialog(a).locator('input[formcontrolname=titre]').fill('Chapitre E2E');
    await dialog(a).locator('textarea[formcontrolname=contenu]').fill('Point 1\nPoint 2');
    await dialog(a).locator('button:has-text("Enregistrer")').click();
    await toastText(a);
    await a.waitForSelector('text=1. Chapitre E2E');
  });
  await step('US05', 'Admin : désactivation confirmée', async () => {
    await a.goto(BASE + '/admin/certifications');
    await a.fill('#as', `E2E-${stamp}`);
    await a.waitForSelector(`tr:has-text("E2E-${stamp}")`);
    await a.locator('tr', { hasText: `E2E-${stamp}` }).locator('button[aria-label="Désactiver"]').click();
    await dialog(a).locator('button:has-text("Désactiver")').click();
    expect((await toastText(a, 'désactivée')).includes('désactivée'), 'toast désactivation');
  });
  await step('US07', 'Admin : examen blanc (FormArray) créé avec validation', async () => {
    await a.goto(BASE + '/admin/examens-blancs/nouveau');
    await a.waitForSelector('mat-select[formcontrolname=certification_id]');
    await a.click('button[type=submit]');
    await a.waitForSelector('.dlg-error');
    await a.click('mat-select[formcontrolname=certification_id]');
    await a.locator('mat-option', { hasText: 'PCAP' }).first().click();
    await a.fill('input[formcontrolname=titre]', `Examen E2E ${stamp}`);
    await a.fill('textarea[formcontrolname=texte]', 'Que renvoie len([1, 2, 3]) ?');
    await a.fill('input[formcontrolname=theme]', 'Collections');
    const opts = a.locator('.opt input[formcontrolname=texte]');
    await opts.nth(0).fill('3');
    await opts.nth(1).fill('2');
    await a.click('button:has-text("Ajouter une option")');
    await a.locator('.opt input[formcontrolname=texte]').nth(2).fill('1');
    await a.click('button:has-text("Ajouter une question")');
    const q2 = a.locator('.q').nth(1);
    await q2.locator('textarea[formcontrolname=texte]').fill('Quel mot-clé définit une fonction ?');
    await q2.locator('input[formcontrolname=theme]').fill('Fonctions');
    await q2.locator('.opt input[formcontrolname=texte]').nth(0).fill('def');
    await q2.locator('.opt input[formcontrolname=texte]').nth(1).fill('func');
    await a.locator('.q').nth(1).locator('button[aria-label="Monter la question"]').click();
    await a.click('button:has-text("Créer l\'examen")');
    expect((await toastText(a, 'Examen blanc créé')).includes('Examen blanc créé'), 'toast création examen');
    await a.waitForURL(/examens-blancs\/\d+$/);
    expect((await a.locator('.q').first().locator('textarea').inputValue()).includes('mot-clé'), 'ordre des questions conservé');
  });
  await ctx.close();
}

// --------------------------------------------------------- thème après reconnexion
{
  const { ctx, page: t } = await newPage(browser);
  await step('UI', 'Thème conservé après déconnexion et reconnexion', async () => {
    await login(t, ADMIN.email, ADMIN.password);
    await t.click('.theme-btn');
    const chosen = await t.getAttribute('html', 'data-theme');
    await t.click('.sidebar .logout');
    await dialog(t).locator('button:has-text("Se déconnecter")').click();
    await t.waitForURL('**/connexion');
    await login(t, ADMIN.email, ADMIN.password);
    expect((await t.getAttribute('html', 'data-theme')) === chosen, 'thème conservé');
    await t.click('.theme-btn');
  });
  await ctx.close();
}

await browser.close();
const passed = results.filter((r) => r.ok).length;
const report = { date: new Date().toISOString(), base: BASE, passed, failed: results.length - passed, results, consoleErrors: [...new Set(consoleErrors)] };
fs.writeFileSync('e2e/e2e-report.json', JSON.stringify(report, null, 2));
console.log(`\n${passed}/${results.length} scénarios réussis. Erreurs console : ${report.consoleErrors.length}`);
process.exit(passed === results.length ? 0 : 1);
