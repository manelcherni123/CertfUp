"""Seed the database with real demo data for CertiUp.

Non idempotente : on peut l'exécuter plusieurs fois sans créer de doublons.
Activé uniquement : python manage.py seed_demo
"""

import os
from decimal import Decimal

from django.core.management.base import BaseCommand

from accounts.models import User
from catalog.models import Certification
from exams.models import MockExam, Option, Question
from journey.models import JourneyItem

CERTIFICATIONS = [
    {
        "code": "AWS-CP",
        "nom": "AWS Cloud Practitioner",
        "fournisseur": "Amazon Web Services",
        "domaine": "cloud",
        "niveau": "debutant",
        "description": (
            "Certification d'entrée qui valide une compréhension globale du cloud "
            "AWS : services de base, tarification, sécurité et bonnes pratiques."
        ),
        "competences": (
            "- Expliquer la valeur du cloud AWS\n"
            "- Décrire les services de base (Compute, Storage, Base de données, Réseau)\n"
            "- Comprendre la tarification, le support et le modèle de responsabilité partagée"
        ),
        "prerequis": "Aucun prérequis technique.",
        "debouches": (
            "Premier pas vers les rôles Cloud, Support Cloud, Commercial Cloud et "
            "vers les certifications avancées AWS."
        ),
        "duree_preparation_heures": 36,
        "duree_examen_minutes": 90,
        "prix": "350.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "AWS-SAA",
        "nom": "AWS Solutions Architect Associate",
        "fournisseur": "Amazon Web Services",
        "domaine": "cloud",
        "niveau": "intermediaire",
        "description": (
            "Valide la capacité à concevoir des architectures distribuées sur AWS : "
            "haute disponibilité, performance, coûts et sécurité."
        ),
        "competences": (
            "- Concevoir des architectures hautement disponibles et tolérantes aux pannes\n"
            "- Choisir les services AWS adaptés aux besoins métier\n"
            "- Élaborer des solutions sécurisées et conformes"
        ),
        "prerequis": "Après le niveau Cloud Practitioner recommandé.",
        "debouches": "Architecte Cloud, Ingénieur Solutions, Consultant Cloud.",
        "duree_preparation_heures": 120,
        "duree_examen_minutes": 180,
        "prix": "580.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": True,
    },
    {
        "code": "AZ-900",
        "nom": "Microsoft Azure Fundamentals",
        "fournisseur": "Microsoft",
        "domaine": "cloud",
        "niveau": "debutant",
        "description": (
            "Certification de niveau fondamental qui présente les concepts du cloud, "
            "les services Azure de base, la gouvernance et la tarification."
        ),
        "competences": (
            "- Décrire les concepts fondamentaux du cloud\n"
            "- Présenter les composants de l'architecture Azure\n"
            "- Expliquer les options de tarification, de support et de SLA"
        ),
        "prerequis": "Aucun prérequis technique.",
        "debouches": "Bases pour les rôles administrateurs, développeurs et architectes Azure.",
        "duree_preparation_heures": 30,
        "duree_examen_minutes": 60,
        "prix": "340.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "AZ-104",
        "nom": "Microsoft Azure Administrator Associate",
        "fournisseur": "Microsoft",
        "domaine": "cloud",
        "niveau": "intermediaire",
        "description": (
            "Valide les compétences nécessaires à l'administration des environnements "
            "Azure : identités, stockage, calcul, réseaux et surveillance."
        ),
        "competences": (
            "- Gérer les identités et accès (Entra ID)\n"
            "- Déployer et gérer les ressources de calcul et de stockage\n"
            "- Configurer le réseau virtuel et la sécurité Azure"
        ),
        "prerequis": "Connaissances Azure Fundamentals (AZ-900) recommandées.",
        "debouches": "Administrateur Cloud, Ingénieur Systèmes et Infrastructures.",
        "duree_preparation_heures": 160,
        "duree_examen_minutes": 120,
        "prix": "690.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": True,
    },
    {
        "code": "DP-900",
        "nom": "Microsoft Azure Data Fundamentals",
        "fournisseur": "Microsoft",
        "domaine": "bases_de_donnees",
        "niveau": "debutant",
        "description": (
            "Certification fondamentale sur les concepts des données relationnelles et "
            "non relationnelles et sur les services de données Azure."
        ),
        "competences": (
            "- Décrire les bases des données relationnelles et non relationnelles\n"
            "- Explorer les workloads de données Azure (Azure SQL, Cosmos DB, Data Lake)\n"
            "- Identifier les responsabilités du partage des rôles en données"
        ),
        "prerequis": "Aucun prérequis technique.",
        "debouches": "Première étape vers les rôles Data et les certifications DP.",
        "duree_preparation_heures": 30,
        "duree_examen_minutes": 60,
        "prix": "340.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "AI-900",
        "nom": "Microsoft Azure AI Fundamentals",
        "fournisseur": "Microsoft",
        "domaine": "ia_data",
        "niveau": "debutant",
        "description": (
            "Introduction aux concepts d'intelligence artificielle et aux services "
            "Azure AI : apprentissage automatique, vision, langage et recherche."
        ),
        "competences": (
            "- Décrire les workloads et considérations d'IA\n"
            "- Utiliser les services Azure AI (Azure ML, Azure AI Services)\n"
            "- Comprendre la vision par ordinateur et le traitement du langage"
        ),
        "prerequis": "Aucun prérequis technique.",
        "debouches": "Point d'entrée vers les carrières en IA et les certifications AI-102.",
        "duree_preparation_heures": 30,
        "duree_examen_minutes": 60,
        "prix": "340.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": True,
    },
    {
        "code": "PCEP",
        "nom": "PCEP - Certified Entry-Level Python Programmer",
        "fournisseur": "Python Institute",
        "domaine": "developpement",
        "niveau": "debutant",
        "description": (
            "Certification officielle qui valide les bases du langage Python : syntaxe, "
            "types de données, structures de contrôle et fonctions."
        ),
        "competences": (
            "- Écrire des programmes Python simples et lisibles\n"
            "- Maîtriser les types, opérateurs et conversions\n"
            "- Utiliser les structures de contrôle et les fonctions"
        ),
        "prerequis": "Aucun prérequis technique.",
        "debouches": "Bases indispensables pour la data science, le développement web et l'automatisation.",
        "duree_preparation_heures": 40,
        "duree_examen_minutes": 45,
        "prix": "200.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "PCAP",
        "nom": "PCAP - Certified Associate in Python Programming",
        "fournisseur": "Python Institute",
        "domaine": "developpement",
        "niveau": "intermediaire",
        "description": (
            "Certification de niveau associé qui valide une compréhension approfondie "
            "de Python : modules, exceptions, POO et bibliothèques standard."
        ),
        "competences": (
            "- Structurer du code en modules et packages\n"
            "- Gérer les exceptions et fichiers\n"
            "- Programmer orienté objet en Python"
        ),
        "prerequis": "Niveau PCEP recommandé.",
        "debouches": "Développeur Python, Data Analyst, Automation Engineer.",
        "duree_preparation_heures": 70,
        "duree_examen_minutes": 65,
        "prix": "260.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "CCNA",
        "nom": "Cisco Certified Network Associate",
        "fournisseur": "Cisco",
        "domaine": "reseaux",
        "niveau": "intermediaire",
        "description": (
            "Certification phare des réseaux : fondations des réseaux, accès réseau, "
            "connectivité IP, les services et la sécurité de base."
        ),
        "competences": (
            "- Configurer des routeurs et commutateurs Cisco\n"
            "- Implémenter l'adressage IP et le routage\n"
            "- Diagnostiquer et sécuriser un réseau d'entreprise"
        ),
        "prerequis": "Bases en réseaux (certification Network+ et/ou cours de réseaux).",
        "debouches": "Administrateur Réseau, Ingénieur Réseau et Télécoms, Support N2/N3.",
        "duree_preparation_heures": 150,
        "duree_examen_minutes": 120,
        "prix": "950.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "SECFR",
        "nom": "Cisco CyberOps Associate",
        "fournisseur": "Cisco",
        "domaine": "securite",
        "niveau": "debutant",
        "description": (
            "Prépare aux rôles d'analyste d'un SOC : concepts de cybersécurité, "
            "monitoring, analyse de la sécurité, réponse aux incidents."
        ),
        "competences": (
            "- Expliquer les concepts de cybersécurité et du SOC\n"
            "- Analyser les logs et les alertes de sécurité\n"
            "- Connaître les outils de monitoring (SIEM, packets)"
        ),
        "prerequis": "Connaissances réseau de base recommandées.",
        "debouches": "Analyste SOC, Analyste de sécurité, Incident Responder.",
        "duree_preparation_heures": 80,
        "duree_examen_minutes": 120,
        "prix": "830.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": True,
    },
    {
        "code": "CEH",
        "nom": "Certified Ethical Hacker",
        "fournisseur": "EC-Council",
        "domaine": "securite",
        "niveau": "avance",
        "description": (
            "Certification de référence en piratage éthique : reconnaissance, scanning, "
            "exploitation, test d'intrusion web et systèmes."
        ),
        "competences": (
            "- Réaliser un pentest méthodique (reconnaissance à exploitation)\n"
            "- Détecter et exploiter des vulnérabilités\n"
            "- Rédiger un rapport d'audit de sécurité"
        ),
        "prerequis": "Fondamentaux en réseau et sécurité (Security+, CCNA recommandés).",
        "debouches": "Pentester, Consultant en cybersécurité, Ingénieur sécurité offensive.",
        "duree_preparation_heures": 90,
        "duree_examen_minutes": 240,
        "prix": "850.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": True,
    },
    {
        "code": "CISM",
        "nom": "Certified Information Security Manager",
        "fournisseur": "ISACA",
        "domaine": "securite",
        "niveau": "avance",
        "description": (
            "Certification de management de la sécurité de l'information : gouvernance, "
            "gestion des risques, programme de sécurité et réponse aux incidents."
        ),
        "competences": (
            "- Gouverner la sécurité et aligner sur les objectifs métier\n"
            "- Gérer les risques de sécurité de l'information\n"
            "- Définir et piloter un programme de sécurité"
        ),
        "prerequis": "Expérience en management de la sécurité (minimum 5 ans).",
        "debouches": "Directeur de la sécurité, Risk Manager, Délégué sécurité MSSI.",
        "duree_preparation_heures": 100,
        "duree_examen_minutes": 240,
        "prix": "1200.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": True,
    },
    {
        "code": "SECURITYPLUS",
        "nom": "CompTIA Security+ (SY0-701)",
        "fournisseur": "CompTIA",
        "domaine": "securite",
        "niveau": "debutant",
        "description": (
            "Certification d'entrée en cybersécurité : menaces, vulnérabilités, "
            "architecture sécurisée, opérations et gestion des risques."
        ),
        "competences": (
            "- Analyser les menaces et vulnérabilités\n"
            "- Mettre en oeuvre une architecture et des contrôles sécurisés\n"
            "- Appliquer les pratiques de sécurité opérationnelle"
        ),
        "prerequis": "Certification Network+ ou connaissances réseau recommandées.",
        "debouches": "Analyste de sécurité, Administrateur sécurité, Support sécurité.",
        "duree_preparation_heures": 80,
        "duree_examen_minutes": 90,
        "prix": "750.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "NETWORKPLUS",
        "nom": "CompTIA Network+ (N10-009)",
        "fournisseur": "CompTIA",
        "domaine": "reseaux",
        "niveau": "intermediaire",
        "description": (
            "Certification des infrastructures réseau : modèles OSI, adressage, "
            "câblage, sans fil, dépannage et sécurité du réseau."
        ),
        "competences": (
            "- Concevoir et implémenter des réseaux (LAN, WAN, sans fil)\n"
            "- Configurer les protocoles et services réseau\n"
            "- Dépanner les pannes de connectivité et de performance"
        ),
        "prerequis": "Aucun prérequis officiel. Bases en informatique recommandées.",
        "debouches": "Technicien réseau, Administrateur réseau junior, support N2.",
        "duree_preparation_heures": 70,
        "duree_examen_minutes": 90,
        "prix": "700.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": True,
    },
    {
        "code": "POSTMAN-API",
        "nom": "Postman API Fundamentals Student Expert",
        "fournisseur": "Postman",
        "domaine": "developpement",
        "niveau": "debutant",
        "description": (
            "Certification gratuite qui présente les concepts des API REST et "
            "l'utilisation de Postman pour tester et documenter les API."
        ),
        "competences": (
            "- Comprendre les API REST, HTTP et les méthodes CRUD\n"
            "- Tester des API avec Postman (collections, variables, scripts)\n"
            "- Lire et écrire de la documentation d'API"
        ),
        "prerequis": "Aucun prérequis technique.",
        "debouches": "Complément utile pour tout développeur web et intégrateur d'API.",
        "duree_preparation_heures": 8,
        "duree_examen_minutes": 45,
        "prix": "0.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "GITHUB-FOUND",
        "nom": "GitHub Foundations",
        "fournisseur": "GitHub",
        "domaine": "devops",
        "niveau": "debutant",
        "description": (
            "Certification gratuite qui valide les fondamentaux de Git et de GitHub : "
            "dépôts, collaboration, branches, pull requests et automatisation."
        ),
        "competences": (
            "- Utiliser Git pour le contrôle de version\n"
            "- Collaborer avec GitHub (issues, pull requests, review)\n"
            "- Automatiser avec GitHub Actions et la sécurité des dépôts"
        ),
        "prerequis": "Aucun prérequis technique.",
        "debouches": "Bases pour tout développement collaboratif et le DevOps.",
        "duree_preparation_heures": 30,
        "duree_examen_minutes": 90,
        "prix": "0.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "LPI-1",
        "nom": "LPIC-1 : Linux Administrator",
        "fournisseur": "Linux Professional Institute",
        "domaine": "administration_systeme",
        "niveau": "intermediaire",
        "description": (
            "Valide les compétences d'administration d'un système Linux : commandes, "
            "gestion des utilisateurs, permissions, processus et scripts shell."
        ),
        "competences": (
            "- Maîtriser le shell et les commandes de base\n"
            "- Administrer les utilisateurs, fichiers et permissions\n"
            "- Installer des logiciels et dépanner le système"
        ),
        "prerequis": "Autonomie sur un poste Linux.",
        "debouches": "Administrateur système Linux, DevOps, SRE.",
        "duree_preparation_heures": 90,
        "duree_examen_minutes": 90,
        "prix": "620.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": False,
    },
    {
        "code": "PMP",
        "nom": "Project Management Professional",
        "fournisseur": "PMI",
        "domaine": "gestion_projet",
        "niveau": "avance",
        "description": (
            "Certification internationale de gestion de projet : approches prédictives, "
            "agiles, gestion des parties prenantes et des risques."
        ),
        "competences": (
            "- Piloter les processus de gestion de projet\n"
            "- Gérer l'équipe, les délais, le budget et la qualité\n"
            "- Adapter les approches (prédictive, agile, hybride)"
        ),
        "prerequis": "Expérience en management de projet (3 à 5 ans).",
        "debouches": "Chef de projet, Programme Manager, PMO.",
        "duree_preparation_heures": 200,
        "duree_examen_minutes": 230,
        "prix": "1300.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": True,
    },
    {
        "code": "GOOGLE-DA",
        "nom": "Google Data Analytics Professional Certificate",
        "fournisseur": "Google",
        "domaine": "ia_data",
        "niveau": "debutant",
        "description": (
            "Programme professionnel couvrant le cycle complet de la data analysis : "
            "collecte, nettoyage, analyse, visualisation et communication des résultats."
        ),
        "competences": (
            "- Nettoyer et organiser des données avec Excel et SQL\n"
            "- Analyser avec R et les tableurs\n"
            "- Visualiser et raconter une histoire avec les données"
        ),
        "prerequis": "Aucun prérequis technique.",
        "debouches": "Data Analyst junior, Business Analyst, Business Intelligence Analyst.",
        "duree_preparation_heures": 120,
        "duree_examen_minutes": None,
        "prix": "0.00",
        "devise": "TND",
        "incluse_bourse": True,
        "est_active": True,
    },
    {
        "code": "AZURE-DEVOPS",
        "nom": "Azure DevOps Solutions Expert",
        "fournisseur": "Microsoft",
        "domaine": "devops",
        "niveau": "avance",
        "description": (
            "Certification experte pour concevoir et implémenter des pratiques DevOps "
            "sur Azure : pipelines CI/CD, infrastructure as code et observabilité."
        ),
        "competences": (
            "- Concevoir une stratégie DevOps et CI/CD\n"
            "- Automatiser le déploiement avec Azure Pipelines\n"
            "- Surveiller et améliorer les systèmes de production"
        ),
        "prerequis": "Expérience en développement et administration Azure.",
        "debouches": "DevOps Engineer, Ingénieur CI/CD, SRE.",
        "duree_preparation_heures": 120,
        "duree_examen_minutes": 180,
        "prix": "690.00",
        "devise": "TND",
        "incluse_bourse": False,
        "est_active": True,
    },
]

# Question banks for the three demo mock exams. One question = 4 options,
# exactly one is correct. Text is French (user-facing language).
EXAM_QUESTIONS = {
    "AZ-900": {
        "titre": "Examen blanc : Microsoft Azure Fundamentals (AZ-900)",
        "duree_minutes": 45,
        "note_reussite": 70,
        "questions": [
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
        ],
    },
    "AWS-CP": {
        "titre": "Examen blanc : AWS Cloud Practitioner",
        "duree_minutes": 90,
        "note_reussite": 70,
        "questions": [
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
        ],
    },
    "PCEP": {
        "titre": "Examen blanc : PCEP - Certified Entry-Level Python Programmer",
        "duree_minutes": 45,
        "note_reussite": 70,
        "questions": [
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
                "texte": "Que fait la fonction print(a, b, sep=\",\") ?",
                "theme": "Entrées et sorties",
                "explication": "Le paramètre sep définit le séparateur entre les valeurs affichées, ici une virgule.",
                "options": [
                    {"texte": "Affiche a et b séparés par une virgule", "est_correcte": True},
                    {"texte": "Affiche uniquement a", "est_correcte": False},
                    {"texte": "Convertit a et b en entiers", "est_correcte": False},
                    {"texte": "Ajoute une ligne vide à la fin", "est_correcte": False},
                ],
            },
        ],
    },
}


class Command(BaseCommand):
    help = "Remplit la base avec des données de démonstration réalistes (CertiUp)."

    def _create_users(self):
        default_admin_pwd = "Admin#Certiup2026"
        default_student_pwd = "Etudiant#Certiup2026"

        admin_email = os.environ.get("SEED_ADMIN_EMAIL", "admin@certiup.tn")
        admin_pwd = os.environ.get("SEED_ADMIN_PASSWORD", default_admin_pwd)
        student_pwd = os.environ.get("SEED_STUDENT_PASSWORD", default_student_pwd)

        users = []

        admin, admin_created = User.objects.get_or_create(
            email=admin_email,
            defaults={
                "first_name": "Admin",
                "last_name": "CertiUp",
                "role": "admin",
            },
        )
        if admin_created:
            admin.set_password(admin_pwd)
            admin.save()
        users.append(("Administrateur", admin, admin_created))

        etudiant_1, created_1 = User.objects.get_or_create(
            email="etudiant1@certiup.tn",
            defaults={
                "first_name": "Emma",
                "last_name": "Ben Salah",
                "role": "student",
                "niveau_etude": "ing2",
                "filiere": "data_science",
                "centres_interet": ["ia_data", "cloud", "bases_de_donnees"],
            },
        )
        if created_1:
            etudiant_1.set_password(student_pwd)
            etudiant_1.save()
        users.append(("Étudiante 1", etudiant_1, created_1))

        etudiant_2, created_2 = User.objects.get_or_create(
            email="etudiant2@certiup.tn",
            defaults={
                "first_name": "Yassine",
                "last_name": "Trabelsi",
                "role": "student",
                "niveau_etude": "ing1",
                "filiere": "genie_logiciel",
                "centres_interet": ["developpement", "devops", "securite"],
            },
        )
        if created_2:
            etudiant_2.set_password(student_pwd)
            etudiant_2.save()
        users.append(("Étudiant 2", etudiant_2, created_2))

        return users

    def _create_certifications(self):
        created = 0
        for data in CERTIFICATIONS:
            price = Decimal(data["prix"])
            _, was_created = Certification.objects.update_or_create(
                code=data["code"],
                defaults={
                    "nom": data["nom"],
                    "fournisseur": data["fournisseur"],
                    "domaine": data["domaine"],
                    "niveau": data["niveau"],
                    "description": data["description"],
                    "competences": data["competences"],
                    "prerequis": data["prerequis"],
                    "debouches": data["debouches"],
                    "duree_preparation_heures": data["duree_preparation_heures"],
                    "duree_examen_minutes": data["duree_examen_minutes"],
                    "prix": price,
                    "devise": data["devise"],
                    "incluse_bourse": data["incluse_bourse"],
                    "est_active": data["est_active"],
                },
            )
            created += int(was_created)
        active = Certification.objects.filter(est_active=True).count()
        total = Certification.objects.count()
        return created, active, total

    def _create_exams(self):
        created_exams = 0
        created_questions = 0
        for cert_code, exam_data in EXAM_QUESTIONS.items():
            certification = Certification.objects.get(code=cert_code)
            exam, was_created = MockExam.objects.update_or_create(
                certification=certification,
                defaults={
                    "titre": exam_data["titre"],
                    "duree_minutes": exam_data["duree_minutes"],
                    "note_reussite": exam_data["note_reussite"],
                },
            )
            created_exams += int(was_created)
            existing = exam.questions.count()
            if existing:
                continue
            for q_pos, q_data in enumerate(exam_data["questions"], start=1):
                options = q_data.pop("options")
                question = Question.objects.create(
                    exam=exam,
                    texte=q_data["texte"],
                    theme=q_data["theme"],
                    explication=q_data.get("explication", ""),
                    position=q_pos,
                )
                for o_pos, option in enumerate(options, start=1):
                    Option.objects.create(
                        question=question,
                        texte=option["texte"],
                        est_correcte=option["est_correcte"],
                        position=o_pos,
                    )
                created_questions += 1
        return created_exams, created_questions

    def _create_journey(self):
        etudiant_1 = User.objects.get(email="etudiant1@certiup.tn")
        etudiant_2 = User.objects.get(email="etudiant2@certiup.tn")

        parcours = [
            (etudiant_1, "AZ-900", "obtenue"),
            (etudiant_1, "AWS-CP", "en_cours"),
            (etudiant_1, "CCNA", "en_cours"),
            (etudiant_2, "PCEP", "en_cours"),
            (etudiant_2, "GITHUB-FOUND", "obtenue"),
            (etudiant_2, "SECURITYPLUS", "en_cours"),
            (etudiant_2, "DP-900", "abandonnee"),
        ]
        created_items = 0
        for student, code, statut in parcours:
            certification = Certification.objects.get(code=code)
            _, was_created = JourneyItem.objects.get_or_create(
                student=student,
                certification=certification,
                defaults={"statut": statut},
            )
            created_items += int(was_created)
        return created_items

    def handle(self, *args, **options):
        users = self._create_users()
        cert_created, cert_active, cert_total = self._create_certifications()
        exams_created, questions_created = self._create_exams()
        items_created = self._create_journey()

        self.stdout.write(self.style.SUCCESS("Seed de démonstration terminé :"))
        for label, user, was_created in users:
            self.stdout.write(
                f"  - {label} : {user.email} "
                f"({'créé' if was_created else 'déjà présent'})"
            )
        self.stdout.write(
            f"  - Certifications : {cert_active} actives / {cert_total} "
            f"({cert_created} créées)"
        )
        self.stdout.write(
            f"  - Examens blancs : {exams_created} créés, "
            f"{questions_created} questions"
        )
        self.stdout.write(f"  - Parcours : {items_created} éléments ajoutés")