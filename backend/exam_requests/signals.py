"""Déclenche automatiquement l'historique et les notifications sur changement réel."""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import DemandeExamen, HistoriqueStatutDemande


@receiver(pre_save, sender=DemandeExamen)
def capturer_etat_precedent(sender, instance, **kwargs):
    if instance.pk:
        instance._etat_precedent = DemandeExamen.objects.filter(pk=instance.pk).values(
            "statut", "commentaire_administration"
        ).first()
    else:
        instance._etat_precedent = None


@receiver(post_save, sender=DemandeExamen)
def notifier_changement_demande(sender, instance, created, **kwargs):
    if created:
        if instance.reference:
            from notifications.services import notifier_nouvelle_demande

            notifier_nouvelle_demande(instance)
        return
    precedent = getattr(instance, "_etat_precedent", None)
    if not precedent:
        return
    ancien_statut = precedent["statut"]
    ancien_commentaire = precedent["commentaire_administration"] or ""
    nouveau_commentaire = instance.commentaire_administration or ""
    statut_modifie = ancien_statut != instance.statut
    commentaire_modifie = ancien_commentaire != nouveau_commentaire
    if not statut_modifie and not commentaire_modifie:
        return

    commentaire = nouveau_commentaire if commentaire_modifie else None
    if statut_modifie:
        HistoriqueStatutDemande.objects.create(
            demande=instance,
            ancien_statut=ancien_statut,
            nouveau_statut=instance.statut,
            commentaire=commentaire,
        )

    from notifications.services import notifier_demande

    notifier_demande(instance, ancien_statut, instance.statut, commentaire=commentaire)
