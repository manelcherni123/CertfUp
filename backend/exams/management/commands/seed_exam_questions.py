"""Ensure every demo mock exam contains at least 20 quality questions.

Context
-------
The original ``seed_demo`` command only shipped 5 questions per mock exam and
skipped question creation as soon as an exam already had questions. The 5
question "limit" therefore came from the seed data, not from the database
schema, the API, the frontend or any hardcoded constant.

This command tops every demo mock exam up to at least 20 questions (25 when the
question bank allows it). It is **idempotent**: a question is only inserted when
its text is not already present in the exam, so it can be run any number of
times without creating duplicates.

Usage
-----
    python manage.py seed_exam_questions
    python manage.py seed_exam_questions --min 20 --dry-run
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Certification
from exams.models import MockExam, Option, Question


def _normalise(text):
    """Collapse whitespace and lowercase so near-identical texts match."""
    return " ".join(text.split()).strip().lower()


# ---------------------------------------------------------------------------
# Question banks
# ---------------------------------------------------------------------------
# One entry per certification code that owns a demo mock exam. Each question has
# a theme, an educational explanation, and exactly four options of which exactly
# one is correct. The first five questions of each bank intentionally mirror the
# questions created by ``seed_demo`` (same text) so they are detected as already
# present and never duplicated.
QUESTION_BANKS = {
    "AZ-900": [
        {
            "texte": "Quel modèle de service cloud fournit des applications prêtes à l'emploi au client ?",
            "theme": "Modèles de service cloud",
            "explication": "Le SaaS met à disposition des applications complètes sans gestion de l'infrastructure sous-jacente.",
            "options": [
                {"texte": "SaaS", "est_correcte": True},
                {"texte": "IaaS", "est_correcte": False},
                {"texte": "PaaS", "est_correcte": False},
                {"texte": "On-premise", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle responsabilité est TOUJOURS partagée entre le cloud provider et le client ?",
            "theme": "Responsabilité partagée",
            "explication": "La sécurité et la conformité sont toujours partagées, quel que soit le modèle de service.",
            "options": [
                {"texte": "La sécurité et la conformité", "est_correcte": True},
                {"texte": "Le contrôle d'accès physique aux datacenters", "est_correcte": False},
                {"texte": "La gestion des patching des OS", "est_correcte": False},
                {"texte": "La maintenance du matériel", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service Azure fournit un réseau privé entre les ressources Azure ?",
            "theme": "Réseau Azure",
            "explication": "Le réseau virtuel (VNet) isole et interconnecte les ressources dans le cloud Azure.",
            "options": [
                {"texte": "Azure Virtual Network", "est_correcte": True},
                {"texte": "Azure Blob Storage", "est_correcte": False},
                {"texte": "Azure DevOps", "est_correcte": False},
                {"texte": "Azure Monitor", "est_correcte": False},
            ],
        },
        {
            "texte": "Un SLA de 99,9 % autorise quel temps d'arrêt mensuel maximum ?",
            "theme": "Fiabilité et SLA",
            "explication": "99,9 % de disponibilité correspond à environ 8,77 heures d'indisponibilité par mois.",
            "options": [
                {"texte": "Environ 8,77 heures", "est_correcte": True},
                {"texte": "Environ 43 minutes", "est_correcte": False},
                {"texte": "Environ 30 secondes", "est_correcte": False},
                {"texte": "Environ 7 jours", "est_correcte": False},
            ],
        },
        {
            "texte": "Que permet la mise en place d'une ressource Azure dans une région différente ?",
            "theme": "Géographie Azure",
            "explication": "Choisir une région proche des utilisateurs réduit la latence et améliore la résilience aux pannes régionales.",
            "options": [
                {"texte": "Réduire la latence pour les utilisateurs proches", "est_correcte": True},
                {"texte": "Supprimer tous les coûts de stockage", "est_correcte": False},
                {"texte": "Crypter automatiquement toutes les données", "est_correcte": False},
                {"texte": "Éviter tout paiement de la ressource", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel modèle de déploiement cloud combine une infrastructure sur site et des services cloud publics ?",
            "theme": "Modèles de déploiement",
            "explication": "Le cloud hybride relie un environnement sur site à des services cloud publics, souvent pour la conformité ou la continuité.",
            "options": [
                {"texte": "Le cloud hybride", "est_correcte": True},
                {"texte": "Le cloud public", "est_correcte": False},
                {"texte": "Le cloud privé", "est_correcte": False},
                {"texte": "Le cloud communautaire", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel avantage du cloud consiste à payer uniquement les ressources réellement consommées ?",
            "theme": "Économie du cloud",
            "explication": "Le paiement à l'usage (OpEx) remplace les investissements matériels initiaux (CapEx) et évite la surcapacité.",
            "options": [
                {"texte": "Le paiement à l'usage (OpEx)", "est_correcte": True},
                {"texte": "L'achat de matériel (CapEx)", "est_correcte": False},
                {"texte": "Les licences perpétuelles", "est_correcte": False},
                {"texte": "La réservation obligatoire de serveurs", "est_correcte": False},
            ],
        },
        {
            "texte": "Qu'est-ce que l'élasticité dans le cloud ?",
            "theme": "Concepts cloud",
            "explication": "L'élasticité permet d'augmenter ou de réduire automatiquement les ressources selon la demande.",
            "options": [
                {"texte": "La capacité à ajuster automatiquement les ressources selon la demande", "est_correcte": True},
                {"texte": "La duplication manuelle de serveurs", "est_correcte": False},
                {"texte": "La suppression des sauvegardes", "est_correcte": False},
                {"texte": "Le blocage du trafic réseau", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service Azure exécute du code à la demande sans que vous gériez de serveur ?",
            "theme": "Calcul serverless",
            "explication": "Azure Functions est un service serverless : le code s'exécute à la demande et la facturation dépend des exécutions.",
            "options": [
                {"texte": "Azure Functions", "est_correcte": True},
                {"texte": "Azure Virtual Machines", "est_correcte": False},
                {"texte": "Azure Blob Storage", "est_correcte": False},
                {"texte": "Azure DNS", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service Azure héberge des applications web sans gérer l'infrastructure sous-jacente ?",
            "theme": "Services applicatifs",
            "explication": "Azure App Service est une plateforme managée pour héberger des applications web et des API.",
            "options": [
                {"texte": "Azure App Service", "est_correcte": True},
                {"texte": "Azure SQL Database", "est_correcte": False},
                {"texte": "Azure Load Balancer", "est_correcte": False},
                {"texte": "Azure Key Vault", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle option de redondance de stockage Azure réplique les données entre trois zones de disponibilité d'une même région ?",
            "theme": "Stockage Azure",
            "explication": "Le ZRS (Zone-Redundant Storage) réplique les données de façon synchrone dans trois zones de disponibilité.",
            "options": [
                {"texte": "ZRS (Zone-Redundant Storage)", "est_correcte": True},
                {"texte": "LRS (Locally-Redundant Storage)", "est_correcte": False},
                {"texte": "GRS (Geo-Redundant Storage)", "est_correcte": False},
                {"texte": "RA-GRS (Read-Access Geo-Redundant Storage)", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service Azure propose une base de données NoSQL distribuée à l'échelle mondiale ?",
            "theme": "Bases de données Azure",
            "explication": "Azure Cosmos DB est une base NoSQL multi-modèle, distribuée mondialement avec une faible latence.",
            "options": [
                {"texte": "Azure Cosmos DB", "est_correcte": True},
                {"texte": "Azure SQL Database", "est_correcte": False},
                {"texte": "Azure Database for MySQL", "est_correcte": False},
                {"texte": "Azure Synapse Analytics", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service Azure gère les identités et l'authentification des utilisateurs ?",
            "theme": "Identité et accès",
            "explication": "Microsoft Entra ID (anciennement Azure AD) fournit l'authentification, le SSO et la gestion des identités.",
            "options": [
                {"texte": "Microsoft Entra ID", "est_correcte": True},
                {"texte": "Azure Policy", "est_correcte": False},
                {"texte": "Azure Monitor", "est_correcte": False},
                {"texte": "Azure Firewall", "est_correcte": False},
            ],
        },
        {
            "texte": "À quoi sert l'authentification multifacteur (MFA) ?",
            "theme": "Sécurité et identité",
            "explication": "La MFA ajoute une seconde preuve d'identité, ce qui réduit fortement le risque d'accès non autorisé.",
            "options": [
                {"texte": "À exiger une preuve d'identité supplémentaire au-delà du mot de passe", "est_correcte": True},
                {"texte": "À chiffrer les disques des machines virtuelles", "est_correcte": False},
                {"texte": "À remplacer totalement les mots de passe", "est_correcte": False},
                {"texte": "À bloquer les connexions sortantes du réseau", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel outil Azure applique des règles de conformité et de gouvernance aux ressources ?",
            "theme": "Gouvernance",
            "explication": "Azure Policy évalue et applique des règles pour garantir la conformité des ressources.",
            "options": [
                {"texte": "Azure Policy", "est_correcte": True},
                {"texte": "Azure RBAC", "est_correcte": False},
                {"texte": "Azure Advisor", "est_correcte": False},
                {"texte": "Azure Service Health", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel mécanisme Azure contrôle les autorisations d'accès aux ressources selon le rôle attribué ?",
            "theme": "Gouvernance",
            "explication": "Le contrôle d'accès basé sur les rôles (RBAC) attribue des permissions précises à des utilisateurs ou groupes.",
            "options": [
                {"texte": "Azure RBAC (contrôle d'accès basé sur les rôles)", "est_correcte": True},
                {"texte": "Azure Policy", "est_correcte": False},
                {"texte": "Azure Firewall", "est_correcte": False},
                {"texte": "Azure Sentinel", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel outil permet d'estimer le coût mensuel d'une architecture Azure avant son déploiement ?",
            "theme": "Gestion des coûts",
            "explication": "Le Calculateur de prix Azure estime les coûts des services Azure que vous prévoyez d'utiliser.",
            "options": [
                {"texte": "Le Calculateur de prix Azure", "est_correcte": True},
                {"texte": "Le calculateur de coût total de possession (TCO)", "est_correcte": False},
                {"texte": "Azure Cost Management", "est_correcte": False},
                {"texte": "Azure Advisor", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service Azure collecte les métriques et les journaux pour surveiller les ressources ?",
            "theme": "Surveillance",
            "explication": "Azure Monitor centralise les métriques, journaux et alertes des ressources Azure.",
            "options": [
                {"texte": "Azure Monitor", "est_correcte": True},
                {"texte": "Azure Policy", "est_correcte": False},
                {"texte": "Microsoft Entra ID", "est_correcte": False},
                {"texte": "Azure Bastion", "est_correcte": False},
            ],
        },
        {
            "texte": "Qu'est-ce qu'une zone de disponibilité Azure ?",
            "theme": "Architecture et résilience",
            "explication": "Une zone de disponibilité regroupe un ou plusieurs datacenters physiquement séparés au sein d'une région.",
            "options": [
                {"texte": "Un ou plusieurs datacenters physiquement séparés dans une région", "est_correcte": True},
                {"texte": "Un abonnement Azure dédié", "est_correcte": False},
                {"texte": "Un groupe de ressources logique", "est_correcte": False},
                {"texte": "Un point de présence CDN", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel composant Azure regroupe des ressources partageant un même cycle de vie et une même gestion ?",
            "theme": "Organisation des ressources",
            "explication": "Le groupe de ressources est un conteneur logique qui rassemble des ressources liées pour les gérer ensemble.",
            "options": [
                {"texte": "Le groupe de ressources (Resource Group)", "est_correcte": True},
                {"texte": "L'abonnement (Subscription)", "est_correcte": False},
                {"texte": "Le groupe d'administration (Management Group)", "est_correcte": False},
                {"texte": "La région (Region)", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service réseau Azure répartit le trafic entrant entre plusieurs machines virtuelles ?",
            "theme": "Réseau Azure",
            "explication": "Azure Load Balancer distribue le trafic sur plusieurs instances pour améliorer la disponibilité et les performances.",
            "options": [
                {"texte": "Azure Load Balancer", "est_correcte": True},
                {"texte": "Azure DNS", "est_correcte": False},
                {"texte": "Azure VPN Gateway", "est_correcte": False},
                {"texte": "Azure ExpressRoute", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service Azure établit une connexion privée dédiée entre un réseau d'entreprise et Azure ?",
            "theme": "Réseau Azure",
            "explication": "Azure ExpressRoute offre une connexion privée, dédiée et plus fiable que le réseau public.",
            "options": [
                {"texte": "Azure ExpressRoute", "est_correcte": True},
                {"texte": "Azure VPN Gateway", "est_correcte": False},
                {"texte": "Le peering de réseaux virtuels (VNet peering)", "est_correcte": False},
                {"texte": "Azure Front Door", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle est la différence entre le scale up (vertical) et le scale out (horizontal) ?",
            "theme": "Scalabilité",
            "explication": "Le scale up augmente la puissance d'une ressource ; le scale out ajoute des instances pour répartir la charge.",
            "options": [
                {"texte": "Le scale up renforce une ressource, le scale out ajoute des instances", "est_correcte": True},
                {"texte": "Le scale up ajoute des instances, le scale out renforce une ressource", "est_correcte": False},
                {"texte": "Les deux suppriment des ressources", "est_correcte": False},
                {"texte": "Les deux réduisent la disponibilité", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service Azure fournit des recommandations pour optimiser coûts, fiabilité, sécurité et performance ?",
            "theme": "Optimisation",
            "explication": "Azure Advisor analyse la configuration et propose des recommandations personnalisées.",
            "options": [
                {"texte": "Azure Advisor", "est_correcte": True},
                {"texte": "Azure Policy", "est_correcte": False},
                {"texte": "Azure Monitor", "est_correcte": False},
                {"texte": "Azure Service Health", "est_correcte": False},
            ],
        },
        {
            "texte": "Que signifie le principe du moindre privilège ?",
            "theme": "Sécurité",
            "explication": "Le moindre privilège consiste à n'accorder que les permissions strictement nécessaires à une tâche.",
            "options": [
                {"texte": "Accorder uniquement les permissions nécessaires à la tâche", "est_correcte": True},
                {"texte": "Donner un accès administrateur à tous les utilisateurs", "est_correcte": False},
                {"texte": "Partager un compte unique pour toute l'équipe", "est_correcte": False},
                {"texte": "Désactiver l'authentification", "est_correcte": False},
            ],
        },
    ],
    "AWS-CCP": [
        {
            "texte": "Quel modèle de responsabilité AWS couvre les briques physiques des datacenters ?",
            "theme": "Responsabilité partagée",
            "explication": "AWS est responsable de la sécurité du cloud : matériel, réseau et bâtiments.",
            "options": [
                {"texte": "La sécurité DU cloud, gérée par AWS", "est_correcte": True},
                {"texte": "La sécurité DANS le cloud, gérée par le client", "est_correcte": False},
                {"texte": "La gestion des OS des EC2", "est_correcte": False},
                {"texte": "Le patching des applications métier", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS offre un stockage objet durable et évolutif ?",
            "theme": "Services de stockage",
            "explication": "Amazon S3 est le service de stockage d'objets, idéal pour fichiers, backups et sites statiques.",
            "options": [
                {"texte": "Amazon S3", "est_correcte": True},
                {"texte": "Amazon RDS", "est_correcte": False},
                {"texte": "Amazon EC2", "est_correcte": False},
                {"texte": "AWS Lambda", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS exécute du code sans provisionner de serveur ?",
            "theme": "Services de calcul",
            "explication": "AWS Lambda est le service serverless : vous payez uniquement le temps d'exécution du code.",
            "options": [
                {"texte": "AWS Lambda", "est_correcte": True},
                {"texte": "Amazon EC2", "est_correcte": False},
                {"texte": "Amazon S3", "est_correcte": False},
                {"texte": "AWS CloudFront", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel modèle de tarification AWS fournit une remise en échange d'un engagement à utiliser une capacité fixe ?",
            "theme": "Tarification AWS",
            "explication": "Les Reserved Instances offrent des réductions en échange d'un engagement sur 1 ou 3 ans.",
            "options": [
                {"texte": "Instance réservée (Reserved Instance)", "est_correcte": True},
                {"texte": "Tarification à la demande", "est_correcte": False},
                {"texte": "Spot Instance", "est_correcte": False},
                {"texte": "Gratuit en permanence", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel outil AWS permet de chiffrer des données au repos dans S3 ?",
            "theme": "Sécurité et chiffrement",
            "explication": "AWS KMS gère les clés qui servent à chiffrer les objets stockés dans S3.",
            "options": [
                {"texte": "AWS Key Management Service (KMS)", "est_correcte": True},
                {"texte": "AWS Trusted Advisor", "est_correcte": False},
                {"texte": "AWS Budgets", "est_correcte": False},
                {"texte": "AWS CloudFormation", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS fournit un DNS managé et un routage de trafic par nom de domaine ?",
            "theme": "Réseau et DNS",
            "explication": "Amazon Route 53 est un service DNS hautement disponible avec des politiques de routage avancées.",
            "options": [
                {"texte": "Amazon Route 53", "est_correcte": True},
                {"texte": "Amazon CloudFront", "est_correcte": False},
                {"texte": "AWS Direct Connect", "est_correcte": False},
                {"texte": "Elastic Load Balancing", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS est un réseau de diffusion de contenu (CDN) qui met en cache les données près des utilisateurs ?",
            "theme": "Réseau et diffusion",
            "explication": "Amazon CloudFront est le CDN d'AWS : il réduit la latence en servant le contenu depuis des points de présence.",
            "options": [
                {"texte": "Amazon CloudFront", "est_correcte": True},
                {"texte": "Amazon Route 53", "est_correcte": False},
                {"texte": "AWS Global Accelerator", "est_correcte": False},
                {"texte": "Amazon VPC", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS propose des bases de données relationnelles managées ?",
            "theme": "Bases de données",
            "explication": "Amazon RDS gère des moteurs relationnels (MySQL, PostgreSQL, SQL Server…) sans administration du serveur.",
            "options": [
                {"texte": "Amazon RDS", "est_correcte": True},
                {"texte": "Amazon DynamoDB", "est_correcte": False},
                {"texte": "Amazon S3", "est_correcte": False},
                {"texte": "Amazon Redshift", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS est une base de données NoSQL clé-valeur entièrement managée ?",
            "theme": "Bases de données",
            "explication": "Amazon DynamoDB est une base NoSQL clé-valeur et document, avec des performances à l'échelle.",
            "options": [
                {"texte": "Amazon DynamoDB", "est_correcte": True},
                {"texte": "Amazon RDS", "est_correcte": False},
                {"texte": "Amazon Aurora", "est_correcte": False},
                {"texte": "Amazon ElastiCache", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS gère les identités et les permissions d'accès aux ressources ?",
            "theme": "Sécurité et identité",
            "explication": "AWS Identity and Access Management (IAM) contrôle qui peut accéder à quoi et comment.",
            "options": [
                {"texte": "AWS IAM", "est_correcte": True},
                {"texte": "AWS Shield", "est_correcte": False},
                {"texte": "AWS KMS", "est_correcte": False},
                {"texte": "Amazon GuardDuty", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS protège contre les attaques par déni de service distribué (DDoS) ?",
            "theme": "Sécurité réseau",
            "explication": "AWS Shield protège les applications contre les attaques DDoS, avec une protection avancée en option.",
            "options": [
                {"texte": "AWS Shield", "est_correcte": True},
                {"texte": "AWS WAF", "est_correcte": False},
                {"texte": "AWS KMS", "est_correcte": False},
                {"texte": "Amazon Inspector", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS filtre le trafic web malveillant comme les injections SQL et le XSS ?",
            "theme": "Sécurité réseau",
            "explication": "AWS WAF est un pare-feu applicatif web qui filtre les requêtes HTTP selon des règles.",
            "options": [
                {"texte": "AWS WAF", "est_correcte": True},
                {"texte": "AWS Shield", "est_correcte": False},
                {"texte": "AWS Network Firewall", "est_correcte": False},
                {"texte": "Amazon CloudFront", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS détecte en continu les activités suspectes et les menaces dans votre compte ?",
            "theme": "Sécurité et détection",
            "explication": "Amazon GuardDuty analyse les journaux et le comportement pour détecter les menaces.",
            "options": [
                {"texte": "Amazon GuardDuty", "est_correcte": True},
                {"texte": "AWS Shield", "est_correcte": False},
                {"texte": "AWS Config", "est_correcte": False},
                {"texte": "Amazon Macie", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle classe de stockage S3 est destinée à l'archivage à long terme au coût le plus bas ?",
            "theme": "Services de stockage",
            "explication": "S3 Glacier Deep Archive est la classe la moins coûteuse pour l'archivage à long terme.",
            "options": [
                {"texte": "S3 Glacier Deep Archive", "est_correcte": True},
                {"texte": "S3 Standard", "est_correcte": False},
                {"texte": "S3 Intelligent-Tiering", "est_correcte": False},
                {"texte": "S3 One Zone-IA", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS exécute des conteneurs sans gérer les serveurs sous-jacents ?",
            "theme": "Conteneurs",
            "explication": "AWS Fargate est un moteur de calcul serverless pour conteneurs (ECS/EKS).",
            "options": [
                {"texte": "AWS Fargate", "est_correcte": True},
                {"texte": "Amazon EC2", "est_correcte": False},
                {"texte": "AWS Lambda", "est_correcte": False},
                {"texte": "Amazon EBS", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS propose une file d'attente de messages managée pour découpler les applications ?",
            "theme": "Intégration d'applications",
            "explication": "Amazon SQS est une file d'attente distribuée qui découple producteurs et consommateurs.",
            "options": [
                {"texte": "Amazon SQS", "est_correcte": True},
                {"texte": "Amazon SNS", "est_correcte": False},
                {"texte": "Amazon EventBridge", "est_correcte": False},
                {"texte": "AWS Step Functions", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS publie des notifications à de nombreux abonnés (e-mail, SMS, HTTP) ?",
            "theme": "Intégration d'applications",
            "explication": "Amazon SNS est un service pub/sub qui diffuse des messages à plusieurs abonnés.",
            "options": [
                {"texte": "Amazon SNS", "est_correcte": True},
                {"texte": "Amazon SQS", "est_correcte": False},
                {"texte": "Amazon SES", "est_correcte": False},
                {"texte": "AWS Lambda", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS enregistre l'historique des appels d'API effectués dans votre compte pour l'audit ?",
            "theme": "Surveillance et audit",
            "explication": "AWS CloudTrail journalise les appels d'API, ce qui permet l'audit et la traçabilité.",
            "options": [
                {"texte": "AWS CloudTrail", "est_correcte": True},
                {"texte": "Amazon CloudWatch", "est_correcte": False},
                {"texte": "AWS Config", "est_correcte": False},
                {"texte": "AWS Trusted Advisor", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS surveille les métriques, les journaux et déclenche des alarmes ?",
            "theme": "Surveillance et audit",
            "explication": "Amazon CloudWatch collecte métriques et journaux et permet de créer des alarmes.",
            "options": [
                {"texte": "Amazon CloudWatch", "est_correcte": True},
                {"texte": "AWS CloudTrail", "est_correcte": False},
                {"texte": "AWS Config", "est_correcte": False},
                {"texte": "Amazon Inspector", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel plan de support AWS inclut un Technical Account Manager (TAM) dédié ?",
            "theme": "Support AWS",
            "explication": "Le plan Enterprise inclut un TAM dédié, un support 15 min et des revues d'architecture.",
            "options": [
                {"texte": "Enterprise", "est_correcte": True},
                {"texte": "Business", "est_correcte": False},
                {"texte": "Developer", "est_correcte": False},
                {"texte": "Basic", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel modèle de tarification EC2 est le moins cher pour des charges de travail tolérantes aux interruptions ?",
            "theme": "Tarification AWS",
            "explication": "Les Spot Instances offrent de fortes remises mais peuvent être interrompues par AWS.",
            "options": [
                {"texte": "Spot Instances", "est_correcte": True},
                {"texte": "On-Demand", "est_correcte": False},
                {"texte": "Reserved Instances", "est_correcte": False},
                {"texte": "Dedicated Hosts", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle affirmation décrit correctement un Security Group par rapport à une Network ACL ?",
            "theme": "Sécurité réseau",
            "explication": "Un Security Group est stateful et s'applique au niveau de l'instance ; une NACL est stateless et s'applique au sous-réseau.",
            "options": [
                {"texte": "Le Security Group est stateful au niveau de l'instance, la NACL est stateless au niveau du sous-réseau", "est_correcte": True},
                {"texte": "Le Security Group est stateless, la NACL est stateful", "est_correcte": False},
                {"texte": "Les deux s'appliquent uniquement aux bases de données", "est_correcte": False},
                {"texte": "Les deux remplacent IAM", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS transfère de grands volumes de données vers le cloud via un appareil physique ?",
            "theme": "Migration de données",
            "explication": "AWS Snowball est un appareil de transfert physique conçu pour de gros volumes de données.",
            "options": [
                {"texte": "AWS Snowball", "est_correcte": True},
                {"texte": "AWS DataSync", "est_correcte": False},
                {"texte": "AWS Database Migration Service (DMS)", "est_correcte": False},
                {"texte": "AWS Storage Gateway", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel service AWS permet de définir une infrastructure en tant que code (IaC) ?",
            "theme": "Infrastructure as Code",
            "explication": "AWS CloudFormation décrit et provisionne l'infrastructure de façon déclarative et reproductible.",
            "options": [
                {"texte": "AWS CloudFormation", "est_correcte": True},
                {"texte": "AWS Config", "est_correcte": False},
                {"texte": "AWS Organizations", "est_correcte": False},
                {"texte": "AWS Systems Manager", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel pilier du Well-Architected Framework vise à se remettre rapidement d'une panne ?",
            "theme": "Well-Architected Framework",
            "explication": "Le pilier Fiabilité (Reliability) couvre la reprise après panne et la tolérance aux défaillances.",
            "options": [
                {"texte": "La fiabilité (Reliability)", "est_correcte": True},
                {"texte": "L'excellence opérationnelle (Operational Excellence)", "est_correcte": False},
                {"texte": "L'optimisation des coûts (Cost Optimization)", "est_correcte": False},
                {"texte": "L'efficacité des performances (Performance Efficiency)", "est_correcte": False},
            ],
        },
    ],
    "PCEP": [
        {
            "texte": "Quel est le type de la valeur retournée par la fonction len() ?",
            "theme": "Types et fonctions",
            "explication": "len() retourne un entier (int), le nombre d'éléments de la séquence.",
            "options": [
                {"texte": "int", "est_correcte": True},
                {"texte": "str", "est_correcte": False},
                {"texte": "float", "est_correcte": False},
                {"texte": "bool", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel mot-clé permet de sortir immédiatement d'une boucle ?",
            "theme": "Structures de contrôle",
            "explication": "break interrompt la boucle la plus proche et exécute la suite du programme.",
            "options": [
                {"texte": "break", "est_correcte": True},
                {"texte": "pass", "est_correcte": False},
                {"texte": "continue", "est_correcte": False},
                {"texte": "return", "est_correcte": False},
            ],
        },
        {
            "texte": "Que retourne l'expression 7 // 2 en Python ?",
            "theme": "Opérateurs",
            "explication": "L'opérateur // réalise une division entière : 7 divisé par 2 donne le quotient 3.",
            "options": [
                {"texte": "3", "est_correcte": True},
                {"texte": "3.5", "est_correcte": False},
                {"texte": "1", "est_correcte": False},
                {"texte": "2.5", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle structure de données est indexée et ordonnée, mais non modifiable ?",
            "theme": "Collections",
            "explication": "Le tuple est une séquence immuable : on ne peut pas modifier ses éléments après création.",
            "options": [
                {"texte": "tuple", "est_correcte": True},
                {"texte": "list", "est_correcte": False},
                {"texte": "dict", "est_correcte": False},
                {"texte": "set", "est_correcte": False},
            ],
        },
        {
            "texte": 'Que fait la fonction print(a, b, sep=",") ?',
            "theme": "Entrées et sorties",
            "explication": "Le paramètre sep définit le séparateur entre les valeurs affichées, ici une virgule.",
            "options": [
                {"texte": "Affiche a et b séparés par une virgule", "est_correcte": True},
                {"texte": "Affiche uniquement a", "est_correcte": False},
                {"texte": "Convertit a et b en entiers", "est_correcte": False},
                {"texte": "Ajoute une ligne vide à la fin", "est_correcte": False},
            ],
        },
        {
            "texte": "Que retourne l'expression 10 % 3 en Python ?",
            "theme": "Opérateurs",
            "explication": "L'opérateur % renvoie le reste de la division entière : 10 divisé par 3 laisse un reste de 1.",
            "options": [
                {"texte": "1", "est_correcte": True},
                {"texte": "3", "est_correcte": False},
                {"texte": "3.33", "est_correcte": False},
                {"texte": "0", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel est le résultat de bool([]) en Python ?",
            "theme": "Types et conversions",
            "explication": "Une liste vide est considérée comme fausse, donc bool([]) renvoie False.",
            "options": [
                {"texte": "False", "est_correcte": True},
                {"texte": "True", "est_correcte": False},
                {"texte": "None", "est_correcte": False},
                {"texte": "Une erreur", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle méthode ajoute un seul élément à la fin d'une liste ?",
            "theme": "Méthodes des listes",
            "explication": "append() ajoute un élément à la fin ; extend() ajoute plusieurs éléments d'une séquence.",
            "options": [
                {"texte": "append()", "est_correcte": True},
                {"texte": "extend()", "est_correcte": False},
                {"texte": "insert()", "est_correcte": False},
                {"texte": "add()", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle est la principale différence entre une liste et un tuple ?",
            "theme": "Collections",
            "explication": "Une liste est modifiable (mutable) alors qu'un tuple est immuable.",
            "options": [
                {"texte": "La liste est modifiable, le tuple est immuable", "est_correcte": True},
                {"texte": "Le tuple est modifiable, la liste est immuable", "est_correcte": False},
                {"texte": "Les deux sont immuables", "est_correcte": False},
                {"texte": "Les deux sont modifiables", "est_correcte": False},
            ],
        },
        {
            "texte": "Que fait l'instruction continue dans une boucle ?",
            "theme": "Structures de contrôle",
            "explication": "continue passe immédiatement à l'itération suivante sans terminer le corps de la boucle.",
            "options": [
                {"texte": "Elle passe à l'itération suivante", "est_correcte": True},
                {"texte": "Elle termine la boucle", "est_correcte": False},
                {"texte": "Elle termine le programme", "est_correcte": False},
                {"texte": "Elle redémarre la boucle depuis le début", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel opérateur compare l'égalité des valeurs de deux objets ?",
            "theme": "Opérateurs",
            "explication": "== compare les valeurs ; is compare l'identité (la même référence en mémoire).",
            "options": [
                {"texte": "==", "est_correcte": True},
                {"texte": "=", "est_correcte": False},
                {"texte": "is", "est_correcte": False},
                {"texte": "!=", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle est la valeur de 'Hello'[1] ?",
            "theme": "Indexation",
            "explication": "L'indexation commence à 0 : 'Hello'[1] renvoie le deuxième caractère, 'e'.",
            "options": [
                {"texte": "'e'", "est_correcte": True},
                {"texte": "'H'", "est_correcte": False},
                {"texte": "'o'", "est_correcte": False},
                {"texte": "'l'", "est_correcte": False},
            ],
        },
        {
            "texte": "Que représente range(3) ?",
            "theme": "Boucles et séquences",
            "explication": "range(3) génère les entiers 0, 1 et 2 (la borne supérieure est exclue).",
            "options": [
                {"texte": "La séquence 0, 1, 2", "est_correcte": True},
                {"texte": "La séquence 1, 2, 3", "est_correcte": False},
                {"texte": "La séquence 0, 1, 2, 3", "est_correcte": False},
                {"texte": "La séquence 3, 2, 1", "est_correcte": False},
            ],
        },
        {
            "texte": "Comment convertir la chaîne '42' en entier ?",
            "theme": "Conversions",
            "explication": "int('42') convertit la chaîne en entier 42.",
            "options": [
                {"texte": "int('42')", "est_correcte": True},
                {"texte": "str('42')", "est_correcte": False},
                {"texte": "float('42')", "est_correcte": False},
                {"texte": "char('42')", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle structure associe des clés uniques à des valeurs ?",
            "theme": "Collections",
            "explication": "Le dictionnaire (dict) stocke des paires clé-valeur accessibles par clé.",
            "options": [
                {"texte": "dict", "est_correcte": True},
                {"texte": "list", "est_correcte": False},
                {"texte": "tuple", "est_correcte": False},
                {"texte": "set", "est_correcte": False},
            ],
        },
        {
            "texte": "Que produit len('Python') ?",
            "theme": "Chaînes de caractères",
            "explication": "La chaîne 'Python' contient 6 caractères.",
            "options": [
                {"texte": "6", "est_correcte": True},
                {"texte": "5", "est_correcte": False},
                {"texte": "7", "est_correcte": False},
                {"texte": "1", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel mot-clé permet de définir une fonction en Python ?",
            "theme": "Fonctions",
            "explication": "def introduit la définition d'une fonction.",
            "options": [
                {"texte": "def", "est_correcte": True},
                {"texte": "function", "est_correcte": False},
                {"texte": "func", "est_correcte": False},
                {"texte": "define", "est_correcte": False},
            ],
        },
        {
            "texte": "Que retourne une fonction qui ne contient aucune instruction return ?",
            "theme": "Fonctions",
            "explication": "En l'absence de return explicite, une fonction renvoie None.",
            "options": [
                {"texte": "None", "est_correcte": True},
                {"texte": "0", "est_correcte": False},
                {"texte": "une chaîne vide", "est_correcte": False},
                {"texte": "False", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle affirmation sur les chaînes de caractères (str) est vraie ?",
            "theme": "Chaînes de caractères",
            "explication": "Les chaînes sont immuables : toute opération renvoie une nouvelle chaîne.",
            "options": [
                {"texte": "Elles sont immuables", "est_correcte": True},
                {"texte": "Elles sont modifiables sur place", "est_correcte": False},
                {"texte": "Elles ne peuvent pas être indexées", "est_correcte": False},
                {"texte": "Elles ne peuvent contenir que des lettres", "est_correcte": False},
            ],
        },
        {
            "texte": "Que fait l'opérateur ** en Python ?",
            "theme": "Opérateurs",
            "explication": "** élève un nombre à une puissance, par exemple 2 ** 3 vaut 8.",
            "options": [
                {"texte": "Il calcule une puissance", "est_correcte": True},
                {"texte": "Il multiplie deux nombres", "est_correcte": False},
                {"texte": "Il calcule un modulo", "est_correcte": False},
                {"texte": "Il effectue une division entière", "est_correcte": False},
            ],
        },
        {
            "texte": "Quel est le résultat de 3 * 'ab' ?",
            "theme": "Opérateurs",
            "explication": "Multiplier une chaîne par un entier la répète : 'ab' * 3 donne 'ababab'.",
            "options": [
                {"texte": "'ababab'", "est_correcte": True},
                {"texte": "'abab'", "est_correcte": False},
                {"texte": "'ab3'", "est_correcte": False},
                {"texte": "une erreur", "est_correcte": False},
            ],
        },
        {
            "texte": "Comment accéder à la valeur associée à la clé 'nom' dans un dictionnaire d ?",
            "theme": "Dictionnaires",
            "explication": "On accède à une valeur de dictionnaire par sa clé entre crochets : d['nom'].",
            "options": [
                {"texte": "d['nom']", "est_correcte": True},
                {"texte": "d.nom", "est_correcte": False},
                {"texte": "d(nom)", "est_correcte": False},
                {"texte": "d->nom", "est_correcte": False},
            ],
        },
        {
            "texte": "Que fait la fonction input() ?",
            "theme": "Entrées et sorties",
            "explication": "input() lit une ligne saisie par l'utilisateur et la renvoie sous forme de chaîne.",
            "options": [
                {"texte": "Elle lit une entrée utilisateur sous forme de chaîne", "est_correcte": True},
                {"texte": "Elle affiche un texte à l'écran", "est_correcte": False},
                {"texte": "Elle convertit une chaîne en entier", "est_correcte": False},
                {"texte": "Elle écrit dans un fichier", "est_correcte": False},
            ],
        },
        {
            "texte": "Quelle est la sortie de print(type(3.0)) ?",
            "theme": "Types",
            "explication": "3.0 est un nombre à virgule flottante, donc type(3.0) est <class 'float'>.",
            "options": [
                {"texte": "<class 'float'>", "est_correcte": True},
                {"texte": "<class 'int'>", "est_correcte": False},
                {"texte": "<class 'str'>", "est_correcte": False},
                {"texte": "<class 'double'>", "est_correcte": False},
            ],
        },
        {
            "texte": "À quoi sert l'instruction pass ?",
            "theme": "Structures de contrôle",
            "explication": "pass est une instruction vide : elle ne fait rien et sert de marqueur là où une instruction est requise.",
            "options": [
                {"texte": "À ne rien faire, comme un marqueur vide", "est_correcte": True},
                {"texte": "À quitter une boucle", "est_correcte": False},
                {"texte": "À lever une exception", "est_correcte": False},
                {"texte": "À définir une variable globale", "est_correcte": False},
            ],
        },
    ],
}


def validate_bank(bank):
    """Return a list of human-readable problems found in ``bank``."""
    problems = []
    seen = set()
    for index, question in enumerate(bank, start=1):
        text = _normalise(question.get("texte", ""))
        if not text:
            problems.append(f"Q{index}: texte manquant")
        elif text in seen:
            problems.append(f"Q{index}: texte en double ({question['texte']!r})")
        seen.add(text)

        options = question.get("options", [])
        if len(options) != 4:
            problems.append(f"Q{index}: {len(options)} option(s) au lieu de 4")
        correct = [o for o in options if o.get("est_correcte")]
        if len(correct) != 1:
            problems.append(
                f"Q{index}: {len(correct)} bonne(s) réponse(s) au lieu de 1"
            )
    return problems


class Command(BaseCommand):
    help = (
        "Garantit que chaque examen blanc de démonstration contient au moins "
        "20 questions (idempotent)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--min",
            dest="minimum",
            type=int,
            default=20,
            help="Nombre minimum de questions par examen (défaut : 20).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Affiche ce qui serait fait sans modifier la base.",
        )

    def _get_exam(self, code):
        certification = Certification.objects.filter(code=code).first()
        if certification is None:
            return None, f"certification « {code} » introuvable"
        # Plusieurs examens blancs peuvent exister par certification : on enrichit le premier.
        exam = certification.mock_exams.order_by("id").first()
        if exam is None:
            return None, f"aucun examen blanc pour « {code} »"
        return exam, None

    @transaction.atomic
    def handle(self, *args, **options):
        minimum = options["minimum"]
        dry_run = options["dry_run"]

        for code, bank in QUESTION_BANKS.items():
            problems = validate_bank(bank)
            if problems:
                raise ValueError(
                    f"Banque de questions « {code} » invalide :\n  "
                    + "\n  ".join(problems)
                )

        total_created = 0
        report = []

        for code, bank in QUESTION_BANKS.items():
            exam, error = self._get_exam(code)
            if exam is None:
                self.stdout.write(self.style.WARNING(f"  - {code} : ignoré ({error})"))
                continue

            before = exam.questions.count()
            existing = {
                _normalise(question.texte): question
                for question in exam.questions.all()
            }
            position = (
                exam.questions.order_by("-position")
                .values_list("position", flat=True)
                .first()
                or 0
            )

            created = 0
            for question_data in bank:
                key = _normalise(question_data["texte"])
                if key in existing:
                    continue
                position += 1
                created += 1
                if dry_run:
                    continue
                question = Question.objects.create(
                    exam=exam,
                    texte=question_data["texte"],
                    theme=question_data["theme"],
                    explication=question_data.get("explication", ""),
                    position=position,
                )
                for option_position, option in enumerate(
                    question_data["options"], start=1
                ):
                    Option.objects.create(
                        question=question,
                        texte=option["texte"],
                        est_correcte=option["est_correcte"],
                        position=option_position,
                    )
                existing[key] = question

            after = before + created
            total_created += created
            report.append((code, before, after, created))

        self.stdout.write("")
        for code, before, after, created in report:
            self.stdout.write(
                f"  - {code} : {before} -> {after} questions "
                f"({created} ajoutee(s))"
            )

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"\nSimulation (--dry-run) : {total_created} question(s) "
                    "seraient ajoutées. Aucune modification effectuée."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"\nTerminé : {total_created} question(s) ajoutée(s)."
                )
            )

        below = [
            code
            for code, _bank in QUESTION_BANKS.items()
            for exam, _error in [self._get_exam(code)]
            if exam is not None and exam.questions.count() < minimum
        ]
        if below:
            self.stdout.write(
                self.style.ERROR(
                    "Examens sous le minimum de "
                    f"{minimum} questions : {', '.join(below)}"
                )
            )
        elif not dry_run:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Tous les examens de démonstration ont au moins "
                    f"{minimum} questions."
                )
            )
